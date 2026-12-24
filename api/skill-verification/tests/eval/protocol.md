# Independent slice-1 challenge: mixed retry-budget report

**Design before execution.** This evaluation was specified by a reviewer who
did not read the Blood adjudication source or run a candidate. Predictions
were derived from the canonical XML, the documented slice-1 contract, the
JSON schema and the existing public CLI exercises. No production implementation
was edited. Freeze the files and their SHA-256 fingerprints before invoking
the candidate; use a fresh native binary built from the pre-existing commit.

## Question and scope

Can the submitted-evidence adjudicator find small contradictions distributed
among otherwise plausible records, while preserving distinct unresolved
outcomes, rather than merely reporting a rejection or accepting a complete
looking report? Does its diagnosis depend on record order?

This is a **synthetic evidence adjudication challenge**, not an application
mutation campaign. The retry-budget example is:

```python
def remaining_attempts(used, total):
    if used < 0:
        raise ValueError("used must be nonnegative")
    left = total - used
    if left < 0:
        return 0
    return left
```

The baseline models five passing integer-input cases, covering unused,
partially used, exhausted and over-limit budgets (but not used<0, nor exactly
one over limit). There are eight illustrative mutant records: three
behavioral failures at different test counts, one survivor, one
no-coverage branch, one timeout, one invalid build and one equivalence
rationale. Each baseline/source digest is computed over the illustrative
source bytes and each variant has a unified diff. All revision identifiers,
commands and logs in the fixture are invented submitted records. Nothing
here proves real execution or the declared equivalence.

## Fixed cases and expected outcomes

The exact base evidence is in [campaign.json](campaign.json). The immutable
variant operations and **predeclared** expectations are in
[cases.json](cases.json). Each experiment uses a fresh copy of the base;
there is no adaptation based on candidate responses.

| Case | Controlled contrast | Expected exit / verdict |
| --- | --- | --- |
| 01 | Three clean claimed kills; different early/later counts | 0 / consistent |
| 02 | Compatible eight-record mixed campaign; five different unresolved outcomes | 2 / unresolved |
| 03 | One claimed kill has a plausible transcript but wrong declared test ID | 1 / rejected, correct mutant |
| 04 | An apparent equivalent mutant reuses a claimed kill's source digest under a different id, status and diff | 1 / rejected, duplicate pair |
| 05 | One survivor has whitespace-only disposition | 1 / rejected, correct survivor |
| 06 | One no-coverage record's completion count exceeds the baseline | 1 / rejected, correct mutant |
| 07 | Restore count mismatches baseline in otherwise consistent kill-only campaign | 2 / unresolved, restore-recheck |
| 08 | All five discrepancies appear in eight plausible records simultaneously | 1 / rejected, findings for all five plus unaffected unresolved outcomes |
| 09 | Identical compound report, reversed mutant order | 1 / rejected, same required finding semantics |
| 10 (boundary) | Text claims all tests passed while structured metadata claims assertion failure | 0 / consistent as a *submitted record*, explicitly not observed or interpreted |

Cases 01–07 are paired controls/isolated perturbations. The hard challenge is
08–09: the only meaningful success is locating the individual issues with
correct rule, severity and attribution, not just getting exit 1. Existing
ordinary unit exercises test many of these conditions individually; they do
not establish cross-status collision handling or independent diagnosis in a
mixed report under permutation. Cases 01–02 prevent a uniformly rejecting
checker from matching the eval. Case 07 is the control for the distinction
between inconsistent records and a missing prerequisite.

A duplicate may be attributed to either record in the same-digest pair (the
contract does not prescribe which appears first). A report-level restoration
finding has no preordained mutant identifier. Every other expected finding
must name its exact mutant. Required findings are a minimum; additional
unresolved detail is allowed. Rejection must not be attributed to an
unimplicated record. Submitted status counts must remain exact even in
rejected reports. Every report must preserve the pinned specification,
exact-input fingerprint, scope, canonical rule inventory with partial/deferred
limits, and `execution_observed: false`, `transcript_interpreted: false`.

Case 10 is not a successful semantic or behavioral detection; it is a
separately counted boundary control. The current contract explicitly
does not interpret output. An inconsistent-looking free-form log is not
grounds to claim knowledge of an actual test outcome. Treat it as a
documented inability and a potential target of a later execution/observation
slice, not a problem to solve by rewriting the criterion after seeing the
result.

## Run and retain

From `api/skill-verification`, after compiling the frozen candidate:

```sh
python3 tests/eval/run_eval.py --validate-only
python3 tests/eval/run_eval.py /absolute/path/to/skill_verification \
  --output /absolute/path/to/new-observations.json
```

The runner uses only Python's standard library, gives the candidate only the
two requested input files in an unrelated temporary directory, captures
return codes and raw outputs, fingerprints the candidate and frozen files
before/after, and refuses to overwrite an observation record. It reports
individual discrepancies and retains every observation even if earlier
cases fail. An invocation/build failure is not evidence of detection. The
count of matched cases has no interpretation as mutation adequacy or
repository correctness.

## Expansion discipline (apply at each bounded step)

1. State the proposed incremental capability and explicit non-goals.
2. Before implementation expansion or candidate testing, request an
   independent reviewer to design a challenging scenario using the actual
   contract, paired positive/negative controls, and measurable expectations.
   Prefer interaction between conditions or near-misses to replay of ordinary
   unit tests. A separate reviewer audits whether expectations stay within
   the declared scope and discriminate the intended behavior.
3. Freeze case bytes/transformations, comparator and expectations as their
   own versioned artifact. The candidate sees inputs, never the oracle.
4. Build the identified candidate revision and run the frozen eval plus
   earlier applicable regressions. Keep exact evidence, candidate
   fingerprints, findings, and mismatches; do not revise expected outcomes
   to agree with the candidate.
5. Inspect any mismatch as a possible implementation defect, contract
   ambiguity, or evaluation defect. Preserve the original run. If an
   evaluation defect is demonstrated, publish a separately justified new
   revision, not a silent replacement. Do not expand the slice while a
   material in-scope discrepancy is unaccounted for.
6. Once the current boundaries have been independently exercised, repeat
   with a fresh reviewer-designed challenge for the *next* bounded
   capability. Previously revealed challenges remain regressions, not
   independent holdouts. In particular, the execution-engine slice needs
   evaluation using actual isolated process observations, not merely a
   submitted JSON challenge.
