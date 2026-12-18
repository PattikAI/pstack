---
name: 10x
description: Use for a final simplification pass on a draft before shipping. Return the leanest version that still meets the acceptance criteria.
---

# 10x

Run this loop on the requested draft. Higher signal, fewer defects — never more words, abstractions, or features.

## Rules

1. **Identify shortcuts.** Name likely failure modes and preserve safeguards against them.
2. **Write a binary rubric first.** Establish 3–5 falsifiable pass/fail criteria before drafting.
3. **No persona theater.** No unrequested design patterns, premature abstractions, or bloated explanations.
4. **Critique the first draft adversarially.** Find where it breaks, what assumptions are unverified, and which edge cases fail.
5. **Run a subtraction pass.** Remove redundancy while preserving safety checks, accessibility and required documentation. If two solutions work equally, ship the smaller one.
6. **Verify externally.** Validate against tests, compiler, linter, or a concrete counterexample. Never self-certify.

## Done when

- Every rubric criterion is satisfied
- A subtraction pass stripped all redundant code, prose, and over-engineering
- The artifact passed an external check, or any unverifiable gap is stated in one line
