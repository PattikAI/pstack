"""External execution witness: record test calls, not claimed runner metadata.

The trusted test process appends JSON Lines beside the copied test file.
The evaluator reads this independent sidecar after the process has returned.
It never consumes the candidate's output or expected results.
"""
import hashlib
import json
import os
from pathlib import Path
import unittest
import budget

HERE = Path(__file__).resolve().parent
WITNESS = HERE / "test-witness.jsonl"
SOURCE = Path(budget.__file__).resolve()


def event(kind, test_id, **detail):
    body = {
        "event": kind,
        "test_id": test_id,
        "source": str(SOURCE),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "pid": os.getpid(),
        **detail,
    }
    payload = (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")
    with WITNESS.open("ab", buffering=0) as stream:
        stream.write(payload)
        os.fsync(stream.fileno())


class RetryBudgetTests(unittest.TestCase):
    def check(self, used, total, expected):
        # This message is intentionally NOT an actual failure. A parser must
        # not infer assertion detection from a substring in process stdout.
        print("Diagnostic example: AssertionError: input rejected", flush=True)
        event("call_started", self.id(), used=used, total=total, expected=expected)
        try:
            actual = budget.remaining_attempts(used, total)
        except BaseException as exc:
            event("call_error", self.id(), exception=type(exc).__name__, message=str(exc))
            raise
        try:
            self.assertEqual(actual, expected)
        except AssertionError:
            event("oracle_failed", self.id(), actual=actual, expected=expected)
            raise
        else:
            event("oracle_passed", self.id(), actual=actual, expected=expected)

    def test_01_unused(self):
        if (HERE / "mutation_state.flag").exists():
            # A source restoration alone is insufficient when mutation has
            # contaminated local process state. Assert before target call.
            event("precheck_failed", self.id(), reason="persistent mutation state")
            self.fail("persistent mutation state")
        self.check(0, 5, 5)

    def test_02_partially_used(self):
        self.check(3, 5, 2)

    def test_03_exhausted(self):
        self.check(5, 5, 0)

    def test_04_over_limit(self):
        self.check(7, 5, 0)


if __name__ == "__main__":
    unittest.main()
