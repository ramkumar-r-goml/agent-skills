---
name: aws-architecture-diagram
description: 'Turns a proposal, design doc, notes, or a plain prompt into a clean top-level AWS architecture diagram (PNG, SVG, and an editable draw.io file) that uses the standard AWS service icons, with every detail either on the diagram or in a notes table beneath it. Use when the user asks for an AWS architecture diagram, a redraw or review of one, or a check of a diagram against a source document, or invokes this skill by name. Not for general chats.'
---

# AWS architecture diagram

Input is any source: a proposal or SOW, a design doc, meeting notes, a repo, an existing diagram, or a prompt. Output is a high-level diagram that a reader understands in one look, plus a short notes table that holds the detail. Nothing from the source is lost: each fact goes on the diagram or into the notes.

## Inputs

- Required: a source. Read all of it, and open any diagrams or images in it.
- Optional: an existing diagram to correct, a required look, an output folder.
- If there is no source and the prompt names no components, ask for one. Never invent services.

## Steps

1. **Read and extract.** Build a private fact sheet with these rows, each item tagged with where it was found: actors and outside systems; AWS services and other components; data stores; the main flow in order; side flows (feedback, errors, fallback, deploy, monitoring); trust and ownership boundaries; environments and region; security rules; numbers and limits; what is out of scope.
2. **Choose the layer for each fact.** Use `references/design-rules.md`. Short version: structure and flow go on the diagram, numbers and rules go in the notes, out-of-scope items are left out and listed in the notes.
3. **Choose the icons.** Run `python3 scripts/fetch_icons.py setup` once. Find names with `python3 scripts/fetch_icons.py search ec2`. Pick each node's look with `references/icon-selection.md`, which follows how AWS draws its own diagrams: an official service tile for an AWS service, an official General icon for a person or an outside system, and a plain labelled module box (`"kind": "module"`) for a component of the system that is not an AWS service. A service icon goes only on a service the source names. Do not use `lucide:` icons for system components, and do not draw or edit icons by hand.
4. **Write the spec.** A JSON file in the format of `references/spec-format.md`. Start from `assets/example-spec.json`. Place nodes on a grid, flow left to right, group with zones.
5. **Render.** `python3 scripts/render_diagram.py SPEC.json OUT_PREFIX --drawio`. Run it with `--check` first. It writes OUT_PREFIX.svg, .png, and .drawio.
6. **Look at the PNG.** Open the image and fix what you see: crossing lines, a label on top of a line or a node, an arrow touching a label, a box title cut off, an arrow that points at the wrong thing. Fix every warning from `--check`. Re-render. Plan on two or three passes.
7. **Check against the source.** Run the checklist below. A wrong diagram that looks good is worse than a plain one.
8. **Deliver.** The PNG, the SVG, the draw.io file, and the notes table. Say in two lines what the diagram shows and which source facts are in the notes. List every gap or conflict in the source. Do not paste the spec.

## Checklist before delivery

- Every component, store, actor, and flow step in the source is on the diagram or in the notes.
- Nothing on the diagram is missing from the source. An orphan node with no arrow is a bug. A component that exists only in an old diagram is marked in the notes and confirmed with the user.
- Step numbers run 1, 2, 3 in the order the source gives, with no repeats and no gaps. Parallel arrows use sub-steps (2a, 2b). Every main-path arrow has a number. The first arrow leaves the actor and the last arrow reaches the actor.
- One-way arrows for a request and a reply that are different steps. A two-way arrow only for one synchronous call with one step number.
- Every decision node (validator, schema check) has a pass path and a fail path.
- Authentication and scope checks sit in front of every entry point, not one of them.
- The failure path the source describes (no match, rejection, retry, fallback) is drawn, usually dashed red.
- Who owns what is visible: outside systems, the built system, managed AWS services, and any customer-run part are in separate zones.
- Environments, region, and encryption appear as zone titles, not as stray nodes.
- Each AWS service has one icon. A store used by five components is one icon with five labeled arrows.
- Replies return along the entry path or a lane inside the cloud boundary. No arrow wraps around the outside of the canvas, turns on empty canvas, or has more than three bends.
- No arrow touches or crosses a label. Every edge label is 16 px clear of other lines and container borders.
- Group icons are in the top-left corner of their container. The AWS Cloud container has its official icon. A VPC, region or account container appears only if the source names it.
- Per-environment services sit inside the environment container.
- Every box label is 1 to 4 words. Every arrow label is 2 to 5 words. No sentences, no bullets, no descriptions inside boxes.
- No icon was recolored, redrawn, or stretched. Every AWS service is an official tile, every person or outside system an official General icon, every custom component a plain module box, and no node carries a service icon the source did not choose.
- Step numbers are badges on the arrows, and all icons are one size.

## Rules that are easy to get wrong

- Overview first. If the diagram needs more than about 25 nodes, group or fold nodes until it does not. Detail moves to arrow labels or the notes, never off the page entirely.
- Roomy, not sparse. Keep a full grid step between nodes so labels fit, and keep zones tight around their content. Empty bands inside a zone mean the grid is too large.
- Draw what the source says, in the words it uses for services and components. Do not rename a service or add one for neatness.
- Out-of-scope items (a UI the customer builds, a later phase) stay off the diagram. Show only the boundary where they connect, as an outside system.
- If the source disagrees with itself (text says one thing, a diagram another), draw the text, list the conflict, and ask.

## Licensing of the icons

The official AWS service and General icons are free to use in architecture diagrams under AWS's icon terms, but they are not unrestricted. Use them unmodified, do not imply AWS endorses the work, and keep the credit line the renderer adds to the footer. The pack is downloaded when needed as SVG from the npm package `aws-icons` (an MIT wrapper around the AWS asset package, current release), which holds the service tiles, the General icons and the group icons (AWS Cloud, Region, VPC, account). The CC BY-ND 2.0 `awslabs/aws-icons-for-plantuml` repo is only a fallback for a missing group icon. Line icons from the ISC-licensed `lucide-static` package remain available but are not used for system components. Icons are never stored in this repo. Details are in `references/icons-and-licenses.md`.

## Files

- `references/design-rules.md`: what goes on the diagram and what goes beneath it, layout rules, label rules, and the notes table.
- `references/spec-format.md`: the JSON spec, ports, routing lanes, and styles.
- `references/icon-selection.md`: how AWS draws its own diagrams and the rule for choosing each node's icon or box.
- `references/icons-and-licenses.md`: icon sources, how to look up a name, and license terms.
- `scripts/fetch_icons.py`: downloads icon packs, searches them, resolves a reference to a file.
- `scripts/render_diagram.py`: spec to SVG, PNG, and draw.io. Standard library only. The PNG needs `rsvg-convert`, `cairosvg`, or `inkscape`; without one, deliver the SVG and say so.
- `assets/example-spec.json`: a complete example to copy from.
