# Design rules

How to decide what goes on the diagram, how to lay it out, and how to keep the rest of the detail.

## The three layers

Every fact from the source lands in exactly one layer.

| Layer | What goes here | Form |
|---|---|---|
| On the diagram | Actors and outside systems, services and components, data stores, the main flow, side flows, boundaries, environments, region, security boundary | Icon plus a 1 to 4 word name, arrows, zone titles |
| On an arrow or a zone title | The one fact that explains a link or a boundary: what data moves, which step it is, that a zone is encrypted or exists twice | 2 to 5 words, with a step number where the flow is ordered |
| In the notes table | Numbers and limits, scenarios, thresholds, schedules, gates, version names, schemas, retention, risks, assumptions, what is out of scope | A table under the diagram, one row per fact, with the source section |

If a fact fits two layers, use the lighter one. A latency target is a note. "Encrypted at rest and in transit" is a zone title because it applies to everything in the zone.

## What stays on the diagram

- Every actor and outside system that talks to the system, in its own zone.
- Every AWS service and every custom component in the main flow.
- Every data store, once, with arrows saying what is stored or read.
- The ordered flow, numbered from 1.
- Side flows that change behavior: feedback and review, retry, fallback, error, deploy, monitoring, content loading.
- The security boundary: authentication and scope checks in front of every entry point.
- Zones for ownership and environment: outside systems, the built service, managed AWS services, region, dev and test.
- The failure path the source describes, drawn dashed red.

## What goes beneath, not on the diagram

- Numbers: latency targets, volumes, quotas, costs, retention periods, counts of roles or agents beyond the zone title.
- Rules and logic: scoring, matching, mapping, thresholds, labels, schemas.
- Test scenarios and acceptance criteria, gates, milestones, owners, dependencies.
- Anything out of scope. List it under "Not in this diagram" so a reader does not look for it.
- Model names, versions, and file formats, unless the source makes them an architectural choice.

Under the diagram, deliver a notes table with the columns Detail, Where it applies, Source section. Add a short "Gaps and conflicts" list: items the source leaves open, items two parts of the source disagree on, and items that appear only in an old diagram.

## Boxes and labels

- Box: an icon and a name of 1 to 4 words, wrapped on two lines at most. Use the source's own name for the service or component.
- No bullet lists, descriptions, or sentences inside a box or a zone.
- Arrow: 2 to 5 words naming the data or the action. Put the step number first. Skip the label only for a plain fan-out arrow whose meaning is obvious from its two ends.
- Zone title: a name, plus at most one short fact in brackets, such as "(x2)" or "(encrypted at rest and in transit)".
- One icon per AWS service. Do not repeat an icon to avoid long arrows.
- Do not draw an icon for a thing that is only a property, such as encryption or a region. Put it in a zone title.
- Each box looks the way `icon-selection.md` says: an AWS service is its official tile, a person or outside system is an official General icon, and a custom component is a plain module box with no icon. Never draw an AWS icon for a component that is not that service, and never use a service icon for a part the source does not name as that service.

## Layout

- Flow runs left to right. Outside actors on the far left, the built service in the middle, managed stores and model services on the right, deploy and tooling along the bottom.
- Put the main flow on one straight row. Put side flows on a second row, and run the return path along the top.
- Put each store on the right edge, level with the component that uses it most, so its arrow is straight. Route the others along lanes through empty space.
- Group components that share a role in one zone: an API layer, a pipeline, an environment. A zone nests inside the larger one that owns it.
- Keep crossings to a minimum. Where two lines must cross, let the renderer draw the gap. Never route a line through a node or its label.
- One authentication or gateway node should be in front of all entry points.
- Aim for one screen at 100%: about 3000 by 1600 pixels at most.

## Numbering and arrow direction

- Every arrow on the main path carries a step number, shown as a badge, in the order the source describes the flow. Failure arrows may go without one.
- Step numbers are unique. Arrows that run in parallel or branch from one step use sub-steps: 2a, 2b. Do not reuse a number.
- The journey starts and ends at the actor. If the source says the user sees the answer, the last arrow reaches the user, and the first arrow leaves the user.
- Use one-way arrows when the request and the reply are different steps (a request at step 1, a reply at step 8). Use a two-way arrow only for one synchronous call that has one step number, such as a lookup that returns at once.
- Every decision node (a validator, a schema check, a matcher) has an exit for each outcome. Draw the pass path and the fail or fallback path.

## Visual polish

These rules are about how the diagram looks and reads. The renderer applies the spacing rules itself and warns about the rest.

- An icon and its label are one object. Arrows start and end 10 px outside the padded outline of icon plus label, never on the label text and never touching the icon.
- Keep a no-fly zone over every node label and every edge label. A line that must pass between two nodes runs in the gutter between their columns, not down the centre axis of a node.
- Keep each edge label at least 16 px from any other line, any crossing, and any container border. Move a label with `label_at` when the renderer warns.
- Avoid crossings. Where two lines must cross, the horizontal line jumps the vertical one (the renderer draws the hop). If one line has more than three crossings, move a node.
- Keep every arrow inside the container that owns it. Replies return along the entry path (back through the gateway, for example) or along a lane inside the cloud boundary. Never route a line around the outside of the canvas, and never let one turn on empty canvas outside all containers.
- An arrow has at most three bends. If it needs more, move the target closer to its caller.
- Group icons sit in the top-left corner of the container, level with the title. The renderer adds the official AWS Cloud, Region, VPC and account icons for those container styles. Use `icon` for another group icon, or `"icon": "none"` for no icon.
- Use an official container style only when the source names it: `aws` for the AWS Cloud, `region`, `vpc`, `account`. Never add a VPC or an account to make the picture look more complete. Use `env` (grey, dashed) for an environment the source names without a network or account.
- A service the source creates once per environment goes inside the environment container. A store drawn outside an environment (x2) container reads as shared between environments.
- A CI/CD tool that is an AWS service uses its AWS icon inside the cloud boundary. A tool outside AWS keeps its own name (for example "GitHub Actions") as a module box, outside the boundary.
- Two arrows that carry the same words get different labels that say the direction (for example "API key" in and "Read API key" out).

## Checking against a diagram that already exists

When the user gives a diagram to review, compare it with the source by item:

1. List every component, arrow, and label in the diagram.
2. Match each to the source. Mark each match, mismatch, missing, or extra.
3. Report in this order: wrong, missing, extra, cosmetic. Cosmetic means numbering, wrapped words, stray or orphan nodes, crossing lines, and clutter.
4. Say plainly how close it is. Do not call a diagram aligned while a security boundary or a failure path is missing.

## Style

- Plain white background, dark ink for text and arrows, one muted color per zone kind.
- Dashed lines for deploy and optional paths. Dashed red for failure and fallback.
- Title at the top: the system name and "Architecture Overview", or the phase if the source has one.
- No logos, drop shadows, gradients, or decoration.
