# Skills

This repo holds Agent Skills packages (https://agentskills.io/specification) under `skills/`.

| Skill | Use it when |
|---|---|
| `skills/writing-technical-documentation/` | Preparing one overall technical document for a project, with the developer's own table of contents or a default; writing, rewriting, or auditing READMEs, architecture overviews, design docs, ADRs, API or CLI reference, runbooks, onboarding guides, postmortems, migration guides, docstrings, or AGENTS.md files; making docs sound less like AI; converting docs to or from Word, PDF, or HTML. |
| `skills/developer-handover-from-proposal/` | Given a client proposal, SOW, or scope document, writing a developer handover document (about 3 pages, Word file built with pandoc) for the developers who will build the project. |
| `skills/aws-architecture-diagram/` | Given a proposal, design doc, notes, or a prompt, drawing a top-level AWS architecture diagram (PNG, SVG, draw.io) with the standard AWS icons, or checking and redrawing an existing diagram against its source. |
| `skills/hipaa-code-readiness/` | Given a codebase and optionally a scope document, scoring its readiness against the HIPAA Security Rule technical safeguards from code evidence: a PHI map, a score per control domain, findings with file and line, items code cannot prove, and a fix order. |
| `skills/work-breakdown-structure/` | Given a proposal, SOW, requirements, or scope document, producing epics, features, stories, and tasks as a spreadsheet with source anchors, a coverage matrix, and an out-of-scope register, after asking the user for the structure and working mode (structured or human-in-the-loop), or reviewing and rebuilding an existing breakdown. |
| `skills/technical-writing/` | Writing or rewriting sentences in plain, precise technical English for slides, Teams or Slack replies, emails, documentation, or proposals, when the user explicitly asks for technical writing. |

Read a skill's `SKILL.md` first. Read files in its `references/` folder only when `SKILL.md` points to them.

## Working on this repo

- Test: `python3 -m unittest discover -s tests`
- Test one file: `python3 -m unittest discover -s tests -p "test_slop_scan.py"`
- Scripts use the Python standard library only. Do not add dependencies, because users run them with no install step.
- Keep `SKILL.md` frontmatter to `name` and `description`, since some agents ignore other keys.
- `evals/writing-technical-documentation/files/orderflow/` is a fixture with seeded errors, including a fake secret in `.env`. Do not fix it.
- After changing a rule in `slop_scan.py`, run `tests/calibrate_slop_scan.py` on human-written docs.
