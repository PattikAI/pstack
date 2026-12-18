---
name: debug
description: Use for a repeatable local failure with a small reproduction. Isolate one cause and lock the fix with a regression test.
---

# Debug

Confirm the failure before changing production behavior. For intermittent failures, collect safe diagnostics and report uncertainty. Never replay a destructive operation on live data.

## Rules

1. **Reproduce first.** Run the failing command or test and observe the exact error in an isolated environment.
2. **State one hypothesis.** Write down what you believe is failing and what observation will prove or disprove it before changing code.
3. **One variable per step.** Change one thing, re-run the repro, read the result. Keep related changes together when the fix spans files.
4. **Ban symptom suppression.** No empty `try/catch`, no widened types, no arbitrary sleeps, no weakened assertions.
5. **Trace to the boundary.** Follow the bad value backward to where it first became invalid, not to the crash site.
6. **Lock with a regression test; strip scaffolding.** Add a test that fails without the fix and passes with it. Remove all temporary logs and breakpoints.

## Done when

- The original failure was reproduced, the root cause verified, and the repro now passes
- Zero tests weakened, zero errors swallowed, all debug scaffolding removed
