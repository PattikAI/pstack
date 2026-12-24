---
name: mutation-testing
description: Assess whether submitted mutation-testing evidence distinguishes a behavioral failure from execution failures. Use when reviewing agent-written tests or a mutation report.
---

# Mutation testing

Read [the supplied specification](specification.xml) before planning a campaign.
Treat it as requirements, not as proof that a campaign was executed.

Pattik's first executable slice is an optional, independently invocable
evidence adjudicator. It is distributed from the pstack source checkout, not
installed as a bundled executable by this skill. Follow the source checkout's
`api/skill-verification/README.md` to build and invoke it. If the executable
is unavailable, state that the evidence has not been mechanically adjudicated.

Never treat the checker accepting a submitted record as proof of a mutation
campaign, the correctness of an oracle, or repository correctness. Preserve
the raw report and investigate unresolved results. Do not infer a mutation
score from the checker.

If a reviewed build of the checker is available, invoke it with the path to
this skill's `specification.xml` and a submitted JSON report:

```sh
skill_verification /path/to/this/skill/specification.xml /path/to/evidence.json
```

Use the report's `verdict`, `findings`, `rule_mapping` and explicit
`execution_observed` / `transcript_interpreted` fields. A zero exit status
means only that the submitted record is consistent within this slice's limited
contract. It is not permission to merge or a substitute for executing tests.


For a caller-authorized, trusted two-file Python fixture, the independent
execution engine is documented in the source checkout at
`api/execution-engine/README.md`. It applies one exact full-line mutation
in a copied workspace, captures separate compile/test phases and reruns the
baseline after restoring source bytes. Read its report, phase artifacts and
restoration result. Never treat a timeout, compilation error, runtime error,
uncovered line, skipped suite or failed restoration as a behavioral detection.
The runner is not a security sandbox. Its local observed-execution report is
distinct from the submitted-evidence checker; do not invent Git provenance
or turn a local outcome into repository-wide approval.
