# Writing and splitting stories

## Story template

"As a <actor>, I want <capability>, so that <outcome>."

- The actor comes from the document: a player, a reviewer, a calling system. A system actor is valid when a system consumes the behavior.
- One actor, one outcome, one vertical slice through the layers.
- Check INVEST. A story that is not independent needs its dependency stated. A story that is not valuable is probably an enabler or a task.

## Acceptance criteria

- Scenario format (Given, When, Then) suits behavior with a clear trigger: Given a condition, When an event occurs, Then an outcome follows. Write one rule per scenario and name the actor.
- Checklist format suits rules, constraints, and non-functional limits that do not map to a user action.
- Every criterion has a pass or fail answer, uses the document's own numbers, and includes the failure cases the document names.
- Acceptance criteria belong to one story. The definition of done (reviewed, tested, documented, deployed to the named environment) is shared by all stories, so state it once in the Summary.

## Splitting a story that is too large

Try the patterns in order and stop at the first that fits. Each split must stay a vertical slice.

1. Workflow steps: a simple end-to-end case first, then the other steps.
2. Operations: create, read, update, delete as separate stories.
3. Business rule variations: one rule or rule group per story.
4. Variations in data: one data type or source per story.
5. Interface variations: one platform or entry method per story.
6. Simple then complex: the simplest case first.
7. Defer performance: make it work, then make it fast.
8. Major effort: build the first case with the most effort, then add the rest.
9. Spike: a time-boxed investigation when the unknown dominates.

Then compare the splits and pick the one that exposes low-value work or gives parts of similar size. Never split into "front end" and "back end", or into "database", "API", and "UI".

## Story mapping (optional)

For documents with a clear user journey, order the epics left to right along the journey (the backbone) and place stories under each step. The thinnest path through every step is the walking skeleton. Use release slices only if the user asks for them, since timelines are excluded by default.

## Tasks under a story

A task is a step the team needs to finish the story: verb and object, finished by one person, with a clear result. A task has no acceptance criteria of its own. If it needs them, it is a story or an enabler.

## Sources

- Humanizing Work, "The Humanizing Work Guide to Splitting User Stories".
- Bill Wake, INVEST criteria.
- Jeff Patton, "User Story Mapping".
- Scaled Agile Framework, "Enablers" and "Story".
- Government Digital Service, "Creating better acceptance criteria for user stories".
