---
name: work-breakdown-structure
description: 'Turns a proposal, SOW, requirements, or any scope document into a standardized breakdown of epics, features, user stories, and tasks in a spreadsheet, anchored to the source requirements, with a coverage matrix and an out-of-scope register. First asks the user which structure and working mode they want (structured run or human-in-the-loop with approval gates). Can also review and rebuild an existing breakdown. Use when the user asks for epics, stories, tasks, a work breakdown, or a cleanup of an existing breakdown from a scope document, or invokes this skill by name.'
---

# Work breakdown structure

The scope document is the only source of truth. The output is a small breakdown that a delivery team can assign and verify. Every item traces to the document, and every requirement in the document lands in at least one item.

## Inputs

- Required: the scope document. Read all of it, including tables and diagrams. If it is missing, ask for it. Never write from memory or from a similar project.
- Optional: an existing breakdown (exported as a sheet). Keep its structure of levels and improve the content inside it.

## Step 0. Ask before building

Ask the user these questions first, in one message of at most four, with the recommended answer first. Use a question tool if one is available, otherwise plain text. Skip any question the user already answered. Details for each option are in `references/hierarchy-options.md`.

1. Structure: epics and tasks only (default for a scoped delivery document), epics with user stories and tasks, epics with features, stories and tasks (large programs), or the user's own levels.
2. Item style: technical work packages with a definition of done, or user stories ("As a ..., I want ..., so that ...") with acceptance criteria. Mixed is allowed: stories for user-visible behavior and enabler tasks for technical work.
3. Working mode: structured (run all steps, then present the result for review), human-in-the-loop (pause at approval gates), or hybrid (pause only at the epic list and coverage gaps). Gate contents are in `references/review-gates.md`.
4. Output: spreadsheet (default), document, or both. Also ask for an existing breakdown to improve, if one exists.

If the user cannot answer (unattended run), use these defaults and state them at the top of the output: epics and tasks, work packages, structured mode, spreadsheet.

## Ignore

Timelines, sprints, milestones, phases, and rollout schedules, unless the user asks for release slices. The breakdown describes what is built and verified, not when. Where the document names a phase, use it only as a label for the environment or release the work targets.

## Rules behind the method

- 100% rule: the children of any element add up to exactly that element, with no missing and no extra work.
- Mutual exclusivity: elements at one level do not overlap, so a deliverable appears once.
- Deliverables, not activities: each element names an outcome that can be verified.
- Work package: the lowest planned level, with a unique ID, one responsible owner, and a size that can be estimated. The 8 to 80 hour range is a guideline, not a standard.
- INVEST for stories and tasks: independent, negotiable, valuable, estimable, small, testable.
- Vertical slicing: split by deliverable and behavior, not by technical layer or lifecycle stage.
- Acceptance criteria belong to one item. The definition of done is shared by all items and is stated once in the summary.
- Enabler work (infrastructure, architecture, compliance) is a legitimate item type when no user-visible behavior exists. Label it as an enabler.

## Step 1. Build a fact sheet

Pull each item below from the document and note its section. Do this before naming any epic.

- Workstreams or deliverable domains, with their scope bullets.
- Deliverables, with names and owners if stated.
- Success criteria and acceptance scenarios, with their numbers.
- Non-functional requirements.
- Fixed technology decisions and integrations.
- Out-of-scope items, word for word.
- Client prerequisites and open decisions.
- Actors (users, systems, reviewers), for story roles.

## Step 2. Define epics

1. One epic per workstream or deliverable domain. Use numbered workstreams as they are.
2. Split by deliverable and domain, not by lifecycle stage or layer. A "testing" or "deployment" epic is valid only when the document lists it as a workstream.
3. Keep epics mutually exclusive and collectively exhaustive.
4. Aim for 4 to 8 epics. Name each with a noun phrase plus the source section.
5. A cross-cutting requirement (security, observability, privacy) is not an epic. It becomes an item in the epic that owns the component, and a line in the coverage matrix.

## Step 3. Define the lower levels

Apply the rules for each level the user chose. Templates and examples are in `references/story-writing.md`.

- Feature (only if chosen): a capability that groups stories and can be accepted as a whole.
- Story (only if chosen): one actor, one outcome, one vertical slice, with acceptance criteria. When a story is too large, split it with the patterns in `references/story-writing.md`, never by layer.
- Task or work package: verb and object, one deliverable or verifiable outcome, one responsible role, a definition of done in the document's own numbers and terms, a source anchor, and technical dependencies as IDs. Never dates.
- Size test: merge two items with no separate acceptance check. Split an item that carries two success criteria or two owners. An item that restates a step of another is a step, not an item.
- Plan 3 to 8 items per parent. More than 8 signals layer repetition or over-splitting.

## Step 4. Avoid these flaws

Check the draft against each flaw. `references/flaws-and-checks.md` holds the evidence pattern and the fix for each.

1. Layer repetition: the same pipeline restated inside several epics.
2. Misclassification: an item under an epic that does not own the work.
3. Out-of-scope drift: internal tooling, process logging, or production-grade work that no scope item requires.
4. Wording that implies out-of-scope work, such as "production go-live" where scope stops at a phase environment.
5. Compound items that bundle separate success criteria.
6. Missing core scope: a scope bullet, deliverable, or acceptance scenario with no item.
7. Vague or renamed requirements, such as "caching" for idempotent reuse keyed by named fields, or "documentation" with no named deliverable.
8. Duplicates created by splitting one requirement across epics.
9. Tooling installed in an environment epic instead of the epic that uses it.
10. An item that needs an environment built by another item, but is merged with it, creating a cycle.
11. Horizontal slices: "build the database", "build the API" as separate stories with no behavior of their own.
12. Stories with no acceptance criteria, or criteria that cannot be answered pass or fail.

## Step 5. Coverage check

Build the coverage matrix: one row per scope bullet, deliverable, success criterion, acceptance scenario, and non-functional requirement, with the covering item IDs. A row with no item is a gap: add an item or record why another item covers it. Then read the out-of-scope list and confirm that no item contradicts it.

## Step 6. Output

Deliver three documents when an existing breakdown was given, and the improved set alone when none was given.

1. Original set, unchanged.
2. Change report: purpose and baseline, result in numbers, review rules, each flaw with evidence (IDs and counts), epic-level and item-level changes with reasons anchored to source sections, open points, and an appendix listing every original item with its action (removed, merged, split, reclassified), new item, and reason.
3. Improved set: a spreadsheet in the structure the user chose. Column sets for each structure are in `references/hierarchy-options.md`.

When no existing breakdown was given, the improved set also carries a Coverage Matrix sheet and an Out-of-Scope Register sheet. Put the definition of done and the chosen mode and structure in the Summary sheet. Use IDs like E1, E1-S01, E1-T01. Keep one font and one header style. Counts and percentages are formulas.

## Step 7. Check before delivery

- Re-read every item against the sections it cites. Check each number, name, and criterion, and confirm that each success criterion has one owning item.
- Check the dependency graph for cycles and for dependencies on items that cannot start earlier.
- Every item has an anchor and a pass or fail definition of done or acceptance criteria.
- No item contradicts the out-of-scope list. No timeline, sprint, or milestone appears.
- Names follow one pattern, and one term is used for one thing.
- Counts in the summary match the sheets. With an existing breakdown, every original item appears once in the change report appendix.

Report the result in a few lines: counts, main flaws found, and any gap or open decision. The sheet holds the detail.
