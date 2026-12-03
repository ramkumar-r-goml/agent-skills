# Structure options

Use this file for step 0 and for the output columns.

## Choosing a structure

| Structure | Use when | Item style |
|---|---|---|
| Epic and task | The document is a scoped delivery proposal with named workstreams, deliverables, and success criteria. | Work packages with a definition of done. |
| Epic, story, task | The document describes user-visible behavior and actors, and the team plans in stories. | Stories with acceptance criteria, tasks as the steps to build each story. |
| Epic, feature, story, task | A large program with several teams or release trains. Features group stories that ship as one capability. | Features with benefit statements, stories with acceptance criteria. |
| User's own | The team already has a hierarchy. | Keep its level names and rules. |

Tasks are optional in many frameworks. They are the steps a team uses to finish a story, not separate items of their own. In an epic and task structure, the task takes the role of a work package.

## Mixed item style

Use user stories for behavior a person or calling system can observe. Use enabler items (infrastructure, architecture, compliance, exploration) when no behavior exists. Label them as enablers, and give them acceptance criteria. Do not force the "As a user" format onto enablers.

## Output columns

Epics sheet: Epic ID, Epic Name, Source Anchor, item count (formula).

Epic and task, Tasks sheet: ID, Title, Epic, Definition of Done, Source Anchor, Depends On.

Epic, story, task, Stories sheet: ID, Story, Epic, Type (Story or Enabler), Acceptance Criteria, Source Anchor, Depends On. Tasks sheet: ID, Task, Story ID, Definition of Done.

Epic, feature, story, task: add a Features sheet (ID, Feature, Epic, Benefit, Source Anchor) and a Feature ID column on the Stories sheet.

Summary sheet: counts, reduction (formula), chosen structure and mode, shared definition of done, and defaults used.
