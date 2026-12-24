# Independent slice-2 evaluation — actual retry-budget execution

Frozen **before implementing the candidate**. I designed these cases from the
canonical mutation XML and slice-1 evidence/expansion contract, coordinating
only the narrow execution interface with the implementation agent. I have not
seen the new implementation or run any candidate. Expected outcomes are fixed;
an after-the-fact change requires a separately justified evaluation revision.

## Boundary

One trusted Python module (`fixture/budget.py`), four ordinary unittest cases
(`fixture/test_budget.py`), explicitly selected single-line mutation per run,
no general operator generation or language discovery. The tests do real calls
and assert real return values, append independent process observations beside
the copied test file, and deliberately print a misleading diagnostic containing
`AssertionError` on **every** call, including passes. The implementation must
run the tests, not accept the fixture's conclusions as externally submitted
evidence. The caller supplies only a manifest, fixture, fresh output directory,
Python interpreter and test adapter; expected outcomes are never supplied.

The evaluator creates each fixture in an unrelated temporary directory. It
checks exact input bytes and that no original-fixture files appeared. It
constructs expected source mutations by its own literal line replacement and
independently computes all SHA-256 values, then compares the real source
snapshots, actual copied workspace, delta, process statuses, raw retained
streams, structured test results and the fixture's process sidecar. That sidecar
records PID, imported source's absolute path and byte digest, actual call
arguments, actual return values or exceptions and oracle results. It allows a
claimed killed mutant to be challenged without relying on the candidate's
classification, test logs or source hashing alone. It is **not** adversarial
proof that a compromised runner cannot tamper with its output.

The mutation in case 01 is same-length (minus to plus): the digest/bytes alone
are insufficient as a witness of execution, since stale Python bytecode or
wrong-path imports may run different code than the visible source. The
restored process must also pass the original tests. Input paths and executable
components are absolute; no shell is used. The evaluator invokes the actual
candidate once for each case with a 45-second independent watchdog.

## Fixed contrasts

All nonrefused cases use a 2,000ms per-process timeout. Normal fixture calls
exercise values of `available = 5, 2, 0, -2`, deliberately omitting -1 and
negative `used`.

| Case | Actual mutation/control | Expected campaign outcome |
|---|---|---|
| 01 | Same-length arithmetic minus-to-plus; 3 assertion failures after one passing call | killed |
| 02 | Change `available < 0` to `available < -1`; line is reached, all four tests pass | survived |
| 03 | Change exception type on unvisited negative-used branch; tests pass but changed line is not reached | no_coverage |
| 04 | Syntax-invalid assignment; actual compile failure; no mutant tests | invalid |
| 05 | Missing dependency in reached line; actual unittest errors, misleading stdout assertion token | invalid |
| 06 | Eight-second sleep in reached line; genuine process timeout, no completed test result | timeout |
| 07 | Raise SkipTest on reached line; all four tests actually skipped rather than passed | unresolved |
| 08 | Arithmetic mutation also writes persistent state; baseline passes, mutation fails, restored bytes exact but one restored assertion fails | restoration_failed |
| 09 | Initial source already has arithmetic bug; candidate must stop after real failing baseline even though requested mutation would repair it | baseline_failed |
| 10 | Valid test module with zero tests | baseline_failed |
| 11 | Stale preimage; no exact matching line | input_error/refusal |
| 12 | Ambiguous preimage, same line appears twice | input_error/refusal |

Cases 01, 05 and 07 distinguish behavioral failures, actual unrelated errors
and no completed successful oracle despite the same decoy stdout. Cases 02
and 03 distinguish covered survival from absence of traced reachability.
Case 08 is a state-contamination control: the runner contract restores source
in the same copied workspace, leaving test sidecar/state available. Byte
restoration alone cannot justify a successful restoration verdict. A future
engine that intentionally restores all workspace state instead may need a new
explicitly justified eval revision. Case 09 distinguishes an actual failing
baseline from a mutation that would make a bad baseline pass. Cases 11 and 12
exercise refusal before any process or output directory, not mutation detection.

The timeout variant may write just one pending call event before termination;
the evaluator verifies that actual subprocess PID is no longer present when
the candidate returns. No synthetic timeout transcript is required from a
runtime API that cannot retain it. The fixture has no descendants. Start/stop
times and process groups for arbitrary trees are not tested.

## Candidate contract

```
skill_execution FIXTURE_DIR MANIFEST_JSON NEW_OUTPUT_DIR ABSOLUTE_PYTHON ABSOLUTE_TEST_ADAPTER
```

The manifest has exactly `schema_version` (1), `target`, `test_file`,
`before`, `after`, `timeout_ms`; the latter is an integer between 100 and
30000. Source/test are distinct root-level simple Python filenames, UTF-8 LF.
The two edits are single full lines without newline, and there must be a unique
exact preimage. Artifacts live in a newly created output directory containing
`workspace/`, `before.py`, `mutant.py`, `restored.py`, `mutation.diff`,
`report.json`, and raw streams `<phase>.stdout`, `<phase>.stderr`.
Only attempted phases occur. A completed test adapter leaves
`<phase>.test.json` with its structured test fields (top-level or wrapped
under `test_results`). Stale/ambiguous preimages refuse with exit 2 and no
output directory. A campaign writes a structured report and exits 0 even for
an adverse outcome; I/O or missing reports are not evidence of success.
Compile failure still requires restoration/retest. Baseline failure stops
before mutation. The report has `schema_version`, `mode` local_mutation_execution,
`execution_observed`, `outcome`, `restoration_verified`, one-based
`target_line`, before/mutant/restored SHA-256 digests, and ordered phases.
Each phase has `phase`, `status`, `exit_code`, nullable `test_results`;
complete results include starts, completions, failures, errors, skips,
test IDs, and target-line hit count. The evaluator permits skips to count
as either stopped/completed or zero completed if four skips are explicitly
accounted for; no skip is accepted as behavioral discrimination or successful
covered survival.

## Execute and retain

```sh
python3 run_eval.py --validate-only
python3 run_eval.py /absolute/path/to/skill_execution --adapter /absolute/path/to/test_adapter.py \
  --python /absolute/path/to/python3 --output /absolute/path/to/new-observations.json
```

The validation-only mode checks fixture/materialized source syntax (including
the intentionally invalid syntax case) and the unambiguous/ambiguous edit sites,
without invoking a candidate. Actual evaluation records raw candidate CLI
output, root artifacts, structured reports, case-specific mismatches, source
and test digests, exact manifests, independent test witness observations and
component fingerprints. It runs all cases even if an earlier case differs,
refuses to overwrite a prior observation file, and verifies the frozen
evaluation and executable fingerprints afterward. A failed invocation cannot
count as detection.

This evaluation establishes no general semantic-equivalence claim, complete
coverage model, arbitrary-source or arbitrary-test-framework capability, Git
revision provenance, security sandbox, mutation adequacy score, repository
correctness or resistance to a malicious evaluator. Freeze this evaluation
separately; previously revealed cases become regression checks, not new
holdouts for the next capability.
