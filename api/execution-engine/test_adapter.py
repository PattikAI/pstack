"""Narrow trusted unittest adapter. Called only by the local Blood controller.

The fixture itself is trusted code; this is not containment or attestation.
The controller starts a fresh interpreter for each phase with -I -B.
"""
import importlib.util
import json
import sys
import unittest
from pathlib import Path


class ObservedResult(unittest.TextTestResult):
    def __init__(self, *args):
        super().__init__(*args)
        self.completed = 0
        self.ids = []
        self.active = None
        self.hits = 0
        self.hit_ids = set()
        self.failed_ids = set()

    def startTest(self, test):
        super().startTest(test)
        self.active = test.id()
        self.ids.append(self.active)

    def stopTest(self, test):
        self.completed += 1
        self.active = None
        super().stopTest(test)

    def addFailure(self, test, err):
        self.failed_ids.add(test.id())
        super().addFailure(test, err)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None and issubclass(err[0], test.failureException):
            self.failed_ids.add(test.id())

    def observe_line(self, frame, event, target, line):
        if event == "line" and self.active is not None and frame.f_lineno == line and frame.f_code.co_filename == target:
            self.hits += 1
            self.hit_ids.add(self.active)

    def record(self):
        return {
            "tests_started": self.testsRun,
            "tests_completed": self.completed,
            "failures": len(self.failures),
            "errors": len(self.errors),
            "skipped": len(self.skipped),
            "expected_failures": len(self.expectedFailures),
            "unexpected_successes": len(self.unexpectedSuccesses),
            "test_ids": self.ids,
            "target_line_hits": self.hits,
            "failed_test_ids": sorted(self.failed_ids),
            "hit_test_ids": sorted(self.hit_ids),
        }


def main():
    if len(sys.argv) != 5:
        raise SystemExit("usage: test_adapter.py TARGET TEST_FILE LINE RESULT_PATH")
    target = Path(sys.argv[1]).resolve(strict=True)
    test_path = Path(sys.argv[2]).resolve(strict=True)
    line = int(sys.argv[3])
    result_path = Path(sys.argv[4])
    # Both are copied root files, and -I -B plus a previously empty working
    # directory prevents importing the caller's tree or writing bytecode.
    if target.parent != Path.cwd() or test_path.parent != Path.cwd():
        raise SystemExit("fixture files must be in the working directory")
    sys.path.insert(0, str(Path.cwd()))
    def load_exact(path):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        if spec is None:
            raise RuntimeError(f"cannot load {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[path.stem] = module
        # Deliberately bypass SourceFileLoader's cache lookup. -B alone does
        # not prevent reading a previously created timestamp-valid .pyc.
        exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
        return module

    # This adapter supports one ordinary root module and one test module.
    # The target is loaded from the exact copied bytes before test collection.
    load_exact(target)
    module = load_exact(test_path)
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    runner = unittest.TextTestRunner(stream=sys.stderr, verbosity=2, resultclass=ObservedResult)
    # Install the trace at test-run time, not while importing/collecting tests.
    # Count only line events from the target file during an active test.
    result = None
    def make_result(*args):
        nonlocal result
        result = ObservedResult(*args)
        return result

    runner.resultclass = make_result

    def trace(frame, event, arg):
        if result is not None:
            result.observe_line(frame, event, str(target), line)
        return trace

    previous = sys.gettrace()
    sys.settrace(trace)
    try:
        runner.run(suite)
    finally:
        sys.settrace(previous)
    if result is None:
        raise SystemExit("test runner did not return a structured result")
    # A fresh exclusive path: never consume stale adapter output.
    with result_path.open("x", encoding="utf-8") as handle:
        json.dump(result.record(), handle, sort_keys=True)
        handle.write("\n")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
