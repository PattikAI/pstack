# Pattik Labs skills

Use the smallest workflow that delivers the requested result. The examples below double as checks when editing skill instructions.

| Call                                                       | Try it on                                  | Expected result and boundary                                                                                                           |
| ---------------------------------------------------------- | ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| [ml 10x](10x/SKILL.md)                                     | Simplify a release draft                   | A shorter verified draft that retains all requirements. Use auditor for a report without edits.                                        |
| [ml auditor](auditor/SKILL.md)                             | Check a spec for missing error handling    | Findings with location, severity and evidence, or explicit coverage and gaps. Use mp code-review for a branch diff against a ticket.   |
| [ml context-40pct](context-40pct/SKILL.md)                 | Decide whether a long session should reset | A reasoned continue, trim or checkpoint decision. No invented percentages. The ps context principle covers ongoing context management. |
| [ml debug](debug/SKILL.md)                                 | Fix a consistently failing unit test       | A minimal reproduction and regression test. Choose mp diagnosing-bugs for intermittent failures or performance investigations.         |
| [ml handoff](ml-handoff/SKILL.md)                          | Pause after a failed build                 | An inline checkpoint with evidence and a next command. Choose mp handoff for a temporary file for another agent.                       |
| [ml human-ui](human-ui/SKILL.md)                           | Review a settings page at two widths       | Observed layout and keyboard issues, with explicit gaps when the UI cannot be rendered.                                                |
| [ml novel approach](novel-approach/SKILL.md)               | Find a cheaper way to run a test suite     | A baseline, unconventional alternatives and one measurable experiment. Use ps reframe to question the premise itself.                  |
| [ml research](ml-research/SKILL.md)                        | Verify a version-specific API claim        | A brief sourced answer in chat. Choose mp research for a durable research note.                                                        |
| [ml skill judge](skill-judge/SKILL.md)                     | Test a novelty protocol for real effects   | Paired ablations, separate divergence and novelty scores, and independent evidence of compliance.                                      |
| [ml technical romanticism](technical-romanticism/SKILL.md) | Refine a research cover                    | A clear reading order, restrained palette, and checked export without fake data or ornamental UI.                                      |

## Adding a skill

Use one lowercase, hyphenated directory per skill. Match the name to the directory, describe when to use it, and include an observable outcome. Put optional Markdown references under references/. Review any new executable or integration separately.

```markdown
---
name: review-migration
description: Use before a release to review a proposed database migration for rollback gaps.
---

Read the migration and rollback plan. List irreversible steps with file locations and suggest a test for each.
```

Add a distinguishing example to this table and run `npm test` at the repository root.
