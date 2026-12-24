# Mutation evidence adjudicator — slice 1

This is a portable, local-first **submitted-evidence consistency checker**.
It is not a mutation runner, a full XML policy engine, an oracle checker, a
test-coverage tool, a repository correctness gate or a CI merge gate.

## Boundary and non-goals

This slice accepts a pinned XML specification and JSON evidence about one
declared changed-code target. It produces a machine-readable record with
findings, counts of submitted records, and the inventory of mapped or deferred
rules. It cannot authenticate a revision, diff, process output, test identifier,
test count, source digest, coverage claim or disposition supplied by a caller.
It never interprets the transcript or claims execution occurred. Its XML
fingerprint binds this implementation to a reviewed revision; the digest is
not a signature or an assertion of authenticity. Parsed evidence reports also
include the SHA-256 of the exact submitted JSON bytes; retain those bytes for
reinspection.

There is deliberately no HTTP server, UI, database, agent-specific runtime,
automated mutation generation, general XML-to-executable-rule translation,
score, or project-wide approval. An external application may use the CLI's
JSON I/O without depending on Blood's internal ABI.

## Specification

The canonical skill and original provided XML are under
`../../pstack/skills/mutation-testing/`. The XML is preserved byte-for-byte
(including its original line endings) and pinned to SHA-256
`fe06d46ed2d711ec1ebe0f969310a5a71fb320a833328be17a8b64b7ace222fe`.
The original text and its source references were not independently validated
as research. They are specifications, not established facts.

The Blood XML scanner validates token structure, the document root,
identity/version, nesting, and distinct rule identifiers. DTDs and processing
instructions are refused by this narrow format. Other XML revisions are
refused, even if they reuse the same identity/version. The typed handlers
are **reviewed mappings**, not dynamically evaluated prose.

| XML rule | Implemented portion |
| --- | --- |
| verdict-states | Six exclusive declared statuses and matching record shape; non-behavioral outcomes cannot provide a kill witness |
| canary | A nonblank submitted difference and distinct source digest |
| equivalent-disposition | Requires a nonblank submitted rationale; outcome remains unresolved |
| survivor-rule | Requires submitted disposition; its adequacy is unresolved |
| restore-recheck | Comparable completed baseline/restoration records for the same source, command, test, count |
| diff-scoped | Distinct submitted revision IDs and one declared target; rejects other targets |
| workflow | Nonempty mutant inventory and record consistency |

Each mapping is **partial**. Remaining criteria/rules are listed as deferred.
In particular, firm mutation coverage's timeout treatment is not inherited;
timeouts are unresolved, never kills. Scoring, thresholds, equivalent-mutant
proof, actual diff scope, process provenance, weakened assertions, and full
campaign execution are not implemented.

## Build and run

Use [Blood 0.0.22](https://github.com/anomalyco/blood/tree/v0.0.22), with
Clang 16 or later for native execution. The package lock pins upstream
`pkg/xml` to the official v0.0.22 commit. The compiler is pre-alpha; upstream
explicitly warns about ownership-checker gaps, unaudited cryptography and
lack of pre-1.0 compatibility. This is an experimental local tool, not a
production security boundary. The official [agent skill](https://github.com/anomalyco/blood/tree/v0.0.22/skills/blood)
and documentation informed the implementation.

```sh
cd api/skill-verification
blood pkg fetch
blood test --engine vm
blood check
blood lint
blood build -o ./skill_verification

./skill_verification \
  ../../pstack/skills/mutation-testing/specification.xml \
  tests/submitted-fixture.json
```

The executable accepts exactly two bounded, regular, non-symlink input files.
It uses no process or network capability. Output is one JSON document on
stdout; errors reading the inputs are represented as structured input errors.
Do not use untrusted paths outside an application's own workspace authorization
boundary. The schema is described in `evidence.schema.json`. Structural JSON
validation and the rule checks are implemented in Blood; using the schema
alone does not implement the adjudicator.

| Exit | Meaning |
| --- | --- |
| 0 | `evidence_consistent`: no contradiction or unresolved condition identified by this limited record checker |
| 1 | `evidence_rejected`: contradictory or unsupported submitted records |
| 2 | `evidence_unresolved`: prerequisite or disposition is not established |
| 3 | `input_error`: unreadable or oversized input, unsupported specification or contract, malformed JSON, or wrong field shape |
| 4 | Output I/O failure; no usable verdict is guaranteed |

Every structured result declares `execution_observed: false` and
`transcript_interpreted: false`. No other process-execution verdict is
supported. `submitted_counts` counts records, including rejected records;
it is not a detected-mutant count. Do not use these counts as a score.

A completed-pass record requires nonblank test identity, command, output,
a digest and a nonzero submitted test count with exit status 0. A claimed
behavioral failure additionally requires the declared `assertion_failure`
outcome and nonzero exit code, successful mutant build, matching test/command,
nonblank diff and distinct digest. Exit codes must be null or 0–255; completed
test counts must be compatible with the baseline, and a claimed kill may not
also carry a disposition. NUL and ASCII control-only strings are not witnesses; Unicode visibility is
not established. The tool does not establish that these
claims are true. Invalid, timeout, no-coverage, survived and equivalent
records remain unresolved even where their fields are compatible. This is
conservative because the full campaign and risk-calibrated thresholds are
not implemented.

## Independent uses and verification

From this directory, after building the native executable:

```sh
python3 tests/test_cli.py ./skill_verification
python3 tests/probe_adjudicator.py ./skill_verification
```

The second command compiles three deliberately weakened, temporary copies of
the adjudicator and requires named independently written CLI assertions to
detect the changes. It does not mutate application code. The unmodified
executable is exercised before and after, with original source bytes checked.
See [the bounded verification record](tests/verification-record.md) for the observed experiment.


The skill follows the Agent Skills packaging model: an agent can load the
Markdown and then invoke an independent checker. The checker is also directly
usable by other applications and CI tools. No host must import or evaluate
checker's source as prompt text.

Design rationale (based on the [System Design Handbook's requirements,
boundaries, contracts and trade-offs framework](https://www.systemdesignhandbook.com/guides/system-design/)):
the functional requirement is bounded record adjudication; the reliability
requirement is to distinguish contradictory, incomplete and unreadable
inputs. The CLI with versioned JSON is the process boundary, not a transport
choice that callers must adopt forever. The XML inventory, input contract,
adjudication and transport are separate modules. This minimizes coupling and
makes failures observable without a database, network service or UI. No
performance or scaling target has been measured, so adding distributed
infrastructure has no demonstrated benefit.

Prior art motivating the boundary:

- [Agent Skills specification](https://github.com/agentskills/agentskills):
  portable discovery and activation, not proof of execution.
- [tstack's babysit-pr](https://github.com/t3dotgg/tstack/tree/main/skills/babysit-pr):
  native harness tool or independent script, sharing an instructional skill.
- [Datalayer execution protocol](https://github.com/datalayer/agent-skills/blob/main/agent_skills/toolset.py):
  execution transport errors separated from subprocess output and status.
- [NVIDIA SkillEvaluator starter](https://github.com/NVIDIA/SkillEvaluator/blob/main/examples/starter/README.md):
  known-bad fixtures and incomplete evidence remain distinct from a successful evaluation.
- [Stryker report schema](https://github.com/stryker-mutator/mutation-testing-elements/blob/master/packages/report-schema/src/mutation-testing-report-schema.json):
  typed, per-mutant records; its [metric definitions](https://github.com/stryker-mutator/mutation-testing-elements/blob/master/docs/mutant-states-and-metrics.md)
  count some timeouts as detected, which this slice intentionally does not.

The next bounded slice is a runner for one isolated fixture target that
captures actual process observations, inventories the exact mutants, records
before/after state, and verifies restoration. It should produce evidence from
the runner, not rely on agents asserting that work was executed. Do not expand
to additional tools or agent harnesses until that execution boundary is
exercised independently.
