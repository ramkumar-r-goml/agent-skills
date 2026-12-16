#!/usr/bin/env python3
"""Render an architecture diagram from a JSON spec. Standard library only.

Usage:
  render_diagram.py SPEC.json OUT_PREFIX [--drawio] [--no-png] [--scale N]
  render_diagram.py SPEC.json --check            validate the spec and print warnings, write nothing

Writes OUT_PREFIX.svg and OUT_PREFIX.png, and OUT_PREFIX.drawio with --drawio. The PNG needs one of
rsvg-convert, cairosvg (Python), or inkscape on the machine. The format of the spec is in
references/spec-format.md.
"""
import argparse
import base64
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_icons  # noqa: E402

INK = "#232F3E"
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"
ICON = 96           # AWS icons (service tiles and General icons), px
ICON_GENERIC = 80   # line icons, px. Last resort only
MODULE_H = 56       # height of a module box with one line of text, px
BADGE_R = 15        # radius of a numbered step badge, px
BADGE_AT = 36       # distance of a step badge from the start of its arrow, px
CHAR_W = 8.6        # estimated width of one label character at 16 px
LABEL_LINE = 24
PAD = 10            # clear space kept around an icon and around its label
GAP = 10            # distance between an arrow end and the padded icon or label
HOP = 9             # radius of the jump where one line crosses another
CLEAR = 16          # minimum distance from an edge label to any line or container border
BADGE = 40          # size of the group icon in a container corner
ZONE_STYLES = {
    "aws": ("#232F3E", "#FFFFFF", ""),
    "region": ("#00A4A6", "#FFFFFF", "10 7"),
    "vpc": ("#8C4FFF", "#FFFFFF", ""),
    "account": ("#E7157B", "#FFFFFF", ""),
    "env": ("#7D8998", "#F7F8F9", "10 7"),
    "compute": ("#ED7100", "#FFF8F0", ""),
    "api": ("#1D8102", "#F2FAF0", ""),
    "pipeline": ("#B7950B", "#FFFDF0", ""),
    "external": ("#3B48CC", "#F3F5FF", ""),
    "data": ("#8C4FFF", "#F8F5FF", ""),
    "neutral": ("#7D8998", "#FFFFFF", ""),
}
# Official group icons, drawn in the top-left corner of the container. A container can set "icon"
# itself, or "icon": "none" to hide the default.
GROUP_ICONS = {
    "aws": ("aws:group/AWSCloudlogo", "plantuml:Groups/AWSCloud"),
    "region": ("aws:group/Region", "plantuml:Groups/Region"),
    "vpc": ("aws:group/VirtualprivatecloudVPC", "plantuml:Groups/VPC"),
    "account": ("aws:group/AWSAccount", "plantuml:Groups/AWSAccount"),
}
EDGE_STYLES = {"solid": (INK, ""), "dashed": (INK, "10 7"), "alert": ("#C7131F", "10 7")}
SIDES = ("left", "right", "top", "bottom")
MAX_NODES = 26
MAX_LABEL = 28


class SpecError(Exception):
    pass


def zone_icon_file(z):
    """File of the group icon for a container, or None. Official group icons are the default."""
    if "icon" in z:
        refs = (z["icon"],)
    else:
        refs = GROUP_ICONS.get(z.get("style", "neutral"), ())
    if not refs or refs[0] == "none":
        return None
    for ref in refs:
        try:
            return fetch_icons.resolve(ref)
        except ValueError:
            continue
    return None


def is_module(n):
    """A module is a custom component drawn as a plain labelled box, the way AWS draws its own custom logic."""
    return n.get("kind") == "module" or not n.get("icon") or n.get("icon") == "none"


def overlap(a, b, grow=0.0):
    """True when rectangles (x0, y0, x1, y1) a and b, with b grown by grow, overlap."""
    return a[2] > b[0] - grow and a[0] < b[2] + grow and a[3] > b[1] - grow and a[1] < b[3] + grow


def seg_hits(a, b, r, grow=0.0):
    """True when the horizontal or vertical segment a-b touches rectangle r grown by grow."""
    return overlap((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), r, grow)


def box_sides(b):
    x0, y0, x1, y1 = b
    return [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]


# ---------------------------------------------------------------- spec

def load_spec(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def validate(spec):
    """Return (errors, warnings). Errors stop the render."""
    errs, warns = [], []
    ids = {}
    for kind in ("nodes", "zones"):
        for item in spec.get(kind, []):
            i = item.get("id")
            if not i:
                errs.append("a %s entry has no id" % kind[:-1])
            elif i in ids:
                errs.append("duplicate id %r" % i)
            else:
                ids[i] = kind
    nodes = spec.get("nodes", [])
    if not nodes:
        errs.append("spec has no nodes")
    for n in nodes:
        if "at" not in n or len(n["at"]) != 2:
            errs.append("node %r needs at: [col, row]" % n.get("id"))
        if not is_module(n) and not n.get("icon"):
            errs.append("node %r needs an icon reference, or \"kind\": \"module\" for a plain box" % n.get("id"))
        if is_module(n) and not n.get("label"):
            errs.append("module node %r needs a label" % n.get("id"))
        icon = n.get("icon") or ""
        if icon.startswith("lucide:"):
            warns.append("node %r uses a line icon. AWS draws custom components as plain boxes: use \"kind\": \"module\", or an official icon such as aws:users for a person" % n["id"])
        if icon.startswith(("aws:", "plantuml:")) and re.search(r"\btbd\b|\bto be decided\b", n.get("label", ""), re.I):
            warns.append("node %r is marked TBD but carries a service icon. Do not pick a service the source has not chosen: use a module box with \"tbd\": true" % n["id"])
        if len(n.get("label", "")) > 0 and max(len(x) for x in n["label"].split("\n")) > 18:
            warns.append("node %r label has a line over 18 characters; add a \\n" % n["id"])
    if len(nodes) > MAX_NODES:
        warns.append("%d nodes; an overview should stay near %d or fewer. Fold detail into arrow labels or the notes" % (len(nodes), MAX_NODES))
    for z in spec.get("zones", []):
        for m in z.get("contains", []):
            if m not in ids:
                errs.append("zone %r contains unknown id %r" % (z["id"], m))
            if m == z["id"]:
                errs.append("zone %r contains itself" % m)
        if z.get("style", "neutral") not in ZONE_STYLES and not z.get("color"):
            errs.append("zone %r has unknown style %r" % (z["id"], z.get("style")))
    seen_step = {}
    numbered = set()
    for e in spec.get("edges", []):
        if e.get("step"):
            numbered.update([e.get("from"), e.get("to")])
    for e in spec.get("edges", []):
        for end in ("from", "to"):
            if e.get(end) not in ids:
                errs.append("edge has unknown %s %r" % (end, e.get(end)))
        for key in ("out_side", "in_side"):
            if key in e and e[key] not in SIDES:
                errs.append("edge %s->%s: %s must be one of %s" % (e.get("from"), e.get("to"), key, "/".join(SIDES)))
        if e.get("style", "solid") not in EDGE_STYLES:
            errs.append("edge %s->%s: unknown style %r" % (e.get("from"), e.get("to"), e.get("style")))
        label = e.get("label", "")
        if max([len(x) for x in label.split("\n")] or [0]) > MAX_LABEL:
            warns.append("edge %s->%s label is long; keep arrow labels to 2 to 5 words" % (e["from"], e["to"]))
        step = str(e.get("step", ""))
        name = "%s->%s" % (e.get("from"), e.get("to"))
        if step:
            if step in seen_step:
                warns.append("step %s is used on %s and %s; give parallel arrows sub-steps such as 2a and 2b" % (step, seen_step[step], name))
            seen_step.setdefault(step, name)
            if e.get("same_step"):
                warns.append("edge %s: same_step is no longer needed; use sub-steps such as 2a and 2b" % name)
        elif e.get("both"):
            warns.append("edge %s: a two-way arrow with no step hides separate request and reply steps; use two one-way arrows, or give the call one step number" % name)
        elif (e.get("style", "solid") != "alert" and e.get("from") in numbered and e.get("to") in numbered):
            warns.append("edge %s has no step number but joins two numbered steps; number it (for example 5a, 5b)" % name)
    edges = spec.get("edges", [])
    if edges and sum(1 for e in edges if not e.get("label")) > 0.4 * len(edges):
        warns.append("more than 40% of arrows have no label; label each arrow with the data or action it carries")
    linked = set()
    for e in spec.get("edges", []):
        linked.update([e.get("from"), e.get("to")])
    for z in spec.get("zones", []):
        linked.update(z.get("contains", []))
    for n in nodes:
        if n["id"] not in linked:
            warns.append("node %r has no edge and no zone: an orphan node" % n["id"])
    return errs, warns


# ---------------------------------------------------------------- layout

class Layout:
    def __init__(self, spec):
        g = spec.get("grid", {})
        self.dx = g.get("dx", 280)
        self.dy = g.get("dy", 230)
        self.x0 = g.get("x0", 0)
        self.y0 = g.get("y0", 0)
        self.nodes = {n["id"]: n for n in spec["nodes"]}
        self.zones = {z["id"]: z for z in spec.get("zones", [])}
        self.icons = {}
        self.pos = {}
        mods = [n for n in spec["nodes"] if is_module(n)]
        mod_lines = max([len([l for l in n.get("label", "").split("\n") if l]) for n in mods] or [1])
        mod_w = max([150] + [max(len(l) for l in n["label"].split("\n")) * CHAR_W + 36 for n in mods])
        for n in spec["nodes"]:
            if is_module(n):
                n["_file"], n["_aws"], n["_module"], n["_recolor"] = None, False, True, False
                n["_w"] = n.get("width") or mod_w
                n["_h"] = n.get("height") or MODULE_H + (mod_lines - 1) * LABEL_LINE
            else:
                ref = n["icon"]
                n["_file"] = fetch_icons.resolve(ref)
                n["_aws"] = ref.startswith(("aws:", "plantuml:"))
                n["_module"] = False
                n["_recolor"] = ref.startswith("lucide:")      # only line icons are recolored; AWS icons stay as AWS draws them
                n["_w"] = n["_h"] = n.get("size") or (ICON if n["_aws"] else ICON_GENERIC)
            self.pos[n["id"]] = (self.x0 + n["at"][0] * self.dx, self.y0 + n["at"][1] * self.dy)
        self.boxes = {}
        for zid in self.zones:
            self.zone_box(zid, [])
        for i in self.nodes:
            self.boxes[i] = self.node_box(i)

    def label_lines(self, n):
        return [l for l in n.get("label", "").split("\n") if l]

    def node_box(self, i):
        n = self.nodes[i]
        x, y = self.pos[i]
        if n["_module"]:
            return (x - n["_w"] / 2, y - n["_h"] / 2, x + n["_w"] / 2, y + n["_h"] / 2)
        s = n["_w"]
        lines = self.label_lines(n)
        w = max([s] + [len(l) * CHAR_W for l in lines])
        if n.get("label_side") == "top":
            return (x - w / 2, y - s / 2 - len(lines) * LABEL_LINE - 8, x + w / 2, y + s / 2)
        return (x - w / 2, y - s / 2, x + w / 2, y + s / 2 + 8 + len(lines) * LABEL_LINE)

    def keepouts(self, i, grow=PAD):
        """The icon and its label as two rectangles, each grown by grow. No line may enter them."""
        n = self.nodes[i]
        x, y = self.pos[i]
        if n["_module"]:
            return [(x - n["_w"] / 2 - grow, y - n["_h"] / 2 - grow, x + n["_w"] / 2 + grow, y + n["_h"] / 2 + grow)]
        s = n["_w"]
        lines = self.label_lines(n)
        out = [(x - s / 2 - grow, y - s / 2 - grow, x + s / 2 + grow, y + s / 2 + grow)]
        if lines:
            w = max(len(l) for l in lines) * CHAR_W
            hh = len(lines) * LABEL_LINE
            top = y - s / 2 - 8 - hh if n.get("label_side") == "top" else y + s / 2 + 8
            out.append((x - w / 2 - grow, top - grow, x + w / 2 + grow, top + hh + grow))
        return out

    def inside(self, zid):
        """Ids of every node and container held by a container, at any depth."""
        found = set()
        for m in self.zones[zid].get("contains", []):
            found.add(m)
            if m in self.zones:
                found |= self.inside(m)
        return found

    def zone_box(self, zid, stack):
        if zid in self.boxes:
            return self.boxes[zid]
        if zid in stack:
            raise SpecError("zones contain each other in a loop: %s" % " > ".join(stack + [zid]))
        z = self.zones[zid]
        parts = []
        for m in z.get("contains", []):
            parts.append(self.zone_box(m, stack + [zid]) if m in self.zones else self.node_box(m))
        if not parts:
            raise SpecError("zone %r is empty" % zid)
        pad = z.get("pad", 36)
        extra = z.get("extra", [0, 0, 0, 0])
        title = 50 if z.get("title_side", "top") == "top" else 12
        bottom_title = 40 if z.get("title_side") == "bottom" else 0
        box = (min(p[0] for p in parts) - pad - extra[0], min(p[1] for p in parts) - pad - title - extra[1],
               max(p[2] for p in parts) + pad + extra[2], max(p[3] for p in parts) + pad + bottom_title + extra[3])
        need = len(z.get("label", "")) * 11.5 + (BADGE + 60 if zone_icon_file(z) else 50)
        if box[2] - box[0] < need:
            grow = need - (box[2] - box[0])
            box = (box[0] - grow / 2, box[1], box[2] + grow / 2, box[3])
        self.boxes[zid] = box
        return box

    def depth(self, zid):
        parent = [z for z in self.zones.values() if zid in z.get("contains", [])]
        return 0 if not parent else 1 + self.depth(parent[0]["id"])

    # ---- edges
    def port(self, i, side, off):
        if i in self.zones:
            x0, y0, x1, y1 = self.boxes[i]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            half = {"left": (x0, cy), "right": (x1, cy), "top": (cx, y0), "bottom": (cx, y1)}
            x, y = half[side]
        else:
            # Ports sit on the padded outline of icon plus label, so an arrow never touches a label.
            cx, cy = self.pos[i]
            n = self.nodes[i]
            hw, hh = n["_w"] / 2, n["_h"] / 2
            lab = 8 + len(self.label_lines(n)) * LABEL_LINE if (self.label_lines(n) and not n["_module"]) else 0
            on_top = n.get("label_side") == "top"
            x, y = {"left": (cx - hw - GAP, cy), "right": (cx + hw + GAP, cy),
                    "top": (cx, cy - hh - GAP - (lab if on_top else 0)),
                    "bottom": (cx, cy + hh + GAP + (0 if on_top else lab))}[side]
        return (x + off, y) if side in ("top", "bottom") else (x, y + off)

    def centre(self, i):
        if i in self.zones:
            x0, y0, x1, y1 = self.boxes[i]
            return ((x0 + x1) / 2, (y0 + y1) / 2)
        return self.pos[i]

    def route(self, e):
        a, b = self.centre(e["from"]), self.centre(e["to"])
        dx, dy = b[0] - a[0], b[1] - a[1]
        if "out_side" in e:
            so = e["out_side"]
        else:
            so = ("right" if dx > 0 else "left") if abs(dx) >= abs(dy) else ("bottom" if dy > 0 else "top")
        if "in_side" in e:
            si = e["in_side"]
        else:
            si = {"right": "left", "left": "right", "top": "bottom", "bottom": "top"}[so]
        p0 = self.port(e["from"], so, e.get("out_off", 0))
        pn = self.port(e["to"], si, e.get("in_off", 0))
        pts = [p0]
        for v in e.get("via", []):
            prev = pts[-1]
            pts.append(tuple(self.coord(v[k], prev[k], p0[k], pn[k], k) for k in (0, 1)))
        pts.append(pn)
        return self.orthogonalise(pts, so in ("left", "right"), si in ("left", "right"), e.get("bend", 0.5)), so, si

    def coord(self, v, prev, out, inn, axis):
        if v is None:
            return prev
        if v == "in":
            return inn
        if v == "out":
            return out
        base = self.x0 if axis == 0 else self.y0
        step = self.dx if axis == 0 else self.dy
        return base + v * step

    @staticmethod
    def orthogonalise(pts, out_h, in_h, bend):
        if len(pts) == 2:
            a, b = pts
            if abs(a[0] - b[0]) < 0.5 or abs(a[1] - b[1]) < 0.5:
                return [a, b]
            if out_h and in_h:
                mx = a[0] + (b[0] - a[0]) * bend
                return [a, (mx, a[1]), (mx, b[1]), b]
            if not out_h and not in_h:
                my = a[1] + (b[1] - a[1]) * bend
                return [a, (a[0], my), (b[0], my), b]
            return [a, (b[0], a[1]), b] if out_h else [a, (a[0], b[1]), b]
        out = [pts[0]]
        last_dir = None
        n = len(pts) - 1
        for i in range(n):
            a, b = out[-1], pts[i + 1]
            if abs(a[0] - b[0]) < 0.5:
                last_dir = "v"
            elif abs(a[1] - b[1]) < 0.5:
                last_dir = "h"
            else:
                if i == 0:
                    first = "h" if out_h else "v"
                elif i == n - 1:
                    first = "v" if in_h else "h"
                else:
                    first = "v" if last_dir == "h" else "h"
                out.append((b[0], a[1]) if first == "h" else (a[0], b[1]))
                last_dir = "v" if first == "h" else "h"
            out.append(b)
        clean = [out[0]]
        for p in out[1:]:
            if abs(p[0] - clean[-1][0]) > 0.5 or abs(p[1] - clean[-1][1]) > 0.5:
                clean.append(p)
        return clean


# ---------------------------------------------------------------- svg

def esc(s):
    return html.escape(str(s), quote=True)


def data_uri(path, recolor=None):
    with open(path, "rb") as fh:
        raw = fh.read()
    if path.endswith(".svg"):
        text = raw.decode("utf-8")
        if recolor:
            text = text.replace("currentColor", recolor)
            text = re.sub(r'stroke-width="2"', 'stroke-width="1.6"', text)
        return "data:image/svg+xml;base64," + base64.b64encode(text.encode()).decode()
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def arrow_head(p, q, color, size=17):
    """Triangle tip at p, pointing away from q."""
    ang = math.atan2(p[1] - q[1], p[0] - q[0])
    bx, by = p[0] - size * math.cos(ang), p[1] - size * math.sin(ang)
    nx, ny = -math.sin(ang) * size * 0.46, math.cos(ang) * size * 0.46
    return '<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>' % (p[0], p[1], bx + nx, by + ny, bx - nx, by - ny, color)


def text_block(x, y, lines, size, color, anchor="middle", weight="normal", halo=True):
    out = []
    for k, ln in enumerate(lines):
        yy = y + k * LABEL_LINE
        base = 'x="%.1f" y="%.1f" font-family="%s" font-size="%d" text-anchor="%s" font-weight="%s"' % (x, yy, FONT, size, anchor, weight)
        if halo:
            out.append('<text %s fill="none" stroke="#fff" stroke-width="6" stroke-linejoin="round">%s</text>' % (base, esc(ln)))
        out.append('<text %s fill="%s">%s</text>' % (base, color, esc(ln)))
    return "".join(out)


def vertical_runs(routed, skip):
    """Vertical segments (x, y_low, y_high) of every routed edge except the one at index skip."""
    runs = []
    for k, (_, pts) in enumerate(routed):
        if k == skip:
            continue
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) < 0.5 and abs(a[1] - b[1]) > 1:
                runs.append((a[0], min(a[1], b[1]), max(a[1], b[1])))
    return runs


def hop_path(pts, verticals):
    """SVG path through pts. A horizontal run jumps over each vertical run that crosses it."""
    d = "M %.1f,%.1f" % tuple(pts[0])
    for a, b in zip(pts, pts[1:]):
        if abs(a[1] - b[1]) < 0.5 and abs(a[0] - b[0]) > 2 * HOP + 8:
            sign = 1 if b[0] > a[0] else -1
            lo, hi = sorted((a[0], b[0]))
            xs = sorted((vx for vx, y0, y1 in verticals if lo + HOP + 4 < vx < hi - HOP - 4 and y0 + 1 < a[1] < y1 - 1), reverse=sign < 0)
            last = None
            for vx in xs:
                if last is not None and abs(vx - last) < 2 * HOP + 2:
                    continue
                d += " L %.1f,%.1f A %d %d 0 0 %d %.1f,%.1f" % (vx - sign * HOP, a[1], HOP, HOP, 1 if sign > 0 else 0, vx + sign * HOP, a[1])
                last = vx
        d += " L %.1f,%.1f" % tuple(b)
    return d


def badge_spot(pts):
    """Centre of the numbered step badge for an arrow: just after its start, or mid-way on a short first run."""
    a, b = pts[0], pts[1]
    run = math.hypot(b[0] - a[0], b[1] - a[1])
    t = min(BADGE_AT, run / 2) / (run or 1)
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def badge_rect(centre, text):
    w = max(2 * BADGE_R, len(text) * 9 + 14)
    return (centre[0] - w / 2, centre[1] - BADGE_R, centre[0] + w / 2, centre[1] + BADGE_R)


def badge_svg(centre, text):
    x0, y0, x1, y1 = badge_rect(centre, text)
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d" fill="%s" stroke="#fff" stroke-width="2"/>' % (x0, y0, x1 - x0, y1 - y0, BADGE_R, INK)
            + '<text x="%.1f" y="%.1f" font-family="%s" font-size="15" font-weight="bold" text-anchor="middle" fill="#fff">%s</text>' % (centre[0], centre[1] + 5.5, FONT, esc(text)))


def label_candidates(pts, w, h):
    """Rectangles (x, y, w, h) where an edge label could sit, best first, with the segment each belongs to."""
    order = sorted(range(len(pts) - 1), key=lambda i: -(abs(pts[i + 1][0] - pts[i][0]) + abs(pts[i + 1][1] - pts[i][1])))
    out = []
    for i in order[:3]:
        a, b = pts[i], pts[i + 1]
        horizontal = abs(a[1] - b[1]) < 0.5
        for t in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8):
            mx, my = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if horizontal:
                out.append(((mx - w / 2, my - 13 - h, w, h), i))
                out.append(((mx - w / 2, my + 13, w, h), i))
            else:
                out.append(((mx + 12, my - h / 2, w, h), i))
                out.append(((mx - 12 - w, my - h / 2, w, h), i))
    return out


def label_penalty(rect, k, anchor, routed, lay, placed):
    """How badly a label rectangle crowds nodes, lines, container borders and other labels. 0 is clean."""
    x, y, w, h = rect
    r = (x, y, x + w, y + h)
    p = 0
    for i in lay.nodes:
        if any(overlap(r, ko) for ko in lay.keepouts(i)):
            p += 100
    for j, (_, pts) in enumerate(routed):
        for s, (a, b) in enumerate(zip(pts, pts[1:])):
            if j == k:
                if s != anchor and seg_hits(a, b, r, 6):
                    p += 40
            elif seg_hits(a, b, r, CLEAR):
                p += 60
    for zid in lay.zones:
        if any(seg_hits(a, b, r, CLEAR) for a, b in box_sides(lay.boxes[zid])):
            p += 25
    for other in placed:
        if overlap(r, other, 4):
            p += 80
    a, b = routed[k][1][anchor], routed[k][1][anchor + 1]
    if abs(a[1] - b[1]) < 0.5 and (x < min(a[0], b[0]) or x + w > max(a[0], b[0])):
        p += 10
    return p


def place_labels(routed, lay, reserved=()):
    """Choose a clean spot for every edge label. Returns a list of (rect, lines, penalty) by edge index.
    reserved holds rectangles (the step badges) that no label may cover."""
    placed, result = list(reserved), []
    for k, (e, pts) in enumerate(routed):
        label = e.get("label", "")
        if not label.strip():
            result.append(None)
            continue
        lines = label.split("\n")
        w = max(len(l) for l in lines) * 8.2 + 10
        h = len(lines) * LABEL_LINE - 2
        if e.get("label_at"):
            lx = lay.x0 + e["label_at"][0] * lay.dx
            ly = lay.y0 + e["label_at"][1] * lay.dy
            rect, anchor = (lx - w / 2, ly - 17, w, h), None
            pen = 0
        else:
            best = None
            for rect, anchor in label_candidates(pts, w, h):
                pen = label_penalty(rect, k, anchor, routed, lay, placed)
                if best is None or pen < best[0]:
                    best = (pen, rect)
                if pen == 0:
                    break
            pen, rect = best
        placed.append((rect[0], rect[1], rect[0] + rect[2], rect[1] + rect[3]))
        result.append((rect, lines, pen))
    return result


def lint_routes(routed, lay, labels):
    """Visual problems in the finished layout, as warnings."""
    warns = []
    zone_boxes = [lay.boxes[z] for z in lay.zones]
    for k, (e, pts) in enumerate(routed):
        name = "%s->%s" % (e["from"], e["to"])
        skip = lay.inside(e["from"]) if e["from"] in lay.zones else set()
        skip |= lay.inside(e["to"]) if e["to"] in lay.zones else set()
        hit = set()
        for a, b in zip(pts, pts[1:]):
            for i in lay.nodes:
                if i not in skip and any(seg_hits(a, b, ko) for ko in lay.keepouts(i, PAD - 2)):
                    hit.add(i)
        for i in sorted(hit):
            warns.append("arrow %s runs through the icon or label of %r; move the arrow to a gutter between nodes or change its port" % (name, i))
        if len(pts) - 2 > 3:
            warns.append("arrow %s has %d bends; move a node closer or route it along one lane" % (name, len(pts) - 2))
        if zone_boxes and any(not any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3] for b in zone_boxes) for p in pts[1:-1]):
            warns.append("arrow %s turns on empty canvas outside every container; relocate the target closer to its caller, or return along the entry path" % name)
        if labels[k] and labels[k][2] >= 60:
            warns.append("label of %s crowds a node, a line or a border; set label_at or change the route" % name)
    return warns


def build_svg(spec, lay):
    title = spec.get("title", "")
    edges = []
    routed = []
    for e in spec.get("edges", []):
        pts, so, si = lay.route(e)
        routed.append((e, pts))
    allx = [b[0] for b in lay.boxes.values()] + [b[2] for b in lay.boxes.values()] + [p[0] for _, pts in routed for p in pts]
    ally = [b[1] for b in lay.boxes.values()] + [b[3] for b in lay.boxes.values()] + [p[1] for _, pts in routed for p in pts]
    margin = 70
    top = 90 if title else 30
    minx, maxx = min(allx) - margin, max(allx) + margin
    miny, maxy = min(ally) - top, max(ally) + margin + 20
    W, H = maxx - minx, maxy - miny
    out = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="%.1f %.1f %.1f %.1f">' % (W, H, minx, miny, W, H)]
    out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#fff"/>' % (minx, miny, W, H))
    if title:
        out.append(text_block((minx + maxx) / 2, miny + 46, [title], 30, INK, weight="bold", halo=False))
    for zid in sorted(lay.zones, key=lay.depth):
        z = lay.zones[zid]
        color, bg, dash = ZONE_STYLES.get(z.get("style", "neutral"), ZONE_STYLES["neutral"])
        color, bg = z.get("color", color), z.get("bg", bg)
        x0, y0, x1, y1 = lay.boxes[zid]
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="18" fill="%s" stroke="%s" stroke-width="2.5"%s/>' % (
            x0, y0, x1 - x0, y1 - y0, bg, color, ' stroke-dasharray="%s"' % dash if dash else ""))
        bottom = z.get("title_side") == "bottom"
        ty = (y1 - 22) if bottom else (y0 + 32)
        badge = zone_icon_file(z)
        tx = x0 + 14 + (BADGE + 10 if badge else 8)
        out.append(text_block(tx, ty, [z.get("label", "")], 19, color, anchor="start", weight="bold", halo=False))
        if badge:
            by = (y1 - 10 - BADGE) if bottom else (y0 + 10)
            out.append('<image x="%.1f" y="%.1f" width="%d" height="%d" xlink:href="%s"/>' % (x0 + 14, by, BADGE, BADGE, data_uri(badge)))
    labels = []
    badges = {k: (badge_spot(pts), str(e["step"])) for k, (e, pts) in enumerate(routed) if e.get("step")}
    placed = place_labels(routed, lay, [badge_rect(c, t) for c, t in badges.values()])
    drawn = []
    for k, (e, pts) in enumerate(routed):
        color, dash = EDGE_STYLES[e.get("style", "solid")]
        both = e.get("both", False)
        line = [list(p) for p in pts]
        head = 17
        def pull(p, q):
            d = math.hypot(p[0] - q[0], p[1] - q[1]) or 1
            k2 = max(0.0, (head - 2) / d)
            return [p[0] + (q[0] - p[0]) * k2, p[1] + (q[1] - p[1]) * k2]
        line[-1] = pull(line[-1], line[-2])
        if both:
            line[0] = pull(line[0], line[1])
        d = hop_path(line, vertical_runs(routed, k))
        attrs = ' stroke-dasharray="%s"' % dash if dash else ""
        part = ['<path d="%s" fill="none" stroke="#fff" stroke-width="10" stroke-linejoin="round"/>' % d,
                '<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"%s/>' % (d, color, attrs),
                arrow_head(pts[-1], pts[-2], color)]
        if both:
            part.append(arrow_head(pts[0], pts[1], color))
        drawn.append((" A " in d, "".join(part)))
        if placed[k]:
            rect, lines, _ = placed[k]
            labels.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="#fff"/>' % (rect[0], rect[1], rect[2], rect[3]))
            labels.append(text_block(rect[0] + rect[2] / 2, rect[1] + 17, lines, 15, color, anchor="middle", halo=False))
    out.extend(part for jumps, part in sorted(drawn, key=lambda t: t[0]))   # jumping lines last, so the gap shows
    for centre, text in badges.values():
        out.append(badge_svg(centre, text))
    for i, n in lay.nodes.items():
        x, y = lay.pos[i]
        f = n["_file"]
        lines = lay.label_lines(n)
        if n["_module"]:
            w, h = n["_w"], n["_h"]
            dash = ' stroke-dasharray="8 6"' if n.get("tbd") else ""
            col = "#7D8998" if n.get("tbd") else INK
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="8" fill="#fff" stroke="%s" stroke-width="2"%s/>' % (x - w / 2, y - h / 2, w, h, col, dash))
            ty = y - (len(lines) - 1) * LABEL_LINE / 2 + 5.5
            out.append(text_block(x, ty, lines, 16, INK, halo=False))
            continue
        s = n["_w"]
        uri = data_uri(f, recolor=INK if n["_recolor"] else None)
        out.append('<image x="%.1f" y="%.1f" width="%d" height="%d" xlink:href="%s"/>' % (x - s / 2, y - s / 2, s, s, uri))
        if n.get("label_side") == "top":
            ty = y - s / 2 - 12 - (len(lines) - 1) * LABEL_LINE
        else:
            ty = y + s / 2 + 26
        out.append(text_block(x, ty, lines, 16, INK))
    out.extend(labels)
    if any(n["_aws"] for n in lay.nodes.values()) and spec.get("attribution", True):
        out.append(text_block(maxx - 20, maxy - 14, ["AWS Architecture Icons, Amazon Web Services"], 12, "#7D8998", anchor="end", halo=False))
    out.append("</svg>")
    return "\n".join(out), (W, H, minx, miny), lint_routes(routed, lay, placed)


# ---------------------------------------------------------------- png

def to_png(svg_path, png_path, scale=1.0):
    """Convert with the first tool found. Returns the tool name, or None."""
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-z", str(scale), "-o", png_path, svg_path], check=True)
        return "rsvg-convert"
    try:
        import cairosvg  # noqa: F401
        cairosvg.svg2png(url=svg_path, write_to=png_path, scale=scale)
        return "cairosvg"
    except ImportError:
        pass
    if shutil.which("inkscape"):
        subprocess.run(["inkscape", svg_path, "--export-type=png", "--export-filename=" + png_path, "--export-dpi=%d" % int(96 * scale)], check=True)
        return "inkscape"
    return None


# ---------------------------------------------------------------- draw.io

def build_drawio(spec, lay, geom):
    W, H, minx, miny = geom
    def sx(x): return round(x - minx)
    def sy(y): return round(y - miny)
    mxfile = ET.Element("mxfile")
    diagram = ET.SubElement(mxfile, "diagram", name=spec.get("title", "Architecture"))
    model = ET.SubElement(diagram, "mxGraphModel", dx="0", dy="0", grid="0", gridSize="10", page="0", pageWidth=str(int(W)), pageHeight=str(int(H)))
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")
    for zid in sorted(lay.zones, key=lay.depth):
        z = lay.zones[zid]
        color, bg, dash = ZONE_STYLES.get(z.get("style", "neutral"), ZONE_STYLES["neutral"])
        color, bg = z.get("color", color), z.get("bg", bg)
        x0, y0, x1, y1 = lay.boxes[zid]
        style = "rounded=1;arcSize=3;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;strokeWidth=2;fontColor=%s;fontStyle=1;fontSize=16;align=left;spacingLeft=%d;verticalAlign=%s;%s" % (
            bg, color, color, 14 + (BADGE + 10 if zone_icon_file(z) else 0), "bottom" if z.get("title_side") == "bottom" else "top", "dashed=1;" if dash else "")
        c = ET.SubElement(root, "mxCell", id="z_" + zid, value=z.get("label", ""), style=style, vertex="1", parent="1")
        ET.SubElement(c, "mxGeometry", {"x": str(sx(x0)), "y": str(sy(y0)), "width": str(round(x1 - x0)), "height": str(round(y1 - y0)), "as": "geometry"})
        badge = zone_icon_file(z)
        if badge:
            uri = data_uri(badge).replace(";base64,", ",")
            by = (y1 - 10 - BADGE) if z.get("title_side") == "bottom" else (y0 + 10)
            b = ET.SubElement(root, "mxCell", id="g_" + zid, value="", style="shape=image;imageAspect=0;aspect=fixed;image=%s;" % uri, vertex="1", parent="1")
            ET.SubElement(b, "mxGeometry", {"x": str(sx(x0 + 14)), "y": str(sy(by)), "width": str(BADGE), "height": str(BADGE), "as": "geometry"})
    for i, n in lay.nodes.items():
        x, y = lay.pos[i]
        if n["_module"]:
            w, h = n["_w"], n["_h"]
            style = "rounded=1;arcSize=12;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=%s;strokeWidth=2;fontSize=14;fontColor=%s;%s" % (
                "#7D8998" if n.get("tbd") else INK, INK, "dashed=1;" if n.get("tbd") else "")
            c = ET.SubElement(root, "mxCell", id="n_" + i, value=n.get("label", "").replace("\n", "<br>"), style=style, vertex="1", parent="1")
            ET.SubElement(c, "mxGeometry", {"x": str(sx(x - w / 2)), "y": str(sy(y - h / 2)), "width": str(round(w)), "height": str(round(h)), "as": "geometry"})
            continue
        s = n["_w"]
        uri = data_uri(n["_file"], recolor=INK if n["_recolor"] else None).replace(";base64,", ",")
        style = "shape=image;verticalLabelPosition=bottom;verticalAlign=top;imageAspect=0;aspect=fixed;fontSize=14;fontColor=%s;image=%s;" % (INK, uri)
        c = ET.SubElement(root, "mxCell", id="n_" + i, value=n.get("label", "").replace("\n", " "), style=style, vertex="1", parent="1")
        ET.SubElement(c, "mxGeometry", {"x": str(sx(x - s / 2)), "y": str(sy(y - s / 2)), "width": str(s), "height": str(s), "as": "geometry"})
    for k, e in enumerate(spec.get("edges", [])):
        pts, _, _ = lay.route(e)
        color, dash = EDGE_STYLES[e.get("style", "solid")]
        label = e.get("label", "").replace("\n", " ")
        style = "endArrow=classic;startArrow=%s;html=1;rounded=0;strokeWidth=2;strokeColor=%s;fontSize=13;labelBackgroundColor=#ffffff;%s" % (
            "classic" if e.get("both") else "none", color, "dashed=1;" if dash else "")
        src = ("z_" if e["from"] in lay.zones else "n_") + e["from"]
        dst = ("z_" if e["to"] in lay.zones else "n_") + e["to"]
        c = ET.SubElement(root, "mxCell", id="e%d" % k, value=label, style=style, edge="1", parent="1", source=src, target=dst)
        g = ET.SubElement(c, "mxGeometry", relative="1")
        g.set("as", "geometry")
        ET.SubElement(g, "mxPoint", {"x": str(sx(pts[0][0])), "y": str(sy(pts[0][1])), "as": "sourcePoint"})
        ET.SubElement(g, "mxPoint", {"x": str(sx(pts[-1][0])), "y": str(sy(pts[-1][1])), "as": "targetPoint"})
        arr = ET.SubElement(g, "Array", {"as": "points"})
        for p in pts[1:-1]:
            ET.SubElement(arr, "mxPoint", {"x": str(sx(p[0])), "y": str(sy(p[1]))})
        if e.get("step"):
            x0, y0, x1, y1 = badge_rect(badge_spot(pts), str(e["step"]))
            b = ET.SubElement(root, "mxCell", id="b%d" % k, value=str(e["step"]), vertex="1", parent="1",
                              style="rounded=1;arcSize=50;html=1;fillColor=%s;strokeColor=#ffffff;fontColor=#ffffff;fontStyle=1;fontSize=12;" % INK)
            ET.SubElement(b, "mxGeometry", {"x": str(sx(x0)), "y": str(sy(y0)), "width": str(round(x1 - x0)), "height": str(round(y1 - y0)), "as": "geometry"})
    return ET.tostring(mxfile, encoding="unicode")


# ---------------------------------------------------------------- main

def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--drawio", action="store_true")
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args(argv)
    spec = load_spec(a.spec)
    errs, warns = validate(spec)
    for w in warns:
        print("warning:", w, file=sys.stderr)
    if errs:
        for e in errs:
            print("error:", e, file=sys.stderr)
        return 1
    if a.check:
        try:
            layout_warns = build_svg(spec, Layout(spec))[2]
        except (SpecError, ValueError) as e:
            layout_warns = []
            print("note: layout checks skipped (%s)" % e, file=sys.stderr)
        for w in layout_warns:
            print("warning:", w, file=sys.stderr)
        warns = warns + layout_warns
        print("spec ok: %d nodes, %d zones, %d edges, %d warnings" % (len(spec["nodes"]), len(spec.get("zones", [])), len(spec.get("edges", [])), len(warns)))
        return 0
    if not a.out:
        ap.error("OUT_PREFIX is required unless --check is used")
    try:
        lay = Layout(spec)
        svg, geom, layout_warns = build_svg(spec, lay)
    except (SpecError, ValueError) as e:
        print("error:", e, file=sys.stderr)
        return 1
    for w in layout_warns:
        print("warning:", w, file=sys.stderr)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out + ".svg", "w", encoding="utf-8") as fh:
        fh.write(svg)
    print("wrote", a.out + ".svg")
    if not a.no_png:
        tool = to_png(a.out + ".svg", a.out + ".png", a.scale)
        if tool:
            print("wrote %s.png (%s)" % (a.out, tool))
        else:
            print("no PNG converter found (rsvg-convert, cairosvg, inkscape). The SVG is complete.", file=sys.stderr)
    if a.drawio:
        with open(a.out + ".drawio", "w", encoding="utf-8") as fh:
            fh.write(build_drawio(spec, lay, geom))
        print("wrote", a.out + ".drawio")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
