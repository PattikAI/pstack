---
name: ml-handoff
description: Use for an explicitly requested inline checkpoint before pausing work. Preserve verified state, dead ends, and one next action in under 60 lines.
---

# Handoff

Write one self-contained handoff so a fresh agent can resume without repeating dead ends.

## Rules

1. **Write one file or block.** Default to a single inline block. Write a file only if requested. Redact secrets, personal identifiers and private machine paths.
2. **State goal and status.** Summarize what is being built and where it stands in 2–3 sentences max.
3. **Separate Verified from Unverified.** List only tested/compiled/observed behaviors under **Verified**; flag the rest under **Unverified**.
4. **Record exact paths and symbols.** Reference repo-relative paths and key function names — never "the auth file" or "that helper."
5. **Document dead ends.** List approaches tried and ruled out, with why they failed.
6. **One concrete next step.** End with the exact first command, file edit, or question for the next session. Keep under ~60 lines.

## Done when

- A fresh agent reading only the handoff can run the next step immediately
- Every path, command, and constraint is explicit; the brief stays under ~60 lines
