---
name: context-40pct
description: Use during a long session to decide whether to trim history, continue, or prepare a checkpoint when context pressure rises.
---

# Context 40% rule

Treat 40% as a reminder to review context use. Model limits and task complexity vary. Never invent a utilization estimate.

1. Check the host's context meter if available. Otherwise look for repeated work, forgotten decisions, or bulky tool results.
2. Keep the goal, user constraints, decisions, open questions and verification evidence. Replace lengthy logs with precise pointers. Retrieve missing evidence when needed.
3. Continue if the task remains coherent. If context is tight, recommend compaction or a fresh session and explain what would be lost. Preserve a checkpoint before any authorized reset.
4. Return a one-line decision with the observed reason. Use ml-handoff for a full transfer only when requested.
