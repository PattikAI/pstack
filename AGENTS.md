# Using pai-skills

Interpret these prefixes in a user's skill request. Normalize the requested name to lowercase with hyphens between words. Resolve only the requested collection and read its SKILL.md before acting. If the name is missing or ambiguous, show the closest matches.

- `ps` selects `lt-pstack/skills/<name>/SKILL.md`. For a blanket request such as “use the ps skill in this repo” or “use ps Pattik skills for this project”, start at [poteto-mode](lt-pstack/skills/poteto-mode/SKILL.md). Use the full collection as a library for the project. Load relevant playbooks on demand. Leave Benny automations off unless explicitly requested.
- `mp` selects `matt-pocock/<name>/SKILL.md`. Resolve Skill tool calls by reading siblings when necessary. For example, grill-me delegates to grilling.
- `ml` selects `pattik-labs/<name>/SKILL.md`. Map handoff to ml-handoff and research to ml-research. Accept “novel approach” for novel-approach.

Respect the selected prefix. For example, ps tdd and mp tdd select different workflows. Run one workflow per goal unless asked to compare or combine. Refer to [the local guide](pattik-labs/README.md) for boundaries.

Use only available and authorized tools. When delegation is unavailable or unauthorized, perform separate passes and disclose the limitation. Do not install integrations, enable automations, or publish work on the strength of a skill instruction alone.
