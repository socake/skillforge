"""Regression boundaries that must survive template and theme edits."""

import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import atlas
import engine
import styles
import svg
from build_atlas import _CSS_PATH


class CompatibilityTest(unittest.TestCase):
    def test_all_palettes_resolve(self):
        css = styles.stylesheet(_CSS_PATH.read_text())
        self.assertNotRegex(css, r"@[\w-]+@|/\* theme:")
        self.assertIn("--atlas-ink: " + styles.COLORS["ink"], css)
        self.assertIn("--atlas-ink: " + styles.COLORS["dark-ink"], css)
        self.assertIn("--va-border:" + styles.COLORS["app-border"], css)

    def test_legacy_template_exports(self):
        for name in ("sequence", "er", "layers", "swimlane", "state_machine", "canvas"):
            self.assertEqual(getattr(svg, name).__module__, f"templates.{name}")
        self.assertIs(engine.svg, svg)

    def test_shared_marker_space(self):
        outputs = [
            svg.canvas("图", "", 1180, 270, [], []),
            svg.sequence("图", ["A", "B", "C"], [("A", "B", "返回")]),
            svg.canvas("图", "", 1180, 270, [], []),
        ]
        ids = re.findall(r'<marker id="([^"]+)"', "".join(outputs))
        self.assertTrue(ids)
        self.assertEqual(len(ids), len(set(ids)))

    def test_version_tracks_template_and_theme(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            atlas, "HERE", Path(folder) / "scripts"
        ), patch.object(atlas, "FONTS", []):
            root = Path(folder)
            names = [
                "scripts/templates/foo.py",
                "themes/classic.json",
                "assets/atlas.css",
                "node_modules/elkjs/lib/elk.bundled.js",
            ]
            for n in names:
                f = root / n
                f.parent.mkdir(exist_ok=True, parents=True)
                f.write_text("base")
            self.addCleanup(atlas.version.cache_clear)
            atlas.version.cache_clear()
            previous = atlas.version()
            for n in names[:2]:
                (root / n).write_text("changed")
                atlas.version.cache_clear()
                self.assertNotEqual(previous, atlas.version())
                previous = atlas.version()
