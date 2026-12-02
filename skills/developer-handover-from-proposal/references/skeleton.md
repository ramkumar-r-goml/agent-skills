# Handover skeleton

Copy this into `handover.md` and replace every `<...>` and `...`. Keep the tables and section numbers. The front matter feeds the title block, header, and footer. Column widths follow the dash ratio in each separator row: about 6 to 10 dashes for step or ID columns, 14 to 20 for actor, owner, and layer columns, the rest for text.

```markdown
---
client: <Client>
phase: "<Phase 1>"
project: "<Project name>"
month: "<Month Year>"
---

::: {custom-style="Callout"}
**PURPOSE.** <What the system does by the final demo, in 2 to 3 sentences. State the proposal is the source of truth and whether this is a POC or production.>
:::

# 1. Context and goal
<4 to 6 lines: client, problem, who consumes the output, why key constraints exist.> Build <what> that does the following:

- <deliverable 1, with what the client expects>
- <deliverable 2>

## Boundaries and non-goals

| Item | Decision |
|---------------|--------------------------------------------------|
| Scope | ... |
| Data access | ... |
| Delivery | ... |
| Platform | ... |
| Non-goals | Only items a developer might plausibly build. |
| Changes | Material changes go through change control. |

# 2. Ownership, resources and contacts

| Owner | Owns and hands over |
|---------------|--------------------------------------------------|
| <Team or work stream> | <components, tests by ID> |
| <Client> | <access, data, approvals> |

| Resource | What you get and when you need it | From |
|---------------|-----------------------------------------|----------|
| ... | ... Needed in Week N. | ... |

# 3. Architecture and workflow
<Pipeline in one paragraph, mapped to the proposal diagram. Every diagram component appears here.>

| Step | Actor | What to build |
|---------|-----------|---------------------------------------------|
| 1. ... | System, user, or reviewer | ... |

<Roles, UI screens, states as one short paragraph or list. Triggers, duplicate and failure handling, automatic versus gated.>

| Layer | Choice | Rule |
|--------------|-----------------|-------------------------------------------|
| ... | ... FIXED or RECOMMENDED | Integration rule and reason. |

# 4. Data and logic
- Sources, fields, window, timezone.
- Metrics: draft formulas, marked pending client approval.
- Output outline, plus a short sample of expected output.
- Missing data: show as unavailable, never estimate.

# 5. Guardrails, tests and handover

| ID | Rule and reason | Enforced at | Test |
|-----|----------------------------|------------|----------------------------|
| G1 | ... | ... | T1: checkable method. |

Also test: <extra tests>. **Handover package:** source code, setup and run notes, test evidence, known data limits, findings log or Phase 2 document if promised.

# 6. Implementation plan and prerequisites

| Week | Build tasks, in order | Exit check |
|--------|------------------------------------------|-------------------|
| W1 | ... | Checkable result. |

| Client prerequisite | Needed by | Owner |
|-------------------------|-----------|----------------|
| ... | W1 | ... |

# 7. Final rule
<Build exactly what the proposal describes. Anything beyond needs scope confirmation.>
```
