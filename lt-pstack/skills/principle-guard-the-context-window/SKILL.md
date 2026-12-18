---
name: principle-guard-the-context-window
description: "Apply when context is filling up: large outputs, long files, repeated reads, fan-out planning. Route bulk to subagents; keep summaries in the main thread, not raw payloads."
disable-model-invocation: true
---

> Portable use takes precedence over host-specific steps below. Resolve /skills by reading sibling SKILL.md files. Use available tools and permitted models. If delegation is unavailable or unauthorized, run separate passes yourself and disclose the limitation. Use accessible history only. Skip missing integrations and report any verification gap. Never require Cursor, write its settings, or enable automation without explicit authorization.

# Guard the Context Window

**Why:** Context overflow degrades reasoning quality, creates compression artifacts, and halts progress.

**Pattern:**
- **Size phases and cap scope.** Limit files per phase, set turn budgets, account for mechanism costs.
