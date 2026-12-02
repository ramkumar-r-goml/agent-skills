---
name: developer-handover-from-proposal
description: 'Turns a client proposal or SOW into a developer handover Word document of about 3 pages, built with pandoc: what to build and expect, scope boundaries, ownership, architecture, tests and handover package, plan, and client prerequisites. Use when the user explicitly asks for a developer handover document from a proposal, SOW, or scope document, or invokes this skill by name. Not for general chats.'
---

# Developer handover from a proposal

The proposal is written for leadership. The handover is written for the developers who will build the project. A developer who never read the proposal must be able to start on day 1 and know what to build, why, with what, in what order, who owns what, and how done is checked.

Never name the delivery team inside the document. Write it as a plain internal implementation guide.

## Inputs

- Required: the proposal (docx or pdf). Read all of it, including diagrams. Open the images and read them.
- Optional: prerequisite tracker, kickoff notes, API docs, earlier handovers. Anything agreed after the proposal is a post-proposal decision.
- If the proposal is missing, ask for it. Never write from memory or from a similar project.

## Step 1. Extract

Build a private fact sheet. Pull each item and note where it lands.

| Extract | Lands in |
|---|---|
| Client, problem, who consumes the output | 1 Context and goal |
| What we build, deliverables, what the client expects, demo success criteria | 1 Context and goal |
| Scope, tenants, data access, delivery channel, platform limits, non-goals, change control | 1 Boundaries table |
| Teams, roles, owners on both sides | 2 Ownership table |
| Links, docs, samples, templates, repos, access | 2 or the prerequisites table |
| Components, pipeline, diagram flow, actors, approval gates, UI screens, states | 3 Architecture and workflow |
| Stack, fixed or recommended, integration rules, accelerators and who decides | 3 Stack table |
| Sources, fields, time window, metrics and formulas, limits, output outline | 4 Data and logic |
| Safety, privacy, consent, isolation, approval rules | 5 Guardrails table |
| Success criteria, test cases, evidence, handover package, findings document | 5 Tests and handover |
| Milestones, weeks, tasks, exit criteria | 6 Plan |
| Client prerequisites, dependencies, assumptions, open decisions | 6 Prerequisites table |

Compare the text with the diagrams. Note mismatches and components that appear only in a diagram: tag them RECOMMENDED and confirm in Week 1. Ignore commercials, terms, IP clauses, and signature blocks.

## Step 2. Classify and close gaps

Tag every item FIXED (proposal or client confirmed), RECOMMENDED (developer-level choice), OPEN (undecided), or POST-PROPOSAL (agreed later, needs source and date). List what a developer would hit in week 1: undefined metrics, missing values (timezone, schedule, recipients, IDs), unclear roles or approval flow, unnamed owners. If the user is present, ask only the blocking ones, in one batch. Otherwise write each as OPEN with a default, an owner, and a date. Where text, diagram, and call notes disagree (for example two database engines), write it as OPEN with a default.

## Step 3. Write handover.md

Start from `references/skeleton.md`. Keep its tables and the seven section numbers. If the proposal names roles or client owners in its dependency table, use those exact roles and map each to components and test IDs. If it names no teams, propose work streams from the components and label them "proposed split, confirm with delivery lead". Names stay TBD.

## Content rules

- Derive everything from the proposal and supplied sources. Never invent requirements, values, names, or links. Missing value: write TBD with an owner. Use placeholders for unknown links. Never include secrets.
- Tag post-proposal decisions with source and date, for example "SES confirmed (tracker, 20 Nov)".
- Replace "consider", "if possible", "as applicable" with a decision or an OPEN item. Never write "use if applicable" without naming who decides.
- Make every test checkable by method. Not "grounded" or "valid", but "every number matches a computed metric" or "HTML passes a named validator".
- Give the reason behind each important constraint, not only the constraint.
- Reuse the proposal's IDs for gates, scenarios, and milestones. Number guardrails R1, R2 and so on, so they never clash, and map each to a proposal test.
- If the proposal promises a findings or later-phase document, add an instruction to keep a running findings log from Week 1.
- Keep the proposal's dates even when they are past. Do not restate them as status. Tell the author to confirm which dates and gates are already closed.
- State each rule once. No project status items such as invites or scheduling.
- Style: plain professional English, short sentences, tables for lookups, bullets for lists, no filler, no em-dashes or en-dashes.

## Step 4. Build the Word file

```bash
python3 scripts/build_handover.py handover.md <Client>_Developer_Handover_Document.docx
```

`scripts/build_handover.py` needs pandoc and Python 3.11 or later, nothing else. It builds a styled reference document (heading, table, callout, header, and footer styles), runs pandoc, and prints the page count when `soffice` and `pdfinfo` are installed. Never put "proposal" or "SOW" in the file name or the title.

The target is 3 pages. Over that, cut in this order: repeated rows in resource tables, background bullets, risk prose that the prerequisites table already covers, long cell text. Do not shrink fonts. Then render the PDF to images and check every page: no one-word table columns, the callout box is present, table headers repeat, and the header and footer show.

## Final check

- A developer who never saw the proposal can start building.
- Every FIXED item traces to the proposal or a named source.
- Every OPEN item has a default, owner, and date.
- Every diagram component appears in section 3.
- Ownership, tests with IDs, handover package, prerequisites with dates, and non-goals are present.
- Metrics or limits, window, roles, and approval states are defined.
- No team name in the document, no dashes, within the page target.

After delivering, list the OPEN items, anything not sourced, and past dates to confirm, so the author can resolve them.
