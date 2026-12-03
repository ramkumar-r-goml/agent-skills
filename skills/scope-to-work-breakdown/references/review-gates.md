# Working modes and approval gates

## Why gates sit on the plan

The highest-value review comes before the build, on the plan, so that later review only confirms the work followed a plan someone trusted. Approval is mandatory for high-impact, ambiguous, or hard-to-reverse steps. Routine steps run without a pause. Every pause shows the reviewer enough context to decide.

## Modes

| Mode | Behavior |
|---|---|
| Structured | Run steps 1 to 7 without pausing. Present the result with the decisions that need review listed first. |
| Human-in-the-loop | Pause at every gate below. Wait for approve, edit, or skip. |
| Hybrid | Pause only at Gate 2 and Gate 4. |

## Gates

Show each gate as a short summary, then ask for a decision. Offer: approve, change, or ask me to explain.

1. Gate 1, fact sheet: workstreams, deliverables, success criteria, out-of-scope list, assumptions made, and unclear items. Ask the user to confirm that nothing is missing.
2. Gate 2, epics: the proposed epic list with source sections, the number of items per epic, and a coverage preview (requirements with no epic). This is the most important gate. Hierarchy errors are expensive to fix later.
3. Gate 3, items: for each epic, the items with their definitions of done or acceptance criteria. Mark merges and splits against any existing breakdown.
4. Gate 4, final review: counts, coverage gaps, flaws found, open points, and the files to be written.

## Handling answers

- Record each decision and apply it in later steps.
- If the user changes the structure at a gate, redo only the affected levels.
- If the user does not answer, continue only with steps that can be reversed, state the assumption taken, and stop before writing the final files.
- Never treat silence as approval for the final output.

## Sources

- GitLab, "Build human checkpoints into the workflow".
- AWS Well-Architected, Agentic AI Lens, "Human-in-the-loop for critical decisions".
