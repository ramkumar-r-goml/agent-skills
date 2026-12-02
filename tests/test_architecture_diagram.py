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
        self.assertIn("step number 1", text)

    def test_same_step_flag_silences_the_repeat_warning(self):
        s = self.spec()
        s["edges"].append({"from": "b", "to": "a", "step": 1, "label": "x", "same_step": True})
        _, warns = rd.validate(s)
        self.assertNotIn("step number 1", "\n".join(warns))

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
        _, (svg, _) = self.render()
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("1 go<", svg)
        self.assertGreaterEqual(svg.count("<polygon"), 2)

    def test_drawio_is_well_formed(self):
        lay, (svg, geom) = self.render()
        xml = rd.build_drawio(self.spec(), lay, geom)
        root = ET.fromstring(xml)
        cells = root.findall(".//mxCell")
        self.assertEqual(sum(1 for c in cells if c.get("edge") == "1"), 2)
        self.assertEqual(sum(1 for c in cells if c.get("vertex") == "1"), 4)  # three nodes and one zone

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

    def test_icons_are_not_stored_in_the_skill(self):
        for dp, _, files in os.walk(SKILL):
            for f in files:
                self.assertFalse(f.endswith((".png", ".jpg")), os.path.join(dp, f))


if __name__ == "__main__":
    unittest.main()
