---
name: proposal-to-epics-and-tasks
description: 'Turns a proposal, SOW, or scope document into a lean, standardized set of epics and tasks in a spreadsheet, with each epic and task anchored to a scope item, deliverable, or success criterion, plus a coverage matrix and an out-of-scope register. Can also review an existing backlog against the proposal and rebuild it. Use when the user asks for epics and tasks, a work breakdown, or a backlog cleanup from a proposal, or invokes this skill by name.'
---

# Proposal to epics and tasks

The proposal is the only source of truth. The output is a small, deliverable-oriented breakdown that a delivery team can assign and verify. Every epic and task traces to the proposal, and every scope item, deliverable, and success criterion in the proposal lands in at least one task.

## Inputs

- Required: the proposal, SOW, or scope document. Read all of it, including tables and diagrams.
- Optional: an existing backlog (epics and tasks exported as a sheet). When it is given, keep its structure of epics containing tasks, and improve the content inside that structure.
- If the proposal is missing, ask for it. Never write from memory or from a similar project.

## Ignore

Timelines, sprints, milestones, phases, and rollout schedules. The breakdown describes what is built and verified, not when. Where the proposal names a phase, use it only as a label for the environment or release the work targets (for example "Phase 1 environment").

## Step 1. Build a fact sheet

Pull each item below from the proposal and note its section number. Do this before naming any epic.

- Workstreams or deliverable domains, with their scope bullets.
- Deliverables, each with a name and an owner if stated.
- Success criteria and acceptance scenarios, with their numbers.
- Non-functional requirements (security, performance, observability, privacy).
- Technology stack and fixed decisions.
- Integrations and dependencies on the client.
- Out-of-scope items, listed word for word.
- Open decisions and prerequisites the client owes.

## Step 2. Define epics

1. Use one epic per proposal workstream or deliverable domain. If the proposal has numbered workstreams, use them as they are.
2. Split by deliverable and domain boundary, not by lifecycle stage and not by technical layer. A "testing" or "deployment" epic is valid only when the proposal lists it as its own workstream.
3. Keep epics Mutually Exclusive and Collectively Exhaustive. The tasks of all epics together cover 100% of the in-scope work, and no task sits in two epics.
4. Aim for 4 to 8 epics. Name each with a noun phrase plus the proposal section.
5. A cross-cutting requirement (security, observability, privacy) is not an epic. It becomes a task in the epic that owns the component, and a line in the coverage matrix.

## Step 3. Define tasks

A task is a work package: one deliverable, one verifiable outcome, one responsible role.

1. Write the name as a verb and an object: "Implement repeat-request response reuse". Use the same verb for the same kind of work throughout (Provision, Define, Implement, Load, Run, Write, Deploy, Hand over).
2. Write a definition of done that a reviewer can check, using the proposal's own numbers and terms (counts, thresholds, named artifacts).
3. Add the proposal anchor: section number, scope bullet, and success criterion number.
4. List technical dependencies only, as task IDs. Never add dates or sprint labels.
5. Size test. Merge two tasks when they have no separate acceptance check or when one cannot start or finish without the other. Split a task when it carries two success criteria or two owners. A task that takes minutes, or that restates a step of another task, is a step, not a task.
6. Plan for 3 to 8 tasks per epic. More than 8 signals layer repetition or over-splitting. Fewer than 3 signals that the epic may be a task.
7. Test, deployment, and documentation work follows the same rule: one task per named deliverable in the proposal, and no more.

## Step 4. Avoid these flaws

Check the draft against each flaw. `references/flaws-and-checks.md` holds the evidence pattern and the fix for each.

1. Layer repetition: the same pipeline (environment, API, ingestion, logic, prompts, test, deploy) restated inside several epics.
2. Misclassification: a task filed under an epic whose workstream does not own that work.
3. Out-of-scope drift: internal tooling, process logging, or production-grade work that no scope item requires, or that the out-of-scope list excludes.
4. Wording that implies out-of-scope work, for example "production go-live" where the proposal limits scope to a phase environment.
5. Compound tasks that bundle separate success criteria.
6. Missing core scope: an explicit scope bullet, deliverable, or acceptance scenario with no task.
7. Vague or renamed requirements, such as "caching" for a requirement that specifies idempotent reuse keyed by named fields, or "write documentation" with no named deliverable.
8. Duplicate tasks created by splitting one requirement across epics, then re-listing it in each.

## Step 5. Coverage check

Build the coverage matrix: one row per scope bullet, deliverable, success criterion, acceptance scenario, and non-functional requirement. Each row lists the task ID that covers it. A row with no task is a gap, so add a task or record why the item is covered by another task. Then read the out-of-scope list and confirm that no task contradicts it.

## Step 6. Output

Create one spreadsheet (xlsx or an online sheet) with these tabs:

| Tab | Content |
|---|---|
| Summary | Task and epic counts, before and after if a backlog was given, and the reduction as a formula. |
| Lean WBS | ID, Name, Type (Epic or Task), Proposal Anchor, Definition of Done, Depends On. Epic row first, then its tasks. |
| Coverage Matrix | Each proposal requirement, its section, and the covering task IDs. |
| Out-of-Scope Register | Each excluded item, its section, and the check that no task covers it. |

When an existing backlog is given, add these tabs:

| Tab | Content |
|---|---|
| Flaw Findings | Each flaw found, the evidence (task IDs and counts), and why it fails against the proposal. |
| Traceability | Each original task, its original epic, the new task or tasks, the flaw category, the action (merge, reclassify, split, remove), and the justification anchored to a proposal section. |
| Merged Source Tasks | Each new task and the original tasks merged into it. |
| Coverage Gaps | New tasks that have no original task. |

Use IDs in the form E1, E1-T01. Keep one font and one header style. Counts and percentages are formulas.

## Step 7. Check before delivery

- Every task has an anchor and a definition of done.
- Every proposal requirement appears in the coverage matrix.
- No task contradicts the out-of-scope list.
- No timeline, sprint, or milestone appears anywhere.
- Names follow the verb and object pattern, and one term is used for one thing.
- Counts in the summary match the tabs.
- When a backlog was reviewed, every original task appears once in the traceability tab.

Report the result in a few lines: the counts, the main flaws found, and any gap or open decision. Do not describe every task in the reply, since the sheet holds them.
