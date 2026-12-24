# Local mutation execution — slice 2

This is one deliberately narrow **actual execution path**, distinct from the
[submitted-evidence adjudicator](../skill-verification/README.md). It performs
one explicit line mutation in a copied directory and returns a structured
report with raw process artifacts. It does not calculate a score, certify test
adequacy, interpret arbitrary test output, or approve a repository.

## Design and prior art

- [tstack's babysit-pr skill and pr-wait script](https://github.com/t3dotgg/tstack/tree/main/skills/babysit-pr)
  route instructions to a narrowly scoped independently callable script.
- [StrykerJS sandbox](https://github.com/stryker-mutator/stryker-js/blob/master/packages/core/src/sandbox/sandbox.ts)
  uses temporary copies by default, and its [dry-run executor](https://github.com/stryker-mutator/stryker-js/blob/master/packages/core/src/process/3-dry-run-executor.ts)
  distinguishes a clean nonempty baseline from execution failures.
  Its [mutant states](https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/)
  differentiate compilation, runtime, coverage and test outcomes; unlike
  Stryker's metric, a timeout here is not counted as a behavioral detection.
- [mutmut architecture](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst)
  makes copied source and fresh process boundaries explicit. Its sophisticated
  mutation generation, optimization and coverage selection are out of scope.
- [Datalayer tool execution](https://github.com/datalayer/agent-skills/blob/main/agent_skills/toolset.py)
  separates process status, output and infrastructure failures from skill text.

Following these distinctions, Blood orchestrates the phases, invokes the
interpreter directly by argv with the native process API, bounds the capture
and deadline, and records results. Python is only the language-specific
unittest adapter; it executes exact source bytes instead of using Python's
bytecode cache. The adapter does not classify campaigns or restore files.

The fixture is a caller-authorized, trusted, deterministic two-file Python
project. It is not arbitrary repository execution: one root module, one root
test module, Python's standard library unittest runner, one literal line
replacement, no packages or shell commands. The adapter eagerly loads the
target and test modules from source before collection and traces line hits
in the target file during active tests only. Import-time mutations, threading,
dynamic loading, cross-module coverage, subprocess coverage, flaky test
causality, and adversarial tests/adapters are not established.

## Run

Use [Blood 0.0.22](https://github.com/anomalyco/blood/tree/v0.0.22), Clang 16+
and Python 3 (tested on Linux x86-64). Official Blood documentation and the
[agent skill](https://github.com/anomalyco/blood/tree/v0.0.22/skills/blood)
inform this implementation. Blood is pre-alpha, and its crypto is unaudited.
Hashes identify bytes, not cryptographic attestation.

```sh
cd api/execution-engine
blood test --engine vm
blood check
blood lint
blood build -o ./skill_execution
```

Call the CLI with five absolute paths; the output directory must not exist
and must be outside the input fixture.

```sh
./skill_execution /path/to/trusted/fixture /path/to/manifest.json \
  /path/to/new-output "$(command -v python3)" "$PWD/test_adapter.py"
```

Manifest example for an actual target containing the exact specified line:

```json
{
  "schema_version": 1,
  "target": "budget.py",
  "test_file": "test_budget.py",
  "before": "    available = total - used",
  "after": "    available = total + used",
  "timeout_ms": 2000
}
```

Manifest keys are exact, filenames are distinct simple root Python module
names, inputs are regular single-link files, source is UTF-8 LF, and the
preimage must occur exactly once as a full line. Manifest cap 32 KiB;
target/test/adapter cap 64 KiB; captures and adapter-result cap 128 KiB.
Per-process deadline is 100–30000 ms. Only the two named files are copied.
The caller is responsible for the trusted interpreter and adapter path;
the adapter's bytes are copied and fingerprinted. Use a separate, authorized
output parent directory. The engine guards private output/workspace identity
and refuses an output nested in the input fixture, including canonical aliases.

## Process and result contract

1. Copy exact source/test bytes into a newly created private directory.
2. Compile and execute baseline tests in separate processes. Require a
   normally exited, nonempty successful suite with unchanged source/test bytes.
3. Apply exactly one full-line replacement and retain actual mutated bytes
   and unified delta; compile the mutant separately.
4. Execute tests if compilation succeeds; require structured result, test IDs,
   failure/error/skip counts and target-line observations.
5. Restore source bytes, compile and rerun the original suite in the **same**
   workspace. Require matching test identities and counts, a successful
   rerun and exact original source/test/adapter bytes. The same work directory
   makes some persistent side effects observable; it does not restore all
   files or external state.

The report is `report.json` (version 1, mode `local_mutation_execution`).
`execution_observed` indicates the runner obtained an actual child-process
outcome, not a verified campaign or authenticated transcript.
`restoration_verified` narrowly means original source/test bytes and the
restored baseline observations matched under this contract.

| Outcome | Meaning within this runner |
| --- | --- |
| killed | A matching, completed mutant suite had a typed assertion failure in a test that actually hit the changed line; baseline and restoration satisfied the contract. |
| survived | Matching completed tests passed and hit the changed line. |
| no_coverage | Matching completed tests passed, but no changed-line event was observed during an active test. |
| invalid | Mutation compile or runtime/runner error, signal, or unavailable structured result. |
| timeout | Native process deadline elapsed; not a behavioral detection. |
| unresolved | Incomplete, skipped, changed or otherwise incompatible mutation observations. |
| baseline_failed | No suitable baseline was established; no mutation attempted. |
| restoration_failed | Restored source/test identity or usable baseline rerun was not established; overrides provisional mutant classification. |

Exit 0 means a report was written (including adverse outcomes), 2 means
invalid input/refusal; 3 means an I/O/transport failure prevented a complete
report. Do not use process exit alone to gate a repository. Program arguments,
manifest, source and adapter identify a local run, not a Git revision.
The existing submitted-evidence v1 checker requires revision scope and never
claims first-hand observation; this runner does not synthesize those revisions
or silently relabel its output as that contract. The two interfaces are
distinct until a separately reviewed provenance bridge exists.

Outputs include source snapshots, exact delta, phase-separated raw stdout
and stderr, structured adapter files, and retained workspace for inspection.
Timeouts may not retain partial streams: the Blood native API raises
`IoError(TimedOut)`; the report marks capture incomplete and elapsed time
unavailable, with empty stream artifact placeholders. Over-limit capture is
explicitly incomplete. Normal exits have a numeric code; signals and timeouts
do not. The target/test copies are not a security sandbox. Do not execute
untrusted code: ordinary process groups constrain some timed-out descendants,
not malicious/detached processes, network/file access or all side effects.

## Independent evaluation

The actual execution evaluation was authored and frozen before implementation,
then audited independently. See [protocol](tests/eval/protocol.md). Run it with
a new observation path without editing the frozen oracle:

```sh
python3 tests/eval/run_eval.py --validate-only
python3 tests/eval/run_eval.py "$PWD/skill_execution" \
  --adapter "$PWD/test_adapter.py" \
  --python "$(command -v python3)" --output /path/to/new-observations.json
```

See [the first observed evaluation and limitations](tests/eval/observations/README.md).
Previously revealed cases are regressions, not new holdouts. Request a fresh
independent evaluation before expanding the next capability.
