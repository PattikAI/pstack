# pai-skills

We use these skills at Pattik Labs to spend less time repeating instructions, diagnosing the same problems, and getting agents back up to speed.

Our [nine Pattik Labs skills](pattik-labs/README.md) are a small starting point you can adapt to your workflow. We also rely on two collections from the agent development community.

- **[Lauren Tan’s pstack](lt-pstack/README.md)** started as a Cursor plugin. We use its engineering playbooks, review practices, and verification techniques. It also includes tools for working with Grok Bot. Our copy adds guidance for agents that lack Cursor-specific features.
- **[Matt Pocock’s skills](matt-pocock/)** cover tasks we return to often, from stress-testing a plan to diagnosing a difficult regression. We selected 17 skills and kept their contents unchanged.

Anyone can use these skills free of charge and adapt them to their workflow. The imported collections retain their [pstack](lt-pstack/LICENSE) and [Matt Pocock](matt-pocock/LICENSE) licenses.

## Call table

| Prefix | Collection  | Example                                                                     |
| ------ | ----------- | --------------------------------------------------------------------------- |
| `ps`   | Lauren Tan  | `Use ps Pattik skills for this project.`                                    |
| `mp`   | Matt Pocock | `Use the mp grilling skill to stress-test this plan.`                       |
| `ml`   | Pattik Labs | `Use the ml novel approach skill to find a cheaper way to run these tests.` |

These are repository conventions. If your agent does not read [AGENTS.md](AGENTS.md) automatically, ask it to read that file first. A project-wide `ps` call makes all 60 regular pstack skills available and selects relevant ones as work proceeds. The three Benny automation skills stay inactive unless explicitly requested.

Before starting a project, try this prompt in a project copy.

> Review these skills against my development workflow. Identify duplicates, skills I am unlikely to use, and anything that would get in my way. Explain what you would remove, then prune the project copy once I approve the list.

## Maintaining this repository

Use Node 24 and Git. Review the scripts and lockfile before setup. Run the following from the repository root on each new clone.

```sh
npm ci --ignore-scripts
npm rebuild agnix --ignore-scripts=false --foreground-scripts
npm run hooks:install
npm test
```

The agnix step downloads its platform binary and checks the release checksum. Automatic npm installation scripts are disabled. Prettier formats our Markdown, rumdl checks Markdown rules, and agnix checks skills. No editor plugin or global skill installation is required.

| Command                | Purpose                                                             |
| ---------------------- | ------------------------------------------------------------------- |
| `npm run format`       | Format this README and Pattik Labs Markdown                         |
| `npm test`             | Check the tools, local skills, formatting, and imported file hashes |
| `npm run lint:imports` | Review upstream lint findings separately                            |
| `npm run upstream`     | Compare [pinned sources](sources.json) with GitHub                  |
| `npm run preview`      | Build a separate preview from the selected commits                  |

The local pre-commit hook reads the index. Pre-push checks each outgoing tip and runs npm audit on the pinned development dependencies. It needs registry access and blocks on audit failure. Neither hook runs scripts from the snapshots it inspects. These checks flag common risks and cannot establish what an arbitrary instruction or binary will do.

New plugins, external repositories, executable helpers, and changes to approved tooling require review. Review changes before running any modified tooling. To accept an intentional update, inspect the diff, update the policy in [scripts/audit.mjs](scripts/audit.mjs) if needed, run the tests, and reinstall the hooks from the reviewed tree. Hook installation records local fingerprints of the reviewed controls.

For collection updates, edit [sources.json](sources.json), preview the import and compare the generated folders. Apply the reviewed folders and imports.lock.json together. The [PattikAI fork](https://github.com/PattikAI/pstack) contains the full upstream repository. The preview reads only its original [pstack source](https://github.com/cursor/plugins/tree/main/pstack) and the selected [Matt Pocock skills](https://github.com/mattpocock/skills).
