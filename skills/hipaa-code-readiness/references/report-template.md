# Report template

Write the report as one Markdown file, `hipaa-readiness-report.md`, in the folder the user names. Keep it to what a lead can read in ten minutes. Never put a secret value or a real PHI value in it.

```markdown
# HIPAA technical readiness: <project>

Date: <date>. Reviewed by: <agent, with the user's name>. Commit: <short hash or "not a git repo">.
Scope: <what was read, which folders, which environment, whether anything was run>.
Basis: HIPAA Security Rule technical safeguards (45 CFR 164.312) as read from the code. This is an engineering readiness score, not a compliance determination or legal advice.

## Result

Score: <n>/100. Band: <Strong | Adequate | Partial | Weak>. <Cap note if a Critical finding applies.>
<Two or three sentences: what is solid, what is the biggest risk, what to fix first.>

## PHI map

| Data | Enters at | Stored in | Leaves to | Evidence |
|---|---|---|---|---|

Source of the map: <scope document, code only, or both>. Mismatches between the scope document and the code are listed under Open questions.

## Scores by domain

| Domain | Score (0-4) | Weight | Confidence | Basis in one line |
|---|---|---|---|---|

N/A domains: <list with reason>.

## Findings

Ordered by severity. One row each.

| ID | Severity | Domain | Where | What the code does | Why it matters | Fix |
|---|---|---|---|---|---|---|
| F1 | Critical | | `path:line` | | | |

## Signals reviewed and dismissed

<Short list: scanner signals read in context and judged not a problem, with the reason. Test fixtures with synthetic data go here.>

## Services that receive PHI

| Service or endpoint | Where used | BAA coverage status |
|---|---|---|

## Proposed rule changes (not in the score)

| Proposed requirement | Status in this code |
|---|---|
| Encryption of ePHI at rest and in transit | |
| Multi-factor authentication | |
| Vulnerability scanning | |
| Technology asset inventory and network map | |

State of the proposal when checked: <date and source>.

## Not verifiable from code

| Item | Who must confirm |
|---|---|

## Open questions

<Numbered. Each one blocks or changes a score.>

## Fix order

<Numbered list of the first five to ten fixes, by risk reduced per effort. No changes are made until the user approves.>
```

Rules for the report:

- Every finding cites a file and line, or a config path. A finding without evidence goes under Open questions.
- Say what you did not read. A partial scan gets a Low confidence tag, not a quiet pass.
- Do not call the project "HIPAA compliant" or "non-compliant". Use the band and the findings.
- Write fixes as one sentence each, naming the file or setting. Do not paste patches into the report.
- If a live-looking secret is found, write "secret found in `path:line`, rotate it" and nothing else about its value.
