# Slice 2 actual execution — first frozen candidate run (2026-12-24)

This record concerns one trusted, two-file Python fixture and one explicitly
selected source-line edit per campaign. It is not a mutation score or a
repository-wide assertion.

- Frozen evaluation commit: `d96da152b5900eaa4427b0ecc5659644350c62b3`.
- Tested candidate commit: `4b4e4d86bf72210e6b84d2cdb9a0fc5229c44552`.
- Candidate tree: `22ca1492508103a349c28ddfe0e8f05623c59a29`.
- Linux x86-64, Blood 0.0.22, Debian Clang 19.1.7, Python 3.12.
- Native executable SHA-256:
  `2eff2290fa54fcbd0733a5dde0c832d71db6372d0ef22897a18fb1b269446298`.
- Trusted test adapter SHA-256:
  `12a61dd946f872fe6cd8b167addd6eac20f3659a11383e2e542c929a2b1faf4b`.
- Python executable SHA-256:
  `ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796`.

[First observed record (gzip)](slice-2-retry-budget-actual-v1.json.gz)
contains the **unaltered** JSON bytes produced by the frozen comparator;
decompress with `gzip -dc slice-2-retry-budget-actual-v1.json.gz`.
The raw JSON SHA-256 is
`07a72da4ee006a7f71ac6b500a9e28aca127649f58c618634aeb4eeedd16b24e`.
The compressed artifact SHA-256 is
`ae5a69559fdb2ed1e3ebc2e789a867a89b8778aedc9e1bd574981e2b06987d53`.
The executable, Python, adapter and frozen evaluation fingerprints remained
unchanged during the run.

## Observed contrasts

| Case | Observed actual behavior | Outcome |
| --- | --- | --- |
| Same-length arithmetic mutation | 4 baseline tests passed; 3 actual mutant assertion failures; 4 restored passed | killed |
| Reached near-miss | 4 changed-line hits, 4 mutant tests passed | survived |
| Unvisited exception branch | 0 changed-line hits, 4 mutant tests passed | no_coverage |
| Invalid syntax | actual mutant compile exit 1, no mutant test | invalid |
| Unrelated dependency error | 4 actual ModuleNotFoundError observations, no assertion failures | invalid |
| 8-second sleep | bounded 2-second timeout, pending function call, no completed mutant result; restored tests passed | timeout |
| All tests skipped | 4 actual SkipTest observations, not a successful suite | unresolved |
| Persistent mutation side effect | 3 mutant assertion failures; restored bytes match exactly, but 1 actual restored assertion fails | restoration_failed |
| Bad initial implementation | 3 initial assertion failures; no mutant phase | baseline_failed |
| Empty suite | 0 tests started; no mutant phase | baseline_failed |
| Stale preimage | exit 2, no output directory or mutation | refused |
| Ambiguous preimage | exit 2, no output directory or mutation | refused |

All twelve cases met the frozen, case-specific criteria. This includes both
negative refusals; it does not mean twelve detected mutants. Cases 01–08
actually changed one source line each, case 09 ran a failing baseline, case
10 ran an empty suite, and cases 11–12 refused before invoking a process.

Both the independent designer and the pre-run auditor separately reconstructed the inputs and checked the outputs after execution. The independent designer inspected the raw observations and reconstructed
exact edits rather than importing the comparator: 180 retained artifact
byte-size/hash checks, 51 phase-stream hash checks, 24 distinct witnessed PID
groups, 184 fixture-side events and 92 actual function-call-start records.
Case 01 independently witnessed baseline values `[5,2,0,0]`, mutated
`[5,8,10,12]`, restored `[5,2,0,0]`. The fixture intentionally emits a decoy
assertion diagnostic even on successful calls. Classification came from typed
unittest observations, not that text. The timeout comparator checked its
witnessed child PID was absent at the end of the run; raw records alone cannot
re-observe that check. No detached/hostile descendant scenario was exercised.

## Earlier regressions and build checks

- New package: 4 VM unit tests, `blood check`, `blood lint` (0 findings) and
  native build completed with expected results.
- Earlier submitted-evidence package: 3 VM tests, `blood check`, native build,
  38 independent CLI methods, nine core eval cases and one boundary control
  all repeated their expected outcomes. Native binary SHA-256 matched the
  earlier slice: `dd612afd35ac003ebf8b785fbed7f17a335099e9da06eb1d1b23c7b9c3423cc2`.
- [Raw earlier evaluation regression (gzip)](slice-1-regression.json.gz),
  uncompressed SHA-256
  `fbf422bb18c71e183cc353731e1fbf76e116c76907401628eeeac31d8344ceaa`.
- Generated Pstack harness comparison reported up to date; original XML
  remains unchanged.

## Independence and remaining limits

One reviewer designed and fingerprinted the challenge before implementation.
A second reviewer researched actual execution engines and performed a pre-run
audit of the frozen five files. A third reviewer tested the pinned native
Blood subprocess and filesystem APIs and reviewed implementation boundaries.
The resulting code bypasses bytecode caches, fingerprints and validates the
adapter response, guards output/work-directory identity, and distinguishes
unavailable timeout output from observed empty streams.

The frozen cases are revealed regression checks for future work, not a fresh
holdout. No claim is made about arbitrary mutation generation, coverage
completeness, equivalence, causal attribution under flaky tests, restoring all
state, Git provenance, hostile adapters, sandbox security or arbitrary
descendant termination. This local execution contract is separate from the
submitted-evidence checker; a future bridge must supply real revision scope
rather than inventing revisions.

## Supplemental, independently run review probes (not frozen holdouts)

The native-runtime reviewer exercised four additional problems on the same
candidate, using independently created fixtures. These were not part of the
12 predeclared cases; their observations must not be counted as additional
independent holdout matches.

- Direct, dot-dot, and symlink-aliased output paths inside the original
  fixture each refused with exit 2 before output creation.
- A test deliberately created timestamp-valid Python bytecode for a
  same-length source change `return 1` to `return 2`. The cached function
  still returned 1 when inspected independently with matching Python 3.13.
  The mutant's actual test assertion was `2 != 1` with baseline/mutant/restored
  exits 0/1/0; source and restored bytes matched. The reviewer corrected their
  own initial marshal inspection (which used Python 3.12 on a 3.13 cache)
  and reran that inspection using the matching interpreter.
- A mutant-only 200,000-byte output produced `invalid`, status
  `output_limit`, incomplete capture, no completed adapter result and
  exactly 131,072 bytes of captured stdout. Restoration was established.
  The native cap-drain API reported elapsed 0; that value is not a measured
  zero-duration run.
- An alternate explicitly trusted adapter emitted duplicate-key JSON for
  only the mutant run and exited 1. The engine reported `invalid` and
  rejected the structured result, not a behavioral detection.

[Supplemental raw probe artifacts](runtime-review-probes.tar.gz) retain
the reviewer's fixtures, reports, source snapshots and stream files.
They are an observed review record, not a separately frozen comparator;
some temporary invocation details (including reused manifest path) are
not retained. The frozen 12-case record above is the reproducible eval.
