This is a Blood package (`package.blood` + `.blood` files).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

Before expanding a bounded capability, use the independent evaluation process
in [tests/eval/protocol.md](tests/eval/protocol.md). Have a reviewer independent
of implementation define a difficult in-scope case and expected observations;
freeze the evaluation before candidate execution, retain the observed results,
and investigate material discrepancies before expanding. Previously revealed
cases are regressions, not fresh independent evaluations. Run applicable
earlier tests as well. Do not infer repository correctness from a matched
evaluation.
