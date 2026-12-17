import tempfile
import unittest
from pathlib import Path

from jsonschema import ValidationError

import atlas
import geometry
import svg
from check_atlas import crossings, parse_svg
from engine import check, render


def chart():
    return {
        "title": "提交测试",
        "nodes": [{"id": i, "label": i.upper()} for i in "abcd"],
        "edges": [{"from": a, "to": b} for a, b in zip("abc", "bcd")],
    }


class Regression(unittest.TestCase):
    def test_long(self):
        for el in [
            '<path d="M0 50 H1000"/>',
            '<polyline points="0,50 1000,50"/>',
            '<line x1="0" y1="50" x2="1000" y2="50"/>',
            '<path d="M0 50 Q200 51 1000 50"/>',
        ]:
            _, _, r, _, l = parse_svg(
                '<svg viewBox="0 0 1180 200"><rect x="150" y="20" width="100" height="60"/>'
                + el
                + "</svg>"
            )
            self.assertGreater(crossings(l, r), 0)

    def test_schema(self):
        for d in [
            dict(chart(), nodes=[{"id": "1"}]),
            dict(chart(), version=4),
            dict(chart(), edges=[{"from": "x", "to": "a"}]),
            dict(chart(), nodes=chart()["nodes"] * 2),
        ]:
            with self.assertRaises((ValueError, ValidationError)):
                check(d)

    def test_stable(self):
        self.assertEqual(len({render(chart()) for _ in range(20)}), 1)

    def test_backbone(self):
        d = chart()
        d.update(layout={"backbone": ["a", "b", "c"], "below": {"b": ["d"]}})
        s = render(d)
        r, l, _ = geometry.shapes(s)
        self.assertEqual(r[1][0], r[3][0])
        self.assertFalse(geometry.collisions(l, r))

    def test_locked(self):
        d = chart()
        d["layout"] = {"locked": {"a": [50, 130]}}
        self.assertEqual(geometry.shapes(render(d))[0][0][:2], (50, 130))

    def test_manual(self):
        d = chart()
        d["mode"] = "manual"
        for i, n in enumerate(d["nodes"]):
            n.update(x=40 + i * 270, y=120, w=200)
        self.assertIn('width="200"', render(d))
        d["edges"][0]["points"] = [[248, 153], [300, 153]]
        with self.assertRaisesRegex(ValueError, "E210"):
            render(d)

    def test_elK(self):
        d = chart()
        d["mode"] = "auto"
        self.assertEqual(render(d), render(d))

    def test_cache(self):
        with tempfile.TemporaryDirectory() as p:
            d = chart()
            for v in [False, True, False]:
                self.assertEqual(atlas.compile_one(d, "classic", Path(p))[1], v)
                if v:
                    d["nodes"][1]["sub"] = "新数据"

    def test_long_label(self):
        d = chart()
        d["nodes"][2]["label"] = "多语言ABC" * 14
        self.assertNotIn("…", render(d))

    def test_collision(self):
        d = chart()
        d["layout"] = {"locked": {"a": [50, 130], "b": [52, 130]}}
        with self.assertRaisesRegex(ValueError, "E202"):
            render(d)

    def test_time(self):
        d = dict(
            mode="template",
            title="耗时",
            type="waterfall",
            subtitle="秒",
            spans=[dict(start=0, end=2, label="IO")],
        )
        self.assertIn("710.0", render(d))
        d["spans"][0]["end"] = -1
        with self.assertRaises(ValueError):
            render(d)

    def test_template(self):
        d = dict(
            mode="template",
            title="时序",
            type="sequence",
            actors=["A", "B", "C"],
            steps=[["A", "B", "提交"]],
        )
        self.assertEqual(render(d), render(d))

    def test_legacy(self):
        r, l, _ = geometry.shapes(
            svg.layers("测试", [dict(id="a", layer=0, label="节点")], [])
        )
        self.assertEqual(len(r), 1)

    def test_loop(self):
        d = chart()
        d["edges"].append({"from": "d", "to": "a", "via": "bottom"})
        self.assertIn("polyline", render(d))

    def test_groups(self):
        d = chart()
        d["groups"] = [dict(label="组", ids=["a", "c"])]
        with self.assertRaisesRegex(ValueError, "E215"):
            render(d)

    def test_reorder(self):
        a = render(chart())
        b = atlas.scope(a, 2)
        self.assertNotEqual(a, b)
        self.assertIn("url(#f2-", b)

    def test_increment(self):
        d = chart()
        d["layout"] = {"rows": [["a", "b", "c", "d"]]}
        a = geometry.shapes(render(d))[0]
        d["nodes"].append(dict(id="e", label="测试"))
        d["layout"]["rows"].append(["e"])
        self.assertEqual(a, geometry.shapes(render(d))[0][:4])
