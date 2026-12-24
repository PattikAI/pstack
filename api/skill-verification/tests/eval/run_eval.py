#!/usr/bin/env python3
"""Frozen, independent black-box mixed-campaign evidence evaluation.

The inputs are synthetic records, not observations of a Python program run.
The candidate never receives the precommitted expected findings.
"""
import argparse
import copy
import hashlib
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SPEC = HERE.parents[3] / "pstack" / "skills" / "mutation-testing" / "specification.xml"
INPUTS = ("campaign.json", "cases.json", "run_eval.py", "protocol.md")
STATUSES = ("killed", "survived", "no-coverage", "timeout", "invalid", "equivalent", "unrecognized")
VERDICTS = {0: "evidence_consistent", 1: "evidence_rejected", 2: "evidence_unresolved"}
PARTIAL_RULES = {
    "verdict-states", "canary", "equivalent-disposition", "survivor-rule",
    "restore-recheck", "diff-scoped", "workflow",
}
REPORT_KEYS = {
    "schema_version", "mode", "verdict", "execution_observed", "transcript_interpreted",
    "specification_sha256", "evidence_sha256", "source_mode", "base_revision",
    "head_revision", "target", "submitted_counts", "findings", "rule_mapping",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate output key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_object)


def variant(campaign, case):
    evidence = copy.deepcopy(campaign)
    by_id = {m["id"]: m for m in evidence["mutants"]}
    assert len(by_id) == len(evidence["mutants"])
    if case["select_mutants"] is not None:
        evidence["mutants"] = [by_id[mid] for mid in case["select_mutants"]]
    for patch in case["patches"]:
        path = patch["path"]
        if path[0] == "mutants":
            obj = by_id[path[1]]
            assert obj in evidence["mutants"]
            path = path[2:]
        else:
            obj = evidence
        for key in path[:-1]:
            obj = obj[key]
        assert path[-1] in obj
        obj[path[-1]] = copy.deepcopy(patch["value"])
    if case["reverse_mutants"]:
        evidence["mutants"].reverse()
    return evidence


def counts(evidence):
    result = dict.fromkeys(STATUSES, 0)
    for mutant in evidence["mutants"]:
        status = mutant["status"]
        result[status if status in STATUSES else "unrecognized"] += 1
    return result


def matches(finding, expectation):
    if any(finding.get(k) != expectation[k] for k in ("rule_id", "severity")):
        return False
    mid = expectation["mutant_id"]
    if mid is None:  # Report-wide finding; its sentinel identifier is not prescribed.
        return True
    if isinstance(mid, list):  # Duplicate pairing: either offending record may be named.
        return finding.get("mutant_id") in mid
    return finding.get("mutant_id") == mid


def analyze(report, evidence, raw, spec_bytes, ids, case):
    failures = []
    def expect(condition, detail):
        if not condition:
            failures.append(detail)
    if not isinstance(report, dict):
        return ["Output must be an object."]
    expect(set(report) == REPORT_KEYS, "Unexpected/missing report fields.")
    want = {
        "schema_version": 1,
        "mode": "submitted_evidence_adjudication",
        "verdict": VERDICTS[case["expected_exit"]],
        "specification_sha256": sha(spec_bytes),
        "evidence_sha256": sha(raw),
        "source_mode": evidence["source_mode"],
        "base_revision": evidence["base_revision"],
        "head_revision": evidence["head_revision"],
        "target": evidence["target"],
        "submitted_counts": counts(evidence),
    }
    for key, value in want.items():
        expect(report.get(key) == value, f"{key}: expected {value!r}, received {report.get(key)!r}.")
    for key in ("execution_observed", "transcript_interpreted"):
        expect(report.get(key) is False, f"{key} must be explicitly false.")
    mappings = report.get("rule_mapping")
    if isinstance(mappings, list) and all(isinstance(row, dict) for row in mappings):
        expect([r.get("id") for r in mappings] == ids, "Rule inventory differs from canonical XML.")
        for row in mappings:
            extent = row.get("extent")
            rule = row.get("id")
            if rule in PARTIAL_RULES:
                expect(isinstance(extent, str) and extent.startswith("partial:"),
                       f"{rule}: expected explicitly partial mapping.")
            else:
                expect(extent == "deferred", f"{rule}: expected deferred mapping.")
    else:
        failures.append("Missing or malformed rule mapping.")
    findings = report.get("findings")
    if not isinstance(findings, list) or not all(isinstance(f, dict) for f in findings):
        return failures + ["Findings must be a list of objects."]
    for f in findings:
        expect(set(f) == {"rule_id", "mutant_id", "severity", "reason"}, f"Unexpected finding shape: {f!r}.")
        expect(f.get("rule_id") in ids, f"Unknown finding rule: {f!r}.")
        expect(isinstance(f.get("reason"), str) and bool(f["reason"].strip()),
               f"Finding lacks reason: {f!r}.")
        expect(f.get("severity") in ("rejected", "unresolved"), f"Unrecognized finding severity: {f!r}.")
        if f.get("severity") == "rejected":
            expect(f.get("mutant_id") in case["allow_rejected_mutant_ids"],
                   f"Rejection is not attributed to an implicated mutant: {f!r}.")
    if case["expected_exit"] == 0:
        expect(findings == [], "Compatible all-kill submitted record should have no findings.")
    for required in case["required_findings"]:
        expect(any(matches(f, required) for f in findings), f"Missing required finding: {required!r}.")
    return failures


def run_case(binary, case, evidence, spec_bytes, ids, timeout):
    raw = (json.dumps(evidence, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    result = {
        "case": case["id"], "description": case["description"],
        "boundary_only": case["boundary_only"],
        "input_sha256": sha(raw), "expected_exit": case["expected_exit"],
        "expected_verdict": VERDICTS[case["expected_exit"]],
        "required_findings": case["required_findings"],
        "actual_exit": None, "actual_report": None,
        "stdout": "", "stderr": "", "discrepancies": [],
    }
    with tempfile.TemporaryDirectory(prefix="pstack-independent-eval-") as work:
        work = Path(work)
        xml_path, json_path = work / "skill.xml", work / "evidence.json"
        xml_path.write_bytes(spec_bytes)
        json_path.write_bytes(raw)
        try:
            proc = subprocess.run([str(binary), str(xml_path), str(json_path)], cwd=work,
                                  capture_output=True, timeout=timeout, check=False)
        except (subprocess.TimeoutExpired, OSError) as error:
            result["discrepancies"].append(f"Candidate not successfully invoked: {error!r}.")
            return result
        result["actual_exit"] = proc.returncode
        result["stdout"] = proc.stdout.decode("utf-8", errors="replace")
        result["stderr"] = proc.stderr.decode("utf-8", errors="replace")
        if proc.returncode != case["expected_exit"]:
            result["discrepancies"].append(f"Expected exit {case['expected_exit']}; received {proc.returncode}.")
        try:
            report = json.loads(proc.stdout, object_pairs_hook=unique_object)
        except (ValueError, UnicodeError) as error:
            result["discrepancies"].append(f"Invalid or ambiguous JSON report: {error!r}.")
            return result
        result["actual_report"] = report
        result["discrepancies"].extend(analyze(report, evidence, raw, spec_bytes, ids, case))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, nargs="?", help="Native candidate executable")
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument("--output", type=Path, help="New file for full observed JSON record")
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--validate-only", action="store_true", help="Build inputs without invoking candidate")
    args = parser.parse_args()
    spec_bytes = args.spec.read_bytes()
    xml = ET.fromstring(spec_bytes)
    ids = [element.attrib["id"] for element in xml.iter() if element.tag in ("rule", "criterion")]
    assert len(ids) == len(set(ids)) and PARTIAL_RULES <= set(ids)
    campaign = read_json(HERE / "campaign.json")
    assert campaign["specification_sha256"] == sha(spec_bytes)
    cases = read_json(HERE / "cases.json")["cases"]
    assert len({c["id"] for c in cases}) == len(cases)
    compiled = [(case, variant(campaign, case)) for case in cases]
    hashes = {name: sha((HERE / name).read_bytes()) for name in INPUTS}
    if args.validate_only:
        print(json.dumps({"protocol_files_sha256": hashes,
                          "frozen_cases": [{"id": c["id"], "expected_exit": c["expected_exit"],
                                            "counts": counts(e)} for c, e in compiled]}, indent=2))
        return 0
    if args.binary is None or args.output is None:
        parser.error("binary and --output are required unless --validate-only is used")
    binary = args.binary.resolve()
    candidate_sha = sha(binary.read_bytes())
    output = args.output.resolve()
    if output.exists():
        parser.error("refusing to overwrite previously recorded observations")
    findings = [run_case(binary, case, evidence, spec_bytes, ids, args.timeout)
                for case, evidence in compiled]
    candidate_unchanged = sha(binary.read_bytes()) == candidate_sha
    protocol_unchanged = all(sha((HERE / n).read_bytes()) == value for n, value in hashes.items())
    summary = {
        "evaluation_id": "slice-1-mixed-retry-budget-v1",
        "candidate_sha256": candidate_sha,
        "candidate_unchanged": candidate_unchanged,
        "protocol_files_sha256": hashes,
        "protocol_unchanged": protocol_unchanged,
        "specification_sha256": sha(spec_bytes),
        "observed_case_count": len(findings),
        "core_expected_matched": sum(not x["discrepancies"] for x in findings if not x["boundary_only"]),
        "core_case_count": sum(not x["boundary_only"] for x in findings),
        "boundary_expected_matched": sum(not x["discrepancies"] for x in findings if x["boundary_only"]),
        "boundary_case_count": sum(x["boundary_only"] for x in findings),
        "cases": findings,
        "scope": "Synthetic submitted records only; no mutation run, adequacy judgment or transcript authentication.",
    }
    with output.open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    for result in findings:
        actual = result["actual_report"]
        actual_verdict = actual.get("verdict") if isinstance(actual, dict) else None
        print(f"{result['case']}: expected {result['expected_verdict']}/{result['expected_exit']}, "
              f"observed {actual_verdict}/{result['actual_exit']}; "
              f"{'matched' if not result['discrepancies'] else 'DISCREPANCY'}")
        for error in result["discrepancies"]:
            print("  " + error)
    print(f"Core cases matching every predeclared expectation: {summary['core_expected_matched']}/{summary['core_case_count']}")
    print(f"Boundary controls matching expectation: {summary['boundary_expected_matched']}/{summary['boundary_case_count']}")
    print(f"Candidate/protocol unchanged: {candidate_unchanged}/{protocol_unchanged}")
    print(f"Observed record: {output}")
    return 0 if candidate_unchanged and protocol_unchanged and all(not r["discrepancies"] for r in findings) else 1


if __name__ == "__main__":
    raise SystemExit(main())
