#!/usr/bin/env python3
"""Exercise three deliberately weakened adjudicators in temporary source copies.

This tests discriminator sensitivity, not the completeness of the adjudicator
or the ability to execute mutation campaigns.
"""
import argparse
import difflib
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
PACKAGE = TESTS.parent
SOURCE = PACKAGE / "adjudication.blood"
PROBES = [
    ("ignore_duplicate_id", "!nonempty(m.id) || ids.contains(m.id)",
     "!nonempty(m.id)", "test_duplicate_mutant_id"),
    ("ignore_mutant_build", "!built || !same || !asserted_failure(m.test_run) || !m.disposition.is_empty()",
     "!same || !asserted_failure(m.test_run) || !m.disposition.is_empty()",
     "test_failed_or_unknown_build_cannot_support_kill"),
    ("ignore_restoration_digest", "e.baseline.source_sha256 != e.restoration.source_sha256 {",
     "false {", "test_restoration_source_command_and_test_identity_must_match"),
]


def run(args, cwd, timeout=180):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def exercise(binary, case=None):
    args = [sys.executable, str(TESTS / "test_cli.py"), str(binary)]
    if case:
        args += ["--case", case]
    return run(args, PACKAGE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Freshly built unmodified executable")
    args = parser.parse_args()
    original = args.original.resolve()
    source_bytes = SOURCE.read_bytes()
    source = source_bytes.decode("utf-8")
    digest = hashlib.sha256(source_bytes).hexdigest()
    print(f"Original adjudication.blood SHA256: {digest}", flush=True)
    pre = exercise(original)
    require(pre.returncode == 0, "Unmodified suite did not complete:\n" + pre.stderr)
    print(pre.stderr, flush=True)
    for name, before, after, case in PROBES:
        require(source.count(before) == 1, f"{name}: expected exactly one source site")
        modified = source.replace(before, after, 1)
        with tempfile.TemporaryDirectory(prefix="pstack-adjudicator-probe-") as directory:
            work = Path(directory) / "package"
            shutil.copytree(PACKAGE, work, ignore=shutil.ignore_patterns(".blood", "skill_verification", "__pycache__"))
            (work / SOURCE.name).write_text(modified, encoding="utf-8")
            print(f"\n{name}:\n" + "".join(difflib.unified_diff(
                source.splitlines(keepends=True), modified.splitlines(keepends=True),
                fromfile="original", tofile=name)), flush=True)
            print("Variant SHA256: " + hashlib.sha256((work / SOURCE.name).read_bytes()).hexdigest(), flush=True)
            fetch = run(["blood", "pkg", "fetch"], work)
            require(fetch.returncode == 0, "Dependency fetch failed:\n" + fetch.stdout + fetch.stderr)
            binary = Path(directory) / "probe"
            build = run(["blood", "build", "-o", str(binary)], work)
            require(build.returncode == 0 and binary.is_file(), "Build failed:\n" + build.stdout + build.stderr)
            print(f"Build exit: {build.returncode}", flush=True)
            result = exercise(binary, case)
            # An expected assertion failure is necessary. Build failures,
            # crashes, harness errors, or other tests failing do not count.
            require(result.returncode == 1 and f"FAIL: {case} " in result.stderr
                    and "Ran 1 test" in result.stderr and "ERROR:" not in result.stderr
                    and "AssertionError:" in result.stderr,
                    "Expected discriminator was not observed:\n" + result.stdout + result.stderr)
            print(result.stderr, flush=True)
        require(SOURCE.read_bytes() == source_bytes, "Original source changed")
    post = exercise(original)
    require(post.returncode == 0, "Unmodified suite no longer completes:\n" + post.stderr)
    require(SOURCE.read_bytes() == source_bytes, "Original source changed")
    print(post.stderr, flush=True)
    print("Observed three targeted assertion failures; original source bytes unchanged.", flush=True)


if __name__ == "__main__":
    main()
