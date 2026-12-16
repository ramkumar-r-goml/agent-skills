# Spec format

One JSON file. `assets/example-spec.json` is a full example.

```json
{
  "title": "System name: Architecture Overview",
  "grid": {"dx": 280, "dy": 230, "x0": 0, "y0": 0},
  "attribution": true,
  "nodes": [ ... ],
  "zones": [ ... ],
  "edges": [ ... ]
}
```

`grid` is optional. A node at `[col, row]` is drawn at `x0 + col * dx`, `y0 + row * dy` pixels. Columns and rows may be fractions. Keep neighbors at least one full step apart so labels fit.

## Nodes

| Field | Meaning |
|---|---|
| `id` | Unique name used by zones and edges |
| `label` | 1 to 4 words. `\n` breaks a line. Lines over 18 characters raise a warning. Shown under an icon, or inside a module box |
| `icon` | `aws:ec2` (service tile), `aws:users` (General icon), or `file:/path/icon.svg`. Leave it out for a module box. `lucide:` still works but warns |
| `kind` | `"module"` draws a plain white rounded box with the label inside, for a custom component that is not an AWS service. Set when `icon` is missing or `"none"` |
| `tbd` | `true` on a module draws a dashed grey box, for a part the source has not decided |
| `width`, `height` | Module box size in pixels. All modules share one size by default, set by the longest label |
| `at` | `[col, row]` |
| `label_side` | `"top"` puts the label above the icon. Default is below |
| `size` | Icon size in pixels. Default 96 for every AWS icon, so all icons match |

Look up icon names with `python3 scripts/fetch_icons.py search NAME`. A short name such as `aws:s3` or `aws:iam` is built in; other names match the product name without "Amazon" or "AWS". A full path such as `aws:service/AWSLambda` or `aws:resource/Users` is exact. How to choose is in `references/icon-selection.md`.

## Zones

A zone draws a box around the nodes and zones it contains. The size is computed, so do not give coordinates.

| Field | Meaning |
|---|---|
| `id`, `label` | Name and title |
| `contains` | List of node ids and zone ids |
| `style` | `aws`, `region`, `vpc`, `account`, `env`, `compute`, `api`, `pipeline`, `external`, `data`, `neutral` |
| `color`, `bg` | Override the style colors with hex values |
| `title_side` | `"bottom"` moves the title to the bottom edge, useful when lines leave the top of the zone |
| `icon` | A group icon shown in the top-left corner, level with the title, such as `aws:lambda`. Styles `aws`, `region`, `vpc` and `account` get the official group icon by default. `"icon": "none"` hides it |
| `pad`, `extra` | Extra space in pixels: `pad` on every side, `extra` as `[left, top, right, bottom]` |

Nest zones by listing one zone in another's `contains`. A loop is an error.

## Edges

| Field | Meaning |
|---|---|
| `from`, `to` | A node id, or a zone id to attach to the zone border |
| `step` | Number or sub-step shown as a dark numbered badge on the arrow, such as `3` or `"4a"`. Each value is used once. Do not put the number in `label` |
| `label` | 2 to 5 words. `\n` breaks a line |
| `style` | `solid`, `dashed`, `alert` (dashed red) |
| `both` | Arrowheads at both ends |
| `out_side`, `in_side` | `left`, `right`, `top`, `bottom`. Default: facing each other |
| `out_off`, `in_off` | Pixels to slide the attach point along the side. Use it to separate two arrows on one side |
| `via` | Waypoints, see below |
| `bend` | For an arrow with a single elbow pair, where the middle segment sits, 0 to 1. Default 0.5 |
| `label_at` | `[col, row]` to place the label by hand |

### Routing

With no `via`, the arrow leaves one side and enters the other with right-angle bends. Two nodes on one row or one column give a straight arrow. Give both ends the same offset to keep it straight when the offset is not zero.

The arrow ends sit 10 px outside the padded outline of the icon and its label. Labels are placed by the renderer, away from nodes, other lines and container borders. Where a horizontal run crosses a vertical run of another arrow, it draws a small jump. `via` is a list of `[col, row]` waypoints in grid units, used to run an arrow along an empty lane. A waypoint value may also be:

- `null`: keep the value of the previous point on that axis.
- `"in"`: use the value of the arrival point on that axis.
- `"out"`: use the value of the departure point on that axis.

Examples:

- Up, then across to a store at the right: `"out_side": "top", "in_side": "left", "via": [[null, "in"]]`. The arrow goes straight up from the top of the source until it is level with the store, then across.
- A lane under a row of nodes: `"via": [[null, 1.78], [8.75, null], [null, "in"]]`. Down to row 1.78, across to column 8.75, then to the arrival level.

Pick lane rows between node rows. Give each lane its own row or column so lanes do not run on top of each other.

## Output

Module boxes are wider than icons, so give a diagram with many modules a wider `grid.dx` (about 300 to 350) to keep arrow labels clear. `render_diagram.py SPEC OUT_PREFIX` writes `OUT_PREFIX.svg` and `.png`. `--drawio` adds `.drawio`, which has editable boxes, icons, and arrows with their routes. The draw.io file is meant for hand edits and may route a few arrows slightly differently than the PNG. `--scale 2` doubles the PNG size.

## Warnings from `--check`

`--check` also lays the diagram out, so it reports visual problems as well as spec problems.

Spec: a `lucide:` icon on a node; a service icon on a node labelled TBD; more than about 26 nodes; a label line over 18 characters; an arrow label over 28 characters; a step number used by two arrows; an arrow that joins two numbered steps and has no number; a two-way arrow with no step; more than 40% of arrows without a label; an orphan node.

Layout: an arrow that runs through the icon or label of a node; an arrow with more than three bends; an arrow that turns on empty canvas outside every container; an edge label that crowds a node, a line or a border.
