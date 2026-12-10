# agent-skills

[Agent Skills](https://agentskills.io/specification) for coding agents. Each skill is a folder under `skills/` with a `SKILL.md`, in a format read by Claude Code, Cursor, Codex, GitHub Copilot, Windsurf, Gemini CLI, and others.

| Skill | What it does |
|---|---|
| [writing-technical-documentation](skills/writing-technical-documentation/SKILL.md) | Writes, updates, audits, and exports technical docs from evidence in the code: one overall technical document with a table of contents (your own or a default), or any single type or named style. Includes tools that inventory a repo, check a doc's references against it, flag AI writing patterns, audit a doc set, list docs a diff affects, and convert to Word, PDF, or HTML through pandoc. |
| [developer-handover-from-proposal](skills/developer-handover-from-proposal/SKILL.md) | Turns a client proposal or SOW into a developer handover Word document of about 3 pages, built with pandoc: what to build and expect, scope boundaries, ownership, architecture, tests and handover package, plan, and client prerequisites. Marks each item fixed, recommended, open, or agreed after the proposal, and flags every gap instead of inventing it. |
| [aws-architecture-diagram](skills/aws-architecture-diagram/SKILL.md) | Turns a proposal, design doc, notes, or a plain prompt into a clean top-level AWS architecture diagram with the standard AWS service icons: PNG, SVG, and an editable draw.io file, plus a notes table so no detail from the source is lost. Downloads the icons on demand from open sources, draws from a small JSON spec with a standard-library renderer, and checks the result against the source. |
| [hipaa-code-readiness](skills/hipaa-code-readiness/SKILL.md) | Scores a codebase against the HIPAA Security Rule technical safeguards from evidence in the code and config, with an optional scope document for context. Builds a PHI map, scores 12 control domains from 0 to 4 with a confidence level, lists findings with file and line, and lists what code cannot prove (BAAs, policies, risk analysis). Covers LLM and AWS data flows. A standard-library scanner finds leads such as PHI in logs, plain HTTP, disabled TLS checks, secret-like literals, and unencrypted storage, and never prints the matched line. Read-only until you approve fixes. |
| [work-breakdown-structure](skills/work-breakdown-structure/SKILL.md) | Turns a proposal, SOW, requirements, or any scope document into a standardized breakdown of epics, features, user stories, and tasks in a spreadsheet, anchored to the source with a coverage matrix and an out-of-scope register. Asks first which structure and working mode you want: a structured run or human-in-the-loop with approval gates. Can also review and rebuild an existing breakdown. |
| [technical-writing](skills/technical-writing/SKILL.md) | Writes or rewrites sentences in plain, precise technical English for any channel: slides, Teams or Slack replies, emails, documentation, and proposals. Sets rules for each sentence (concrete subject and verb, one idea, one term per thing), for neutral comparison with another system, and for words and patterns to avoid, then a pre-send check. Runs only when asked. |

## Install

With the [skills CLI](https://skills.sh), which needs Node.js:

```bash
npx skills add ramkumar-r-goml/agent-skills --skill writing-technical-documentation
```

Add `-g` to install for your user instead of the current project, and `-a claude-code` to choose an agent.

Or clone this repo and run [install.sh](install.sh), which links each skill into your user directory for agents that read `.agents/skills` and for Claude Code:

```bash
./install.sh
./install.sh --project ~/code/myrepo --copy
```

Where each agent looks, if you prefer to copy a folder by hand:

| Agent | Project | User |
|---|---|---|
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Cursor | `.agents/skills/` or `.cursor/skills/` | `~/.agents/skills/` or `~/.cursor/skills/` |
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| GitHub Copilot | `.agents/skills/` or `.github/skills/` | `~/.agents/skills/` or `~/.copilot/skills/` |
| Gemini CLI | `.agents/skills/` | `~/.gemini/skills/` |
| Windsurf | `.windsurf/skills/` | `~/.codeium/windsurf/skills/` |

Cursor and Copilot also read `.claude/skills/`, so a skill installed in both places can appear twice.

For a tool with no skills support, copy [AGENTS.md](AGENTS.md) into your repo. It tells any agent to read the skill first.

## Update

Find and install newer versions:

```bash
npx skills check
npx skills update writing-technical-documentation
```

To stay on one release, pin its tag with `#`. In `owner/repo@name`, `name` selects a skill and does not pin a version. Keep the quotes, because some shells treat `#` as special:

```bash
npx skills add 'ramkumar-r-goml/agent-skills#v2.0.0' --skill writing-technical-documentation
```

See [CHANGELOG.md](CHANGELOG.md) for what changed.

## Develop

Run the tests before pushing. They need only Python 3.11 or later, and git:

```bash
python3 -m unittest discover -s tests
```

Tests that run real conversions are skipped unless pandoc and Typst are installed. CI installs both and runs them on pull requests and on pushes to `main`.

To add a skill, create `skills/<name>/SKILL.md` with `name` (matching the folder, lowercase kebab-case) and `description` frontmatter, and keep it under 500 lines by moving detail to `references/`. [tests/test_skill_format.py](tests/test_skill_format.py) checks this for every skill.

To test a skill's effect on an agent's output, see [docs/evaluating.md](docs/evaluating.md). The research behind this skill's rules is in [docs/research.md](docs/research.md).

## License

[MIT](LICENSE)
