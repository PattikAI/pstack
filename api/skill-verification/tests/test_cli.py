#!/usr/bin/env python3
"""Black-box tests for the submitted-evidence CLI, not a mutation campaign.

Run: python3 tests/test_cli.py /absolute/path/to/compiled/skill_verification
Optional: --spec /path/to/canonical/specification.xml --case TEST_NAME
"""
import argparse
import copy
import hashlib
import json
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
DEFAULT_SPEC = TEST_DIR.parents[2] / "pstack" / "skills" / "mutation-testing" / "specification.xml"
FIXTURE = TEST_DIR / "submitted-fixture.json"

COUNT_KEYS = ("killed", "survived", "no-coverage", "timeout", "invalid", "equivalent", "unrecognized")
PARTIAL_RULES = {
    "verdict-states", "canary", "equivalent-disposition", "survivor-rule",
    "restore-recheck", "diff-scoped", "workflow",
}
VERDICTS = {
    0: "evidence_consistent",
    1: "evidence_rejected",
    2: "evidence_unresolved",
    3: "input_error",
}
BASE_KEYS = {"schema_version", "mode", "verdict", "execution_observed", "transcript_interpreted"}
REPORT_KEYS = BASE_KEYS | {
    "specification_sha256", "evidence_sha256", "source_mode", "base_revision", "head_revision",
    "target", "submitted_counts", "findings", "rule_mapping",
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate output key: {key}")
        result[key] = value
    return result


class CLI(unittest.TestCase):
    binary: Path
    specification: Path

    @classmethod
    def setUpClass(cls):
        cls.spec_bytes = cls.specification.read_bytes()
        root = ET.fromstring(cls.spec_bytes)
        cls.rule_ids = [
            element.attrib["id"] for element in root.iter()
            if element.tag in ("rule", "criterion")
        ]
        assert len(cls.rule_ids) == len(set(cls.rule_ids)), "canonical rule identity collision"
        assert PARTIAL_RULES <= set(cls.rule_ids), "contract mapping missing from XML"
        cls.fixture = json.loads(FIXTURE.read_text())
        assert cls.fixture["specification_sha256"] == hashlib.sha256(cls.spec_bytes).hexdigest(), (
            "fixture deliberately binds the reviewed canonical XML bytes"
        )

    def payload(self):
        return copy.deepcopy(self.fixture)

    def exercise(self, e=None, *, raw=None, spec=None, exit_code=0, finding=None):
        """Invoke the executable in a clean unrelated directory on bounded inputs."""
        if raw is None:
            raw = json.dumps(e if e is not None else self.payload()).encode()
        if isinstance(raw, str):
            raw = raw.encode()
        with tempfile.TemporaryDirectory(prefix="pstack-contract-test-") as directory:
            tmp = Path(directory)
            spec_path = tmp / "skill.xml"
            spec_path.write_bytes(self.spec_bytes if spec is None else spec)
            evidence_path = tmp / "evidence.json"
            evidence_path.write_bytes(raw)
            run = subprocess.run(
                [str(self.binary), str(spec_path), str(evidence_path)],
                cwd=tmp, capture_output=True, text=True, timeout=10, check=False,
            )
        self.assertEqual(run.returncode, exit_code, (run.stdout, run.stderr))
        out = json.loads(run.stdout, object_pairs_hook=unique_object)
        self.assertIsInstance(out, dict)
        self.assertEqual(out["schema_version"], 1)
        self.assertEqual(out["mode"], "submitted_evidence_adjudication")
        self.assertEqual(out["verdict"], VERDICTS[exit_code])
        self.assertIs(out["execution_observed"], False)
        self.assertIs(out["transcript_interpreted"], False)
        if exit_code == 3:
            self.assertEqual(set(out), BASE_KEYS | {"reason"})
            self.assertIsInstance(out["reason"], str)
            self.assertTrue(out["reason"].strip())
        else:
            # Expected shape intentionally does not contain a score, claim of
            # adequacy, coverage percentage or executed-verification result.
            self.assertEqual(set(out), REPORT_KEYS)
            self.assertEqual(out["specification_sha256"], hashlib.sha256(self.spec_bytes).hexdigest())
            self.assertEqual(out["evidence_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(set(out["submitted_counts"]), set(COUNT_KEYS))
            expected_counts = dict.fromkeys(COUNT_KEYS, 0)
            submitted = e if e is not None else self.payload()
            for mutant in submitted["mutants"]:
                label = mutant["status"]
                if label not in COUNT_KEYS:
                    label = "unrecognized"
                expected_counts[label] += 1
            self.assertEqual(out["submitted_counts"], expected_counts)
            self.assertEqual(out["source_mode"], submitted["source_mode"])
            for key in ("base_revision", "head_revision", "target"):
                self.assertEqual(out[key], submitted[key])
            mappings = out["rule_mapping"]
            self.assertEqual([row["id"] for row in mappings], self.rule_ids)
            for row in mappings:
                self.assertEqual(set(row), {"id", "extent"})
                if row["id"] in PARTIAL_RULES:
                    self.assertTrue(row["extent"].startswith("partial:"), row)
                else:
                    self.assertEqual(row["extent"], "deferred")
            findings = out["findings"]
            for row in findings:
                self.assertEqual(set(row), {"rule_id", "mutant_id", "severity", "reason"})
                self.assertIn(row["rule_id"], self.rule_ids)
                self.assertIn(row["severity"], {"rejected", "unresolved"})
            if exit_code == 0:
                self.assertEqual(findings, [])
            elif exit_code == 1:
                self.assertTrue(any(row["severity"] == "rejected" for row in findings))
            else:
                self.assertTrue(findings)
                self.assertTrue(all(row["severity"] == "unresolved" for row in findings))
            if finding is not None:
                self.assertIn(finding, [(f["rule_id"], f["severity"]) for f in findings])
        return out

    def test_submitted_fixture_is_consistent_not_observed_execution(self):
        self.exercise()

    def test_evidence_hash_binds_raw_bytes_not_reencoded_json(self):
        e = self.payload()
        pretty = FIXTURE.read_bytes()
        compact = json.dumps(e, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(json.loads(pretty), json.loads(compact))
        self.assertNotEqual(pretty, compact)
        a = self.exercise(e, raw=pretty)
        b = self.exercise(e, raw=compact)
        self.assertNotEqual(a["evidence_sha256"], b["evidence_sha256"])

    def test_uninspected_output_text_cannot_support_an_observed_claim(self):
        # A nonempty string is shape-consistent even if it contains no useful
        # assertion transcript; this contract cannot interpret the text.
        e = self.payload()
        e["mutants"][0]["test_run"]["output"] = "Uninspected synthetic placeholder."
        self.exercise(e)

    def test_external_report_is_not_observed_execution(self):
        e = self.payload()
        e["source_mode"] = "external_report"
        self.exercise(e)

    def test_canonical_xml_byte_pin(self):
        self.exercise(spec=self.spec_bytes + b"\n", exit_code=3)

    def test_xml_identity_and_version_mismatch(self):
        for old, new in [
            (b'id="mutation-testing-verification-gate"', b'id="other-gate"'),
            (b'version="1.0.0"', b'version="2.0.0"'),
        ]:
            with self.subTest(new=new):
                self.exercise(spec=self.spec_bytes.replace(old, new, 1), exit_code=3)

    def test_xml_malformed_and_multiple_root(self):
        for transformed in [
            b"<skill",
            self.spec_bytes.replace(b"</skill>", b"</wrong>", 1),
            self.spec_bytes.replace(b"</skill>", b"</skill><skill/>", 1),
            b'<!DOCTYPE skill SYSTEM "urn:example:nonexistent">' + self.spec_bytes,
        ]:
            with self.subTest(transformed=transformed[:80]):
                self.exercise(spec=transformed, exit_code=3)

    def test_evidence_identity_version_digest_and_schema_mismatch(self):
        for name, value in [
            ("schema_version", 2), ("skill_id", "other-gate"),
            ("skill_version", "2.0.0"), ("specification_sha256", "0" * 64),
            ("source_mode", "observed_execution"),
        ]:
            with self.subTest(field=name):
                e = self.payload()
                e[name] = value
                self.exercise(e, exit_code=3)

    def test_untrusted_execution_claim_is_unknown_field(self):
        e = self.payload()
        e["execution_observed"] = True
        self.exercise(e, exit_code=3)

    def test_json_unknown_missing_and_wrong_type(self):
        for transform in [
            lambda e: e.pop("restoration"),
            lambda e: e["baseline"].update(unexpected=True),
            lambda e: e["mutants"][0].pop("build_exit_code"),
            lambda e: e["mutants"][0]["test_run"].update(tests_completed="1"),
        ]:
            e = self.payload()
            transform(e)
            self.exercise(e, exit_code=3)

    def test_json_duplicate_keys_including_nested_and_escaped(self):
        raw = json.dumps(self.payload())
        for bad in [
            raw.replace('"schema_version": 1', '"schema_version": 1, "schema_version": 1', 1),
            raw.replace('"schema_version": 1', '"schema_version": 1, "\\u0073chema_version": 1', 1),
            raw.replace('"tests_completed": 1', '"tests_completed": 1, "tests_completed": 1', 1),
        ]:
            self.exercise(raw=bad, exit_code=3)

    def test_json_malformed_trailing_and_empty(self):
        for raw in [b"", b"{", b"{}", json.dumps(self.payload()).encode() + b"{}"]:
            self.exercise(raw=raw, exit_code=3)

    def test_unknown_status_is_not_a_detection(self):
        e = self.payload()
        e["mutants"][0]["status"] = "invented"
        self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_absent_mutations(self):
        e = self.payload()
        e["mutants"] = []
        self.exercise(e, exit_code=2, finding=("workflow", "unresolved"))

    def second_variant(self):
        mutant = copy.deepcopy(self.fixture["mutants"][0])
        mutant["id"] = "boundary-2"
        mutant["diff"] = "--- a/example.py\n+++ b/example.py\n@@ -1,2 +1,2 @@\n def minimum_eligible(age):\n-    return age >= 18\n+    return age >= 19\n"
        mutant["test_run"]["source_sha256"] = hashlib.sha256(
            b"def minimum_eligible(age):\n    return age >= 19\n"
        ).hexdigest()
        return mutant

    def test_two_distinct_mutants_have_derived_counts(self):
        e = self.payload()
        e["mutants"].append(self.second_variant())
        self.exercise(e)

    def test_duplicate_mutant_id(self):
        e = self.payload()
        duplicate_id = self.second_variant()
        duplicate_id["id"] = e["mutants"][0]["id"]
        e["mutants"].append(duplicate_id)
        self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_duplicate_mutant_source_digest_under_different_id(self):
        e = self.payload()
        same_source = copy.deepcopy(e["mutants"][0])
        same_source["id"] = "another-mutant"
        e["mutants"].append(same_source)
        self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_mutant_count_bound(self):
        e = self.payload()
        e["mutants"] = [copy.deepcopy(e["mutants"][0]) for _ in range(101)]
        self.exercise(e, exit_code=3)

    def test_mutant_cannot_report_more_completed_tests_than_baseline(self):
        for status, changes in [
            ("killed", {}),
            ("timeout", {"outcome": "timeout", "exit_code": None}),
            ("invalid", {"outcome": "unrelated_failure", "exit_code": 1}),
        ]:
            with self.subTest(status=status):
                e = self.payload()
                m = e["mutants"][0]
                m["status"] = status
                m["test_run"].update(tests_completed=2, **changes)
                self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_completed_non_detections_require_exact_baseline_count(self):
        for status, outcome in [
            ("survived", "completed_pass"),
            ("equivalent", "completed_pass"),
            ("no-coverage", "no_coverage"),
        ]:
            with self.subTest(status=status):
                e = self.payload()
                e["baseline"]["tests_completed"] = e["restoration"]["tests_completed"] = 2
                m = e["mutants"][0]
                m.update(status=status, disposition="Synthetic submitted rationale.")
                m["test_run"].update(outcome=outcome, exit_code=0, tests_completed=1)
                self.exercise(e, exit_code=1)

    def test_kill_may_end_early_and_portable_exit_boundary_is_inclusive(self):
        e = self.payload()
        e["baseline"]["tests_completed"] = e["restoration"]["tests_completed"] = 2
        e["mutants"][0]["test_run"].update(tests_completed=1, exit_code=255)
        self.exercise(e)

    def test_nonportable_exit_code_rejected_in_every_record_kind(self):
        for field in ["baseline", "restoration"]:
            with self.subTest(field=field):
                e = self.payload()
                e[field]["exit_code"] = 256
                self.exercise(e, exit_code=1)
        for status, build, test in [
            ("killed", 0, {"exit_code": 256}),
            ("invalid", 256, {"outcome": "not_executed", "exit_code": None, "tests_completed": 0}),
            ("invalid", 0, {"outcome": "unrelated_failure", "exit_code": 256}),
        ]:
            with self.subTest(status=status, build=build, test=test):
                e = self.payload()
                m = e["mutants"][0]
                m.update(status=status, build_exit_code=build)
                m["test_run"].update(test)
                self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_killed_record_must_not_carry_disposition(self):
        e = self.payload()
        e["mutants"][0]["disposition"] = "Synthetic deferral contradicts claimed detection."
        self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_nonblank_evidence_fields_reject_nul_and_control_only_text(self):
        # Use an embedded NUL and a pair of non-whitespace ASCII controls.
        # Plain spaces and newlines are already covered by the absent-delta test.
        for witness in ["contains\0NUL", "\x01\x1f"]:
            with self.subTest(witness=repr(witness), field="mutant output"):
                e = self.payload()
                e["mutants"][0]["test_run"]["output"] = witness
                self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))
            with self.subTest(witness=repr(witness), field="mutant delta"):
                e = self.payload()
                e["mutants"][0]["diff"] = witness
                self.exercise(e, exit_code=1, finding=("canary", "rejected"))
            with self.subTest(witness=repr(witness), field="mutant ID"):
                e = self.payload()
                e["mutants"][0]["id"] = witness
                self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))
            with self.subTest(witness=repr(witness), field="target"):
                e = self.payload()
                e["target"] = e["mutants"][0]["target"] = witness
                self.exercise(e, exit_code=1, finding=("diff-scoped", "rejected"))
            for field in ["test_id", "command"]:
                with self.subTest(witness=repr(witness), field=field):
                    e = self.payload()
                    for observation in [e["baseline"], e["restoration"], e["mutants"][0]["test_run"]]:
                        observation[field] = witness
                    self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))
            for status, rule in [("survived", "survivor-rule"), ("equivalent", "equivalent-disposition")]:
                with self.subTest(witness=repr(witness), status=status):
                    e = self.payload()
                    m = e["mutants"][0]
                    m.update(status=status, disposition=witness)
                    m["test_run"].update(outcome="completed_pass", exit_code=0)
                    self.exercise(e, exit_code=1, finding=(rule, "rejected"))

    def test_nonblank_baseline_and_restoration_witness_required(self):
        for label in ["baseline", "restoration"]:
            for witness in ["contains\0NUL", "\x01\x1f"]:
                with self.subTest(label=label, witness=repr(witness)):
                    e = self.payload()
                    e[label]["output"] = witness
                    self.exercise(e, exit_code=2, finding=("restore-recheck", "unresolved"))

    def test_missing_mutation_delta(self):
        e = self.payload()
        e["mutants"][0]["diff"] = " \n\t"
        self.exercise(e, exit_code=1, finding=("canary", "rejected"))

    def test_unchanged_mutant_source(self):
        e = self.payload()
        e["mutants"][0]["test_run"]["source_sha256"] = e["baseline"]["source_sha256"]
        self.exercise(e, exit_code=1, finding=("canary", "rejected"))

    def test_fake_kill_without_completed_tests_or_assertion_failure(self):
        for change in [
            {"tests_completed": 0}, {"output": ""}, {"outcome": "completed_pass", "exit_code": 0},
            {"outcome": "timeout", "exit_code": None}, {"outcome": "unrelated_failure"},
            {"outcome": "assertion_failure", "exit_code": 0},
            {"test_id": "unrelated-test"}, {"command": "unrelated-command"},
        ]:
            with self.subTest(change=change):
                e = self.payload()
                e["mutants"][0]["test_run"].update(change)
                self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_failed_or_unknown_build_cannot_support_kill(self):
        for code in [1, None]:
            with self.subTest(code=code):
                e = self.payload()
                e["mutants"][0]["build_exit_code"] = code
                self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_restoration_source_command_and_test_identity_must_match(self):
        for name, value in [
            ("source_sha256", "a" * 64), ("command", "other-command"),
            ("test_id", "other-test"), ("tests_completed", 2),
        ]:
            with self.subTest(name=name):
                e = self.payload()
                e["restoration"][name] = value
                self.exercise(e, exit_code=2, finding=("restore-recheck", "unresolved"))

    def test_failed_or_unexecuted_baseline_and_restoration_are_unresolved(self):
        for key in ["baseline", "restoration"]:
            for change in [{"exit_code": 1}, {"tests_completed": 0}, {"outcome": "timeout"}]:
                with self.subTest(key=key, change=change):
                    e = self.payload()
                    e[key].update(change)
                    if key == "baseline" and change.get("tests_completed") == 0:
                        # Isolate missing baseline execution rather than
                        # introducing a separate count contradiction.
                        e["mutants"] = []
                    self.exercise(e, exit_code=2, finding=("restore-recheck", "unresolved"))

    def test_zero_baseline_conflicts_with_submitted_mutant_completion(self):
        e = self.payload()
        e["baseline"]["tests_completed"] = 0
        out = self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))
        self.assertIn(("restore-recheck", "unresolved"), [
            (r["rule_id"], r["severity"]) for r in out["findings"]
        ])

    def test_scope_requires_distinct_revisions_and_consistent_target(self):
        for change in [
            {"target": ""},
            {"base_revision": "main"},
            {"head_revision": self.fixture["base_revision"]},
        ]:
            with self.subTest(change=change):
                e = self.payload()
                e.update(change)
                self.exercise(e, exit_code=1, finding=("diff-scoped", "rejected"))
        e = self.payload()
        e["mutants"][0]["target"] = "unrelated.py:function"
        self.exercise(e, exit_code=1, finding=("diff-scoped", "rejected"))

    def test_survivor_without_disposition_is_rejected_and_with_disposition_unresolved(self):
        e = self.payload()
        m = e["mutants"][0]
        m["status"] = "survived"
        m["test_run"].update(outcome="completed_pass", exit_code=0)
        self.exercise(e, exit_code=1, finding=("survivor-rule", "rejected"))
        m["disposition"] = "Synthetic submitted deferral: named decision and reason."
        self.exercise(e, exit_code=2, finding=("survivor-rule", "unresolved"))

    def test_equivalence_argument_is_required_but_is_not_proof(self):
        e = self.payload()
        m = e["mutants"][0]
        m["status"] = "equivalent"
        m["test_run"].update(outcome="completed_pass", exit_code=0)
        self.exercise(e, exit_code=1, finding=("equivalent-disposition", "rejected"))
        m["disposition"] = "Synthetic submitted equivalence argument."
        self.exercise(e, exit_code=2, finding=("equivalent-disposition", "unresolved"))

    def test_timeout_no_coverage_and_invalid_stay_distinct(self):
        scenarios = [
            ("timeout", 0, {"outcome": "timeout", "exit_code": None, "tests_completed": 0}),
            ("no-coverage", 0, {"outcome": "no_coverage", "exit_code": 0, "tests_completed": 1}),
            ("invalid", 1, {"outcome": "not_executed", "exit_code": None, "tests_completed": 0}),
            ("invalid", 0, {"outcome": "unrelated_failure", "exit_code": 1}),
        ]
        for status, build, change in scenarios:
            with self.subTest(status=status, change=change):
                e = self.payload()
                m = e["mutants"][0]
                m["status"] = status
                m["build_exit_code"] = build
                m["test_run"].update(change)
                self.exercise(e, exit_code=2, finding=("verdict-states", "unresolved"))

    def test_incompatible_timeout_and_no_coverage_records_are_rejected(self):
        for status in ["timeout", "no-coverage", "invalid"]:
            with self.subTest(status=status):
                e = self.payload()
                e["mutants"][0]["status"] = status
                self.exercise(e, exit_code=1, finding=("verdict-states", "rejected"))

    def test_rejected_finding_dominates_unresolved(self):
        e = self.payload()
        e["restoration"]["exit_code"] = 1
        e["mutants"][0]["diff"] = ""
        out = self.exercise(e, exit_code=1, finding=("canary", "rejected"))
        self.assertIn(("restore-recheck", "unresolved"), [
            (r["rule_id"], r["severity"]) for r in out["findings"]
        ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument("--case", action="append", help="Run one exact test method; repeat for multiple")
    args = parser.parse_args()
    CLI.binary = args.binary.resolve()
    CLI.specification = args.spec.resolve()
    if not CLI.binary.is_file():
        parser.error(f"binary not found: {CLI.binary}")
    loader = unittest.TestLoader()
    methods = loader.getTestCaseNames(CLI)
    if args.case:
        missing = sorted(set(args.case) - set(methods))
        if missing:
            parser.error("unknown test methods: " + ", ".join(missing))
        suite = unittest.TestSuite(CLI(method) for method in args.case)
    else:
        suite = loader.loadTestsFromTestCase(CLI)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())


if __name__ == "__main__":
    main()
