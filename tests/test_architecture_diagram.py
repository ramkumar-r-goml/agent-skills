"""Tests for the aws-architecture-diagram skill's scripts. Standard library only, no network."""
import json
import os
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "aws-architecture-diagram")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import fetch_icons  # noqa: E402
import render_diagram as rd  # noqa: E402


def tiny_png(path):
    raw = b"\x00" + b"\xff\x00\x00\xff" * 4
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 1, 8, 6, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(raw * 1)) + chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(data)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.png = os.path.join(self.tmp.name, "i.png")
        tiny_png(self.png)

    def spec(self, **over):
        s = {
            "title": "T",
            "nodes": [
                {"id": "a", "label": "A", "icon": "file:" + self.png, "at": [0, 0]},
                {"id": "b", "label": "B", "icon": "file:" + self.png, "at": [1, 0]},
                {"id": "c", "label": "C", "icon": "file:" + self.png, "at": [2, 1]},
            ],
            "zones": [{"id": "z", "label": "Zone", "contains": ["b", "c"]}],
            "edges": [{"from": "a", "to": "b", "step": 1, "label": "go"},
                      {"from": "b", "to": "c", "step": 2, "label": "then"}],
        }
        s.update(over)
        return s


class Validation(Base):
    def test_clean_spec_has_no_errors(self):
        errs, _ = rd.validate(self.spec())
        self.assertEqual(errs, [])

    def test_unknown_reference_and_duplicate_id(self):
        s = self.spec()
        s["edges"].append({"from": "a", "to": "zzz"})
        s["nodes"].append({"id": "a", "label": "dup", "icon": "x", "at": [0, 0]})
        errs, _ = rd.validate(s)
        self.assertTrue(any("zzz" in e for e in errs))
        self.assertTrue(any("duplicate" in e for e in errs))

    def test_warns_on_orphan_and_long_labels_and_repeated_step(self):
        s = self.spec()
        s["nodes"].append({"id": "o", "label": "a very long label line here", "icon": "x", "at": [3, 3]})
        s["edges"].append({"from": "b", "to": "a", "step": 1, "label": "this label is far too long for an arrow"})
        _, warns = rd.validate(s)
        text = "\n".join(warns)
        self.assertIn("orphan", text)
        self.assertIn("over 18", text)
        self.assertIn("label is long", text)
        self.assertIn("step 1 is used", text)

    def test_same_step_no_longer_silences_the_repeat_warning(self):
        s = self.spec()
        s["edges"].append({"from": "b", "to": "a", "step": 1, "label": "x", "same_step": True})
        _, warns = rd.validate(s)
        text = "\n".join(warns)
        self.assertIn("step 1 is used", text)
        self.assertIn("same_step is no longer needed", text)

    def test_sub_steps_are_unique_and_do_not_warn(self):
        s = self.spec()
        s["edges"][0]["step"] = "1a"
        s["edges"].append({"from": "b", "to": "a", "step": "1b", "label": "x"})
        _, warns = rd.validate(s)
        self.assertNotIn("is used", "\n".join(warns))

    def test_two_way_arrow_needs_a_step(self):
        s = self.spec()
        s["edges"].append({"from": "a", "to": "c", "both": True, "label": "x"})
        _, warns = rd.validate(s)
        self.assertIn("two-way arrow with no step", "\n".join(warns))
        s["edges"][-1]["step"] = 3
        _, warns = rd.validate(s)
        self.assertNotIn("two-way", "\n".join(warns))

    def test_unnumbered_arrow_between_numbered_steps_warns_but_failure_path_may_skip(self):
        s = self.spec()
        s["edges"].append({"from": "a", "to": "c", "label": "x"})
        _, warns = rd.validate(s)
        self.assertIn("no step number but joins two numbered steps", "\n".join(warns))
        s["edges"][-1]["style"] = "alert"
        _, warns = rd.validate(s)
        self.assertNotIn("joins two numbered", "\n".join(warns))

    def test_example_spec_is_valid(self):
        with open(os.path.join(SKILL, "assets", "example-spec.json"), encoding="utf-8") as fh:
            spec = json.load(fh)
        errs, warns = rd.validate(spec)
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])


class Layout(Base):
    def test_zone_wraps_members_and_nested_zone_wraps_zone(self):
        s = self.spec()
        s["zones"].append({"id": "outer", "label": "Outer", "contains": ["z", "a"]})
        lay = rd.Layout(s)
        zx0, zy0, zx1, zy1 = lay.boxes["z"]
        for nid in ("b", "c"):
            bx0, by0, bx1, by1 = lay.boxes[nid]
            self.assertTrue(zx0 < bx0 and zy0 < by0 and zx1 > bx1 and zy1 > by1)
        ox0, oy0, ox1, oy1 = lay.boxes["outer"]
        self.assertTrue(ox0 < zx0 and oy0 < zy0 and ox1 > zx1 and oy1 > zy1)

    def test_zone_loop_is_an_error(self):
        s = self.spec()
        s["zones"] = [{"id": "p", "label": "P", "contains": ["q"]}, {"id": "q", "label": "Q", "contains": ["p"]}]
        with self.assertRaises(rd.SpecError):
            rd.Layout(s)

    def test_zone_is_wide_enough_for_its_title(self):
        s = self.spec()
        s["zones"][0]["label"] = "A very long zone title that is wider than its members"
        lay = rd.Layout(s)
        x0, _, x1, _ = lay.boxes["z"]
        self.assertGreater(x1 - x0, len(s["zones"][0]["label"]) * 10)


class Routing(Base):
    def orthogonal(self, pts):
        return all(abs(a[0] - b[0]) < 0.5 or abs(a[1] - b[1]) < 0.5 for a, b in zip(pts, pts[1:]))

    def test_same_row_is_one_straight_segment(self):
        lay = rd.Layout(self.spec())
        pts, so, si = lay.route({"from": "a", "to": "b"})
        self.assertEqual(len(pts), 2)
        self.assertEqual((so, si), ("right", "left"))

    def test_offset_row_gets_right_angle_bends(self):
        lay = rd.Layout(self.spec())
        pts, _, _ = lay.route({"from": "b", "to": "c"})
        self.assertTrue(self.orthogonal(pts))
        self.assertGreater(len(pts), 2)

    def test_via_tokens(self):
        lay = rd.Layout(self.spec())
        e = {"from": "a", "to": "c", "out_side": "top", "in_side": "left", "via": [[None, "in"]]}
        pts, _, _ = lay.route(e)
        self.assertTrue(self.orthogonal(pts))
        self.assertAlmostEqual(pts[-1][1], pts[-2][1])       # the last leg is level
        self.assertAlmostEqual(pts[0][0], pts[1][0])         # the first leg goes straight up

    def test_edge_to_a_zone_attaches_to_its_border(self):
        lay = rd.Layout(self.spec())
        pts, _, si = lay.route({"from": "a", "to": "z"})
        self.assertEqual(si, "left")
        self.assertAlmostEqual(pts[-1][0], lay.boxes["z"][0])


class Output(Base):
    def render(self, **kw):
        lay = rd.Layout(self.spec())
        return lay, rd.build_svg(self.spec(), lay)

    def test_svg_is_well_formed_and_has_labels_and_arrows(self):
        _, (svg, _, _) = self.render()
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn(">go<", svg)                      # the label no longer carries the step number
        self.assertIn(">1</text>", svg)                 # the step is a badge on the arrow
        self.assertGreaterEqual(svg.count("<polygon"), 2)

    def test_drawio_is_well_formed(self):
        lay, (svg, geom, _) = self.render()
        xml = rd.build_drawio(self.spec(), lay, geom)
        root = ET.fromstring(xml)
        cells = root.findall(".//mxCell")
        self.assertEqual(sum(1 for c in cells if c.get("edge") == "1"), 2)
        self.assertEqual(sum(1 for c in cells if c.get("vertex") == "1"), 6)  # three nodes, one zone, two step badges

    def test_cli_check_and_render(self):
        spec_path = os.path.join(self.tmp.name, "s.json")
        with open(spec_path, "w", encoding="utf-8") as fh:
            json.dump(self.spec(), fh)
        self.assertEqual(rd.main([spec_path, "--check"]), 0)
        out = os.path.join(self.tmp.name, "o", "d")
        self.assertEqual(rd.main([spec_path, out, "--no-png", "--drawio"]), 0)
        self.assertTrue(os.path.exists(out + ".svg") and os.path.exists(out + ".drawio"))

    def test_cli_rejects_bad_spec(self):
        spec_path = os.path.join(self.tmp.name, "s.json")
        bad = self.spec()
        bad["edges"].append({"from": "a", "to": "nope"})
        with open(spec_path, "w", encoding="utf-8") as fh:
            json.dump(bad, fh)
        self.assertEqual(rd.main([spec_path, "--check"]), 1)


class ModulesAndBadges(Base):
    def module_spec(self):
        s = self.spec()
        s["nodes"].append({"id": "m", "label": "Review\nQueue", "kind": "module", "at": [1, 1]})
        s["edges"].append({"from": "a", "to": "m", "label": "check", "step": "3"})
        return s

    def test_module_node_has_no_icon_and_draws_a_box_with_its_label(self):
        s = self.module_spec()
        self.assertEqual(rd.validate(s)[0], [])
        lay = rd.Layout(s)
        svg = rd.build_svg(s, lay)[0]
        self.assertTrue(lay.nodes["m"]["_module"])
        self.assertIn(">Review<", svg)
        self.assertEqual(len(lay.keepouts("m")), 1)     # the label is inside the box, so there is one keep-out

    def test_module_port_sits_outside_the_box(self):
        lay = rd.Layout(self.module_spec())
        x0, y0, x1, y1 = lay.boxes["m"]
        self.assertAlmostEqual(lay.port("m", "right", 0)[0], x1 + rd.GAP + 0, delta=0.5)
        self.assertAlmostEqual(lay.port("m", "bottom", 0)[1], y1 + rd.GAP, delta=0.5)

    def test_tbd_module_is_dashed(self):
        s = self.module_spec()
        s["nodes"][-1]["tbd"] = True
        svg = rd.build_svg(s, rd.Layout(s))[0]
        self.assertIn('stroke="#7D8998" stroke-width="2" stroke-dasharray="8 6"', svg)

    def test_warns_on_service_icon_for_a_tbd_node_and_on_lucide(self):
        s = self.spec()
        s["nodes"][0]["label"] = "Queue\n(TBD)"
        s["nodes"][0]["icon"] = "aws:sqs"
        s["nodes"][1]["icon"] = "lucide:search"
        text = "\n".join(rd.validate(s)[1])
        self.assertIn("marked TBD but carries a service icon", text)
        self.assertIn("uses a line icon", text)

    def test_node_with_neither_icon_nor_module_kind_is_a_module(self):
        s = self.spec()
        del s["nodes"][0]["icon"]
        self.assertEqual(rd.validate(s)[0], [])

    def test_badge_is_clear_of_edge_labels(self):
        s = self.spec()
        lay = rd.Layout(s)
        svg, _, warns = rd.build_svg(s, lay)
        self.assertEqual([w for w in warns if "crowds" in w], [])


class VisualPolish(Base):
    def test_arrow_ends_stay_outside_the_icon_and_its_label(self):
        lay = rd.Layout(self.spec())
        for side in rd.SIDES:
            x, y = lay.port("a", side, 0)
            for box in lay.keepouts("a", 0):
                self.assertFalse(box[0] < x < box[2] and box[1] < y < box[3], side)
        # the bottom port sits below the label text, not on it
        label_bottom = lay.keepouts("a", 0)[1][3]
        self.assertGreaterEqual(lay.port("a", "bottom", 0)[1], label_bottom + rd.GAP - 0.5)

    def test_label_placement_avoids_nodes_and_other_lines(self):
        s = self.spec()
        lay = rd.Layout(s)
        routed = [(e, lay.route(e)[0]) for e in s["edges"]]
        for entry in rd.place_labels(routed, lay):
            rect, _, penalty = entry
            self.assertEqual(penalty, 0)
            r = (rect[0], rect[1], rect[0] + rect[2], rect[1] + rect[3])
            for i in lay.nodes:
                self.assertFalse(any(rd.overlap(r, k) for k in lay.keepouts(i)))

    def test_crossing_lines_draw_a_hop(self):
        horizontal = [(0, 100), (400, 100)]
        crossing = [(200, 0), (200, 300)]
        d = rd.hop_path(horizontal, [(200, 0, 300)])
        self.assertIn(" A ", d)
        self.assertNotIn(" A ", rd.hop_path(crossing, [(500, 0, 300)]))
        self.assertNotIn(" A ", rd.hop_path(horizontal, [(399, 0, 300)]))   # too close to the end to hop

    def test_group_icon_is_drawn_top_left_and_can_be_switched_off(self):
        s = self.spec()
        s["zones"][0]["icon"] = "file:" + self.png
        lay = rd.Layout(s)
        svg, _, _ = rd.build_svg(s, lay)
        x0, y0 = lay.boxes["z"][0], lay.boxes["z"][1]
        self.assertIn('<image x="%.1f" y="%.1f" width="%d"' % (x0 + 14, y0 + 10, rd.BADGE), svg)
        s["zones"][0]["icon"] = "none"
        self.assertIsNone(rd.zone_icon_file(s["zones"][0]))

    def test_official_group_styles_exist_with_default_icons(self):
        for style in ("aws", "region", "vpc", "account"):
            self.assertIn(style, rd.ZONE_STYLES)
            self.assertIn(style, rd.GROUP_ICONS)

    def test_lint_flags_arrow_through_a_label_and_a_turn_on_empty_canvas(self):
        s = self.spec()
        s["nodes"].append({"id": "d", "label": "Middle label", "icon": "file:" + self.png, "at": [0.5, 0]})
        s["zones"].append({"id": "other", "label": "Other", "contains": ["d"]})
        s["edges"].append({"from": "a", "to": "c", "label": "x", "via": [[None, -3], [2, None]],
                           "out_side": "top", "in_side": "top"})
        lay = rd.Layout(s)
        _, _, warns = rd.build_svg(s, lay)
        self.assertTrue(any("empty canvas" in w for w in warns))

    def test_lint_flags_a_line_through_a_node_label(self):
        s = self.spec()
        s["nodes"][1]["at"] = [1, 1]
        s["nodes"].append({"id": "d", "label": "Blocker", "icon": "file:" + self.png, "at": [1, 0]})
        s["zones"][0]["contains"] = ["b", "c", "d"]
        s["edges"] = [{"from": "a", "to": "c", "step": 1, "label": "x", "out_side": "right", "in_side": "left", "via": [[2, None]]}]
        s["edges"].append({"from": "b", "to": "d", "step": 2, "label": "y"})
        lay = rd.Layout(s)
        _, _, warns = rd.build_svg(s, lay)
        self.assertTrue(any("runs through" in w for w in warns))

    def test_cli_check_prints_layout_warnings(self):
        spec_path = os.path.join(self.tmp.name, "s.json")
        s = self.spec()
        s["edges"].append({"from": "a", "to": "c", "style": "alert", "label": "x", "out_side": "top", "in_side": "top",
                           "via": [[None, -3], [2, None]]})
        with open(spec_path, "w", encoding="utf-8") as fh:
            json.dump(s, fh)
        import io
        import contextlib
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(rd.main([spec_path, "--check"]), 0)
        self.assertIn("empty canvas", err.getvalue())


class Icons(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old = fetch_icons.CACHE
        fetch_icons.CACHE = self.tmp.name
        self.addCleanup(setattr, fetch_icons, "CACHE", self.old)
        for rel in ("aws/compute/ec2.png", "aws/compute/ec2-rounded.png", "aws/ml/bedrock.png", "lucide/search.svg"):
            path = os.path.join(self.tmp.name, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "wb").write(b"x")

    def test_short_name_prefers_the_square_icon(self):
        self.assertTrue(fetch_icons.resolve("aws:ec2").endswith(os.path.join("compute", "ec2.png")))

    def test_exact_path_and_other_packs(self):
        self.assertTrue(fetch_icons.resolve("aws:ml/bedrock").endswith("bedrock.png"))
        self.assertTrue(fetch_icons.resolve("lucide:search").endswith("search.svg"))

    def test_missing_icon_lists_close_names(self):
        with self.assertRaises(ValueError) as cm:
            fetch_icons.resolve("aws:bedrockk")
        self.assertIn("no icon", str(cm.exception))

    def test_missing_pack_says_how_to_download(self):
        os.remove(os.path.join(self.tmp.name, "lucide", "search.svg"))
        os.rmdir(os.path.join(self.tmp.name, "lucide"))
        with self.assertRaises(ValueError) as cm:
            fetch_icons.resolve("lucide:search")
        self.assertIn("setup lucide", str(cm.exception))

    def test_search(self):
        self.assertIn("aws:ml/bedrock", fetch_icons.search("bedrock"))


class AwsSvgPack(unittest.TestCase):
    """The aws pack is the official SVG set with service/, resource/, group/ and category/ folders."""
    FILES = ("service/AmazonSimpleStorageService.svg", "service/AWSLambda.svg", "service/AmazonBedrock.svg",
             "resource/Users.svg", "resource/Document.svg", "group/AWSCloudlogo.svg", "group/Region.svg",
             "service/AmazonVirtualPrivateCloud.svg")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old = fetch_icons.CACHE
        fetch_icons.CACHE = self.tmp.name
        self.addCleanup(setattr, fetch_icons, "CACHE", self.old)
        for rel in self.FILES:
            path = os.path.join(self.tmp.name, "aws", rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" stroke-width="2"/>')

    def test_short_names_and_product_names_resolve(self):
        self.assertTrue(fetch_icons.resolve("aws:s3").endswith("AmazonSimpleStorageService.svg"))
        self.assertTrue(fetch_icons.resolve("aws:lambda").endswith("AWSLambda.svg"))
        self.assertTrue(fetch_icons.resolve("aws:bedrock").endswith("AmazonBedrock.svg"))   # Amazon prefix dropped
        self.assertTrue(fetch_icons.resolve("aws:users").endswith(os.path.join("resource", "Users.svg")))

    def test_exact_path_and_old_style_refs(self):
        self.assertTrue(fetch_icons.resolve("aws:service/AWSLambda").endswith("AWSLambda.svg"))
        self.assertTrue(fetch_icons.resolve("aws:compute/lambda").endswith("AWSLambda.svg"))

    def test_group_icon_aliases(self):
        self.assertTrue(fetch_icons.resolve("aws:cloud").endswith("AWSCloudlogo.svg"))
        self.assertTrue(fetch_icons.resolve("aws:group/Region").endswith("Region.svg"))

    def test_aws_icons_are_never_recolored(self):
        spec = {"nodes": [{"id": "a", "label": "A", "icon": "aws:lambda", "at": [0, 0]},
                          {"id": "b", "label": "B", "icon": "aws:users", "at": [1, 0]}], "edges": [{"from": "a", "to": "b", "label": "x"}]}
        lay = rd.Layout(spec)
        self.assertFalse(lay.nodes["a"]["_recolor"] or lay.nodes["b"]["_recolor"])
        self.assertEqual(lay.nodes["a"]["_w"], rd.ICON)
        self.assertEqual(lay.nodes["b"]["_w"], rd.ICON)             # service tiles and General icons share one size
        svg = rd.build_svg(spec, lay)[0]
        self.assertNotIn("stroke-width=\"1.6\"", svg)

    def test_icons_are_not_stored_in_the_skill(self):
        for dp, _, files in os.walk(SKILL):
            for f in files:
                self.assertFalse(f.endswith((".png", ".jpg")), os.path.join(dp, f))


if __name__ == "__main__":
    unittest.main()
