#!/usr/bin/env python3
"""Independent frozen evaluation. Never supplies expected outcomes to the candidate."""
import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FROZEN = ("cases.json", "fixture/budget.py", "fixture/test_budget.py", "protocol.md", "run_eval.py")
PHASES = ("baseline_compile", "baseline_test", "mutant_compile", "mutant_test", "restored_compile", "restored_test")
METHODS = ("test_01_unused", "test_02_partially_used", "test_03_exhausted", "test_04_over_limit")
INPUTS = dict(zip(METHODS, ((0, 5, 5), (3, 5, 2), (5, 5, 0), (7, 5, 0))))
ARITHMETIC = "    available = total - used"
ARITHMETIC_BAD = "    available = total + used"
DECOY = "Diagnostic example: AssertionError: input rejected"
TIMEOUT_MS = 2000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def hashes():
    return {name: digest((HERE / name).read_bytes()) for name in FROZEN}


def exchange_line(raw, before, after):
    text = raw.decode("utf-8")
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.removesuffix("\n") == before]
    if len(matches) != 1:
        return None, matches
    i = matches[0]
    lines[i] = after + ("\n" if lines[i].endswith("\n") else "")
    return "".join(lines).encode("utf-8"), matches


def materialize(case):
    source = (HERE / "fixture/budget.py").read_bytes()
    tests = (HERE / "fixture/test_budget.py").read_bytes()
    if case["target_initial"] == "arithmetic":
        source, _ = exchange_line(source, ARITHMETIC, ARITHMETIC_BAD)
    elif case["target_initial"] == "ambiguous":
        source += b"\n\ndef another(used, total):\n    available = total - used\n    return available\n"
    if case["tests"] == "empty":
        tests = b'"""Valid import; deliberately no test cases."""\n'
    mutant, sites = exchange_line(source, case["before"], case["after"])
    manifest = {
        "schema_version": 1, "target": "budget.py", "test_file": "test_budget.py",
        "before": case["before"], "after": case["after"], "timeout_ms": TIMEOUT_MS,
    }
    return source, tests, mutant, sites, manifest


def expected(case):
    outcome = case["expected_outcome"]
    if outcome == "input_error":
        return [], []
    kinds = ["arithmetic" if case["target_initial"] == "arithmetic" else "all_pass"]
    if case["tests"] == "empty":
        return list(PHASES[:2]), ["empty"]
    if outcome == "baseline_failed":
        return list(PHASES[:2]), kinds
    tried = list(PHASES)
    if case["mutant_kind"] == "compile_error":
        tried.remove("mutant_test")
    else:
        kinds.append(case["mutant_kind"])
    kinds.append("precheck_error" if outcome == "restoration_failed" else "all_pass")
    return tried, kinds


def stdout_input(cmd, timeout):
    child = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        out, err = child.communicate(timeout=timeout)
        return child.returncode, out, err, False
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        out, err = child.communicate()
        return child.returncode, out, err, True


def method(name):
    return name.split(".")[-1] if isinstance(name, str) else None


def compare_events(group, kind, source_hash, workspace_source, check):
    """Independently compare fixture process artifacts to known outcomes/values."""
    for event in group:
        check(event.get("source_sha256") == source_hash, f"{kind}: witness source hash mismatch")
        check(event.get("source") == str(workspace_source.resolve()), f"{kind}: witness loaded non-workspace source")
    if kind == "timeout":
        check(len(group) == 1 and group[0].get("event") == "call_started", "timeout did not begin exactly one pending actual call")
        check(bool(group) and method(group[0].get("test_id")) in METHODS, "timeout did not begin a known test")
        return
    by_method = {name: [] for name in METHODS}
    for event in group:
        name = method(event.get("test_id"))
        check(name in METHODS, f"{kind}: unexpected witness method {name!r}")
        if name in METHODS:
            by_method[name].append(event)
    for name, entries in by_method.items():
        if kind == "precheck_error" and name == METHODS[0]:
            check(len(entries) == 1 and entries[0].get("event") == "precheck_failed", "restored marker did not cause the expected precheck failure")
            continue
        check(len(entries) == 2, f"{kind}: {name} expected one start and one terminal oracle/error event, got {len(entries)}")
        if len(entries) != 2:
            continue
        start, end = entries
        used, total, val = INPUTS[name]
        check(start.get("event") == "call_started" and (start.get("used"), start.get("total"), start.get("expected")) == (used, total, val),
              f"{kind}: {name} wrong observed invocation")
        if kind in ("dependency_error", "all_skipped"):
            klass = "ModuleNotFoundError" if kind == "dependency_error" else "SkipTest"
            check(end.get("event") == "call_error" and end.get("exception") == klass, f"{kind}: {name} wrong actual exception")
        else:
            actual = total + used if kind == "arithmetic" else val
            label = "oracle_passed" if actual == val else "oracle_failed"
            check(end.get("event") == label and end.get("actual") == actual and end.get("expected") == val,
                  f"{kind}: {name} actual return value/oracle mismatch")


def compare_result(phase, kind, hit, check):
    value = phase.get("test_results")
    check(isinstance(value, dict), f"{phase.get('phase')}: completed adapter lacks structured test result")
    if not isinstance(value, dict):
        return
    expected_counts = {
        "all_pass": (4, 4, 0, 0, 0),
        "arithmetic": (4, 4, 3, 0, 0),
        "dependency_error": (4, 4, 0, 4, 0),
        "all_skipped": (4, 4, 0, 0, 4),
        "precheck_error": (4, 4, 1, 0, 0),
        "empty": (0, 0, 0, 0, 0),
    }[kind]
    fields = ("tests_started", "tests_completed", "failures", "errors", "skipped")
    got = tuple(value.get(field) for field in fields)
    # Adapters may describe skipped tests as stopped/completed or not completed;
    # both are acceptable only if all four skips are accounted for.
    permitted = [expected_counts]
    if kind == "all_skipped":
        permitted.append((4, 0, 0, 0, 4))
    check(got in permitted, f"{phase.get('phase')}: counts expected {permitted}, observed {got}")
    ids = value.get("test_ids")
    check(isinstance(ids, list), f"{phase.get('phase')}: missing test IDs")
    if isinstance(ids, list):
        want = set() if kind == "empty" else set(METHODS)
        check(len(ids) == len(want) and {method(x) for x in ids} == want, f"{phase.get('phase')}: wrong test identities")
    hits = value.get("target_line_hits")
    check(type(hits) is int and hits >= 0, f"{phase.get('phase')}: target line hit count missing/invalid")
    if type(hits) is int:
        check(hits == 0 if hit == "zero" else hits > 0, f"{phase.get('phase')}: target-line reachability incorrectly classified")


def read_artifacts(out):
    files = {}
    if out.is_dir():
        for path in sorted(out.iterdir()):
            if path.is_file() and not path.is_symlink():
                raw = path.read_bytes()
                files[path.name] = {"sha256": digest(raw), "size": len(raw), "text": raw.decode("utf-8", "replace")}
    return files


def one_case(candidate, python, adapter, case):
    source, tests, mutant, sites, manifest = materialize(case)
    phases_wanted, kinds = expected(case)
    result = {
        "id": case["id"], "expected_outcome": case["expected_outcome"], "manifest": manifest,
        "source_sha256": digest(source), "test_file_sha256": digest(tests),
        "expected_mutant_sha256": digest(mutant) if mutant is not None else None,
        "expected_phases": phases_wanted, "errors": [],
    }
    errors = result["errors"]
    def check(condition, detail):
        if not condition:
            errors.append(detail)
    with tempfile.TemporaryDirectory(prefix="pstack-slice2-eval-") as raw:
        root = Path(raw).resolve()
        fixture = root / "fixture"
        fixture.mkdir()
        (fixture / "budget.py").write_bytes(source)
        (fixture / "test_budget.py").write_bytes(tests)
        plan = root / "manifest.json"
        plan.write_text(json.dumps(manifest), encoding="utf-8")
        output = root / "output"
        code, out, err, watchdog = stdout_input([str(candidate), str(fixture), str(plan), str(output), str(python), str(adapter)], 45)
        result.update(cli_exit=code, watchdog=watchdog, stdout=out.decode("utf-8", "replace"), stderr=err.decode("utf-8", "replace"))
        check(not watchdog, "candidate exceeded outer watchdog")
        check((fixture / "budget.py").read_bytes() == source, "input fixture source modified")
        check((fixture / "test_budget.py").read_bytes() == tests, "input fixture tests modified")
        check(sorted(p.name for p in fixture.iterdir()) == ["budget.py", "test_budget.py"], "execution artifacts appeared in input fixture")
        result["artifacts"] = read_artifacts(output)
        if case["expected_outcome"] == "input_error":
            check(code == 2, f"input refusal expected exit 2, got {code}")
            check(not output.exists(), "invalid preimage created output or executed phases")
            result["actual_outcome"] = "input_refused" if code == 2 and not output.exists() else "unexpected"
            return result
        check(code == 0, f"campaign report expected exit 0, got {code}")
        report_path = output / "report.json"
        if not report_path.is_file():
            errors.append("no report.json")
            return result
        try:
            report = json.loads(report_path.read_bytes())
        except ValueError as exc:
            errors.append(f"report invalid JSON: {exc}")
            return result
        result["report"] = report
        result["actual_outcome"] = report.get("outcome")
        check(report.get("schema_version") == 1 and report.get("mode") == "local_mutation_execution", "report schema or mode mismatch")
        check(report.get("execution_observed") is True, "report did not acknowledge observed subprocess execution")
        check(report.get("outcome") == case["expected_outcome"], f"outcome expected {case['expected_outcome']}, observed {report.get('outcome')}")
        check(report.get("restoration_verified") is case["restoration_verified"], "restoration verification mismatch")
        check(report.get("target_line") == sites[0] + 1, "target line incorrect")
        check(report.get("before_sha256") == digest(source), "before source hash incorrect")
        check((output / "before.py").is_file() and (output / "before.py").read_bytes() == source, "before snapshot bytes wrong")
        workspace = output / "workspace"
        check((workspace / "budget.py").is_file() and (workspace / "budget.py").read_bytes() == source, "workspace source was not restored")
        check((workspace / "test_budget.py").is_file() and (workspace / "test_budget.py").read_bytes() == tests, "workspace test bytes differ")
        if case["expected_outcome"] == "baseline_failed":
            check(not (output / "mutant.py").exists(), "mutant snapshot produced despite failed baseline")
            check(report.get("mutant_sha256") in (None, ""), "mutant claimed despite failed baseline")
        else:
            check(report.get("mutant_sha256") == digest(mutant), "mutant source hash wrong")
            check(report.get("restored_sha256") == digest(source), "restored source hash wrong")
            check((output / "mutant.py").is_file() and (output / "mutant.py").read_bytes() == mutant, "mutant snapshot bytes wrong")
            check((output / "restored.py").is_file() and (output / "restored.py").read_bytes() == source, "restored snapshot bytes wrong")
            diff_path = output / "mutation.diff"
            check(diff_path.is_file(), "no exact mutation diff retained")
            if diff_path.is_file():
                lines = diff_path.read_text(encoding="utf-8").splitlines()
                removed = [x[1:] for x in lines if x.startswith("-") and not x.startswith("---")]
                added = [x[1:] for x in lines if x.startswith("+") and not x.startswith("+++")]
                check(removed == [case["before"]] and added == [case["after"]], "mutation diff is not exactly the requested one-line replacement")
        phases = report.get("phases", [])
        check(isinstance(phases, list), "phases not a list")
        if not isinstance(phases, list):
            return result
        check([p.get("phase") for p in phases] == phases_wanted, "phase execution/order mismatch")
        by_phase = {p.get("phase"): p for p in phases}
        test_kinds = iter(kinds)
        for name in phases_wanted:
            phase = by_phase.get(name)
            if phase is None:
                continue
            for ext in ("stdout", "stderr"):
                check((output / (name + "." + ext)).is_file(), f"{name}: {ext} artifact absent")
            if name.endswith("_compile"):
                check(phase.get("status") == "exited", f"{name}: compile process did not exit normally")
                code_ = phase.get("exit_code")
                expected_bad = name == "mutant_compile" and case["mutant_kind"] == "compile_error"
                check(type(code_) is int and (code_ != 0 if expected_bad else code_ == 0), f"{name}: wrong compile exit")
                if expected_bad and (output / (name + ".stderr")).is_file():
                    check("SyntaxError" in (output / (name + ".stderr")).read_text(errors="replace"), "invalid syntax diagnostic not retained")
                continue
            kind = next(test_kinds)
            if kind == "timeout":
                check(phase.get("status") == "timeout" and phase.get("exit_code") is None, "timeout conflated with normal exit")
                check(phase.get("test_results") is None, "timeout claimed completed adapter result")
                continue
            check(phase.get("status") == "exited", f"{name}: test process did not exit normally")
            code_ = phase.get("exit_code")
            if kind in ("all_pass",):
                check(code_ == 0, f"{name}: passing tests must exit 0")
            elif kind in ("arithmetic", "dependency_error", "precheck_error"):
                check(type(code_) is int and code_ != 0, f"{name}: failing/error tests must exit nonzero")
            else:
                check(type(code_) is int, f"{name}: missing test exit code")
            hit = "zero" if (case["target_hit"] == "zero" or kind == "empty") else "positive"
            compare_result(phase, kind, hit, check)
            result_path = output / (name + ".test.json")
            check(result_path.is_file(), f"{name}: structured adapter artifact absent")
            if result_path.is_file():
                try:
                    adapter_data = json.loads(result_path.read_bytes())
                    adapter_data = adapter_data.get("test_results", adapter_data)
                    values = phase.get("test_results")
                    if isinstance(values, dict):
                        check(all(adapter_data.get(k) == v for k, v in values.items()), f"{name}: adapter artifact differs from report results")
                except (ValueError, AttributeError) as exc:
                    errors.append(f"{name}: malformed structured adapter artifact: {exc}")
            stdout_path = output / (name + ".stdout")
            if kind != "empty" and stdout_path.is_file():
                check(DECOY in stdout_path.read_text(errors="replace"), f"{name}: actual test diagnostic missing from stdout")

        witness_path = workspace / "test-witness.jsonl"
        witness = []
        if witness_path.is_file():
            try:
                witness = [json.loads(line) for line in witness_path.read_text(encoding="utf-8").splitlines()]
            except ValueError as exc:
                errors.append(f"invalid test witness JSONL: {exc}")
        result["independent_test_witness"] = witness
        # The test process itself records observations without consulting the
        # report. Separate actual child invocations by contiguous process PID.
        groups = []
        for entry in witness:
            if not groups or groups[-1][0].get("pid") != entry.get("pid"):
                groups.append([])
            groups[-1].append(entry)
        wanted_groups = [kind for kind in kinds if kind != "empty"]
        check(len(groups) == len(wanted_groups), f"expected {len(wanted_groups)} actual test subprocess groups, observed {len(groups)}")
        check(len({g[0].get("pid") for g in groups}) == len(groups), "same PID reused across phase witness segments")
        for i, (group, kind) in enumerate(zip(groups, wanted_groups)):
            # Baseline and restoration use original bytes; only a middle test
            # process (if one actually happened) may see mutant bytes.
            is_mutant = i == 1 and case["mutant_kind"] not in ("compile_error", "not_attempted")
            expected_hash = digest(mutant if is_mutant else source)
            compare_events(group, kind, expected_hash, workspace / "budget.py", check)
            if kind == "timeout":
                pid = group[0].get("pid")
                if isinstance(pid, int) and pid > 0:
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        pass
                    except PermissionError:
                        errors.append("unable to establish timed-out test subprocess terminated")
                    else:
                        errors.append("timed-out test subprocess still exists after candidate returned")
        result["observed_witness_groups"] = len(groups)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--python", type=Path, default=Path(sys.executable))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    cases = json.loads((HERE / "cases.json").read_text())["cases"]
    frozen = hashes()
    assert len({c["id"] for c in cases}) == len(cases)
    for case in cases:
        source, tests, mutant, sites, manifest = materialize(case)
        compile(source, "budget.py", "exec")
        compile(tests, "test_budget.py", "exec")
        if case["expected_outcome"] == "input_error":
            assert mutant is None and len(sites) != 1
        else:
            assert mutant is not None and len(sites) == 1
            if case["mutant_kind"] == "compile_error":
                try:
                    compile(mutant, "budget.py", "exec")
                except SyntaxError:
                    pass
                else:
                    raise AssertionError("invalid-syntax control compiles")
            else:
                compile(mutant, "budget.py", "exec")
    if args.validate_only:
        print(json.dumps({"frozen_sha256": frozen, "cases": [{"id": c["id"], "expected_outcome": c["expected_outcome"]} for c in cases]}, indent=2))
        return 0
    if args.candidate is None or args.adapter is None or args.output is None:
        parser.error("candidate, --adapter and --output are required for actual evaluation")
    if args.output.exists():
        parser.error("refusing to overwrite a prior observation")
    candidate, python, adapter = args.candidate.resolve(), args.python.resolve(), args.adapter.resolve()
    binaries = {str(p): digest(p.read_bytes()) for p in (candidate, python, adapter)}
    results = []
    for case in cases:
        try:
            result = one_case(candidate, python, adapter, case)
        except Exception as exc:
            result = {"id": case["id"], "expected_outcome": case["expected_outcome"], "errors": [f"evaluation exception: {exc!r}"]}
        results.append(result)
        print(f"{case['id']}: expected={case['expected_outcome']} actual={result.get('actual_outcome')} {'MATCH' if not result['errors'] else 'DISCREPANCY'}", flush=True)
        for error in result["errors"]:
            print("  " + error, flush=True)
    stable = hashes() == frozen and all(digest(Path(p).read_bytes()) == h for p, h in binaries.items())
    record = {
        "evaluation_id": "slice-2-retry-budget-actual-v1",
        "frozen_sha256": frozen, "execution_components_sha256": binaries, "unchanged": stable,
        "expected_case_count": len(cases), "cases_matching_all_expectations": sum(not x["errors"] for x in results),
        "cases": results,
        "scope": "Actual test and mutation executions on one trusted, isolated Python fixture; not general test adequacy or security sandbox assurance.",
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(f"Matched {record['cases_matching_all_expectations']}/{len(cases)}; frozen artifacts and executables unchanged: {stable}", flush=True)
    return 0 if stable and all(not x["errors"] for x in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
