---
name: proposal-to-epics-and-tasks
description: 'Turns a proposal, SOW, or scope document into a lean, standardized set of epics and tasks in a spreadsheet, with each epic and task anchored to a scope item, deliverable, or success criterion, plus a coverage matrix and an out-of-scope register. Can also review an existing set of epics and tasks against the proposal and rebuild it. Use when the user asks for epics and tasks, a work breakdown, or a cleanup of an existing breakdown from a proposal, or invokes this skill by name.'
---

# Proposal to epics and tasks

The proposal is the only source of truth. The output is a small, deliverable-oriented breakdown that a delivery team can assign and verify. Every epic and task traces to the proposal, and every scope item, deliverable, and success criterion in the proposal lands in at least one task.

## Inputs

- Required: the proposal, SOW, or scope document. Read all of it, including tables and diagrams.
- Optional: an existing set of epics and tasks (exported as a sheet). When it is given, keep its structure of epics containing tasks, and improve the content inside that structure.
- If the proposal is missing, ask for it. Never write from memory or from a similar project.

## Ignore

Timelines, sprints, milestones, phases, and rollout schedules. The breakdown describes what is built and verified, not when. Where the proposal names a phase, use it only as a label for the environment or release the work targets (for example "Phase 1 environment").

## Rules behind the method

These are widely used decomposition rules. The steps below apply them.

- 100% rule: the children of any element add up to exactly that element, with no missing and no extra work.
- Mutual exclusivity: elements at one level do not overlap, so a deliverable appears once.
- Deliverables, not activities: each element names an outcome that can be verified.
- Work package: the lowest level, with a unique ID, one responsible owner, and a size that can be estimated. The 8 to 80 hour range is a guideline, not a standard.
- Testable and small (INVEST): each task has a pass or fail definition of done and can be finished as one piece of work.
- Vertical slicing: split by deliverable and domain, not by technical layer or lifecycle stage.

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
9. Place tooling or accelerator installation in the epic that uses it, not in an environment epic, unless the proposal lists it as environment work.
10. A task that needs an environment built by another task is separate from it, so a run in Prod follows the Prod deployment and the dependency graph has no cycle.

## Step 5. Coverage check

Build the coverage matrix: one row per scope bullet, deliverable, success criterion, acceptance scenario, and non-functional requirement. Each row lists the task ID that covers it. A row with no task is a gap, so add a task or record why the item is covered by another task. Then read the out-of-scope list and confirm that no task contradicts it.

## Step 6. Output

Deliver the work as three documents when an existing breakdown was given, and as the improved set alone when none was given.

1. Original set: the existing epics and tasks, unchanged.
2. Change report: a document with the purpose and baseline, the result in numbers, the review rules used, each flaw with its evidence (task IDs and counts), the epic-level and task-level changes with reasons anchored to proposal sections, the decomposition rules applied, open points for review, and an appendix that lists every original task with its action, new task, and reason. Actions are removed, merged, split, and reclassified.
3. Improved set: a spreadsheet in the same structure as the original (an Epics sheet and a Tasks sheet). The Epics sheet has epic ID, name, proposal anchor, and a task count formula. The Tasks sheet has ID, title, epic, definition of done, proposal anchor, and technical dependencies.

When no existing breakdown is given, the improved set also carries a Coverage Matrix sheet (each proposal requirement, its section, and the covering task IDs) and an Out-of-Scope Register sheet (each excluded item, its section, and the check that no task covers it).

Use IDs in the form E1, E1-T01. Keep one font and one header style. Counts and percentages are formulas.

## Step 7. Check before delivery

- Re-read every task against the proposal sections it cites. Check each number (counts, thresholds, named artifacts) and confirm that each success criterion has one owning task.
- Check the dependency graph for cycles and for dependencies on tasks that cannot start earlier.
- Every task has an anchor and a definition of done.
- Every proposal requirement appears in the coverage matrix.
- No task contradicts the out-of-scope list.
- No timeline, sprint, or milestone appears anywhere.
- Names follow the verb and object pattern, and one term is used for one thing.
- Counts in the summary match the tabs.
- When an existing breakdown was reviewed, every original task appears once in the appendix of the change report, and no new task lacks a source or an added-task note.

Report the result in a few lines: the counts, the main flaws found, and any gap or open decision. Do not describe every task in the reply, since the sheet holds them.
