---
name: setup-pstack
description: Configure which models pstack uses per role and at what reasoning budget. Detects your available models and writes an always-applied rule that overrides the skill defaults. Use for /setup-pstack, "configure pstack models", "pstack budget", or changing pstack's model choices.
---

> Portable use takes precedence over host-specific steps below. Resolve /skills by reading sibling SKILL.md files. Use available tools and permitted models. If delegation is unavailable or unauthorized, run separate passes yourself and disclose the limitation. Use accessible history only. Skip missing integrations and report any verification gap. Never require Cursor, write its settings, or enable automation without explicit authorization.

# Configure pstack

List the models and reasoning settings the current host actually exposes. Ask for role preferences and budget. If there is only one model, use it for every role. Return the mapping in chat and use it for this session. Persist it only when requested, in the host’s supported project instructions. If a role requires independent review that the host cannot provide, flag that limitation.
