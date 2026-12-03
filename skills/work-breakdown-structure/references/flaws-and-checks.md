# Flaws, evidence patterns, and fixes

Use this file when reviewing an existing breakdown or checking a new draft. Items means epics, stories, or tasks.

## Evidence patterns

| Flaw | How it shows in the breakdown | Fix |
|---|---|---|
| Layer repetition | The same task titles (set up the environment, build the API, ingest documents, write prompts, run the evaluation, deploy) appear in 3 or more epics. | Keep one task in the epic whose workstream owns it. Merge the copies and list them as source tasks. |
| Misclassification | An epic named for one domain holds tasks from other domains. Count the tasks whose proposal anchor falls in a different workstream. | Move each task to the epic of its anchor. Split a compound task across epics. |
| Out-of-scope drift | Tasks about internal tools, setup logging, feedback records, or tracker updates, with no proposal section behind them. | Remove them from the product breakdown. Keep one task only if the proposal names the installation or tool. |
| Implied out-of-scope work | Titles such as "Deploy to production" when the proposal limits scope to a phase environment. | Rename to the environment the proposal names, and add a note that go-live is excluded. |
| Compound tasks | A title joined by "and" that carries two success criteria, two owners, or two deliverables. | Split where acceptance differs. Merge steps that share one check. |
| Missing core scope | A scope bullet, deliverable, or acceptance scenario with no task. Typical misses: input validation rules, authentication, privacy handling, audit logging, test data creation, cost estimate, readiness note. | Add a task with the proposal's own wording. |
| Vague wording | "Caching", "documentation", "testing", "optimization" with no named outcome. | Rename after the requirement and state the check. |
| Duplicate evaluation or test tasks | One evaluation suite restated per epic. | One task per named test deliverable. Run-in-each-environment is one task when the proposal treats it as one criterion. |

## Industry practice behind the rules

- A work breakdown structure is deliverable-oriented and hierarchical. The 100% rule says the children of any element sum to exactly 100% of that element, with no missing work and no extra work (Project Management Institute, Practice Standard for Work Breakdown Structures).
- The lowest level is a work package with a unique identifier and a single point of responsibility that can be estimated, managed, and measured.
- A WBS holds scope, not dates or costs. Schedule and budget are derived from it.
- A WBS dictionary gives each element a description, so the definition of done in the sheet plays that role.
- Slicing by technical layer or by lifecycle stage produces tasks with no verifiable outcome of their own. Slice by deliverable so each task can be accepted on its own.
- Very small items add noise to the list of work, and very broad items hide several outcomes. Size a task by its acceptance check.
- An epic is a group of related work with one goal. It is not a phase and not a team.

## Naming conventions

- Epic: noun phrase, for example "Companion API and Contract".
- Task: verb and object, for example "Define v1 schemas and publish OpenAPI spec".
- Environment names follow the proposal exactly.
- One term per concept across all tasks.
