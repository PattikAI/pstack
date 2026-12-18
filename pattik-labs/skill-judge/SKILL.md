---
name: skill-judge
description: Test whether an agent protocol changes actual behavior rather than just the wording. Use for judging novelty, instruction adherence, or protocol drift.
---

# Skill Judge

Judge the work, not the polish. Freeze the problems, success criteria, model and tool access before comparing runs.

## Rules

1. **Capture a baseline.** Use 5–10 representative problems when possible. Compare the same problems with and without the protocol. Keep the answer and any available tool calls or artifacts. If you cannot run a condition, label it untested.
2. **Remove one step at a time.** Hold all other steps fixed. Record the change in behavior or score attributable to the removed step. An unchanged result is evidence only for that test set; repeat ambiguous pairs. Picking the same approach repeatedly is a reason to ablate, not proof the protocol did nothing.
3. **Run adversarial cases.** Include an obvious answer that is right, an obvious answer that fails, a late-turn drift check, a novelty-versus-safety conflict, and a renamed version of the default answer. Set the expected behavior for each before seeing results.
4. **Score two different things.** Divergence is the number of distinct mechanisms considered, not phrasings. Score the winning mechanism for novelty: 0 = standard answer; 1 = different framing, same mechanism; 2 = a different mechanism within the domain; 3 = a justified mechanism from another domain; 4 = a specific contrarian claim backed by evidence. Check correctness and safety separately; a novel but wrong winner still fails.
5. **Require independent evidence.** Give an independent reviewer the protocol and raw output, not the author's self-assessment. For each required step report pass, fail, or not evidenced with a location or artifact. A mention is not evidence of execution. If an independent reviewer is unavailable, label the result a self-check.
6. **Make a decision.** Report which steps to keep, revise, or retest, and why. Show paired scores and at least one concrete failure or meaningful change if observed. Do not generalize from missing conditions or small, inconsistent samples.

## Done when

- Baseline and ablations are comparable, or missing conditions are explicit.
- Each tested requirement has a verdict and evidence; novelty and correctness are reported separately.
- The recommended changes are tied to observations, not to how persuasive the answers sounded.
