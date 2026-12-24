# Observed evaluation: slice 1, 2026-12-24

- Candidate source commit: `f536b2a55ae4d0fb7b3e8509287367f4dc3d2aa9`.
- Frozen evaluation commit (published before execution):
  `8bb013e327b8bf570769d049f55d833c2adc8212`.
- Candidate was freshly built with Blood 0.0.22 and Clang 19.1.7 from the
  exact candidate commit in an independent worktree. SHA-256:
  `dd612afd35ac003ebf8b785fbed7f17a335099e9da06eb1d1b23c7b9c3423cc2`.
- Before the evaluation, all 38 existing black-box test methods completed
  with expected results against that binary.
- [Raw observed record](slice-1-mixed-retry-budget-v1.json) is the exact
  output file produced by the frozen runner. SHA-256:
  `fbf422bb18c71e183cc353731e1fbf76e116c76907401628eeeac31d8344ceaa`.
- Candidate and the four evaluation artifact fingerprints were unchanged
  during execution.

## Results against predeclared expectations

| Case | Expected exit | Observed exit | Observed findings |
| --- | ---: | ---: | ---: |
| Clean claimed detections | 0 | 0 | 0 |
| Compatible mixed campaign | 2 | 2 | 5 |
| Wrong test identity | 1 | 1 | 6 |
| Cross-status duplicate source | 1 | 1 | 6 |
| Missing survivor rationale | 1 | 1 | 5 |
| Impossible no-coverage count | 1 | 1 | 6 |
| Incomplete restoration | 2 | 2 | 1 |
| Compound discrepancies | 1 | 1 | 9 |
| Compound, reversed order | 1 | 1 | 9 |
| Uninterpreted transcript (boundary control) | 0 | 0 | 0 |

Nine core cases met all predeclared expectations, including required rule,
severity, mutant attribution, reported counts, and the rule inventory. One
separate boundary control also matched its specified expectation. These counts
are *case matches*, not mutation adequacy or repository-level assurance.

The hardest two cases exposed four contradictory mutant records and a distinct
unresolved restoration condition. They preserved unresolved timeout and
invalid-build findings, as required. The duplicate was attributed to
`e-negate` in original order and `k-subtract` in reversed order, both members
of the same conflicting pair. Each compound output also included unresolved
reachability/equivalence findings; additional unresolved detail was explicitly
allowed by the frozen comparator.

The boundary control submitted prose saying tests passed alongside structured
metadata claiming assertion failure. The checker classified the record as
consistent without interpreting it and properly reported no observed execution
or interpreted transcript. This is an existing capability limitation, not a
successful detection of deception.

## Independence and limitations

The first reviewer designed the challenge without inspecting the implementation
or invoking the candidate. A separate reviewer audited the frozen criteria
before execution, found no material scope or discrimination defect, and
recommended running unchanged. After the run, that reviewer independently
reconstructed each submitted input without importing the runner, compared
input fingerprints, parsed raw stdout, checked rule inventory, counts,
exit/verdict and required findings, and confirmed all ten observations against
the frozen criteria. Candidate and evaluation fingerprints also matched.

The evaluation checks finding rule, severity and attribution but not the
semantic quality of reason prose; additional unresolved findings are allowed.
It tests one reordered permutation, not all orderings. Every application
mutation record is synthetic. Actual campaign execution, authenticity, true
equivalence, transcript interpretation and completeness are still outside the
current implementation. This is a revealed evaluation suitable for regression;
a new reviewer-designed challenge is required for the next capability.

No adjudicator source was changed and no expansion was made.
