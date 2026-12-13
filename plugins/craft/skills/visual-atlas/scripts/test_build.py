"""单页组装脚本的行为测试。

覆盖三类容易出现却不易肉眼看出的问题：外链泄漏、锚点丢失、用户内容
未经转义直接拼进 HTML。
"""

import re
import tempfile
import unittest
from pathlib import Path

import build_atlas
import svg


def sample_manifest():
    return {
        "title": "示例图解",
        "chapters": [
            {
                "id": "cluster",
                "title": "集群",
                "summary": "集群与作业边界",
                "blocks": [
                    {
                        "kind": "figure",
                        "svg": svg.layers(
                            "集群分层",
                            [
                                {"id": "a", "label": "登录节点", "layer": 0},
                                {"id": "b", "label": "GPU 节点", "layer": 1},
                            ],
                            [{"from": "a", "to": "b", "label": "调度"}],
                        ),
                        "caption": "图 1 · 集群分层",
                        "note": "先看边界，再看调度方向。",
                        "warn": "不要把逻辑分层当成机器分层。",
                    },
                    {"kind": "text", "html": "<p>本章说明集群边界。</p>"},
                ],
            },
            {
                "id": "queue",
                "title": "队列",
                "summary": "队列与优先级",
                "blocks": [
                    {
                        "kind": "figure",
                        "svg": svg.sequence(
                            "提交时序",
                            ["用户", "平台"],
                            [("用户", "平台", "提交")],
                        ),
                        "caption": "图 2 · 提交流程",
                    },
                    {
                        "kind": "table",
                        "headers": ["队列", "优先级"],
                        "rows": [["pretrain", "10000"]],
                    },
                ],
            },
        ],
    }


class BuildAtlasTest(unittest.TestCase):
    def build(self, manifest=None):
        manifest = manifest or sample_manifest()
        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "atlas.html")
            html = build_atlas.build_atlas(manifest, out)
            self.assertEqual(Path(out).read_text(encoding="utf-8"), html)
        return html

    def test_inline_svg_and_chapter_anchors(self):
        html = self.build()
        self.assertIn("<svg", html)
        self.assertIn('id="cluster"', html)
        self.assertIn('href="#cluster"', html)
        self.assertIn('id="queue"', html)
        self.assertIn('href="#queue"', html)

    def test_search_box_and_theme_toggle(self):
        html = self.build()
        self.assertIn('type="search"', html)
        self.assertIn("data-theme", html)
        self.assertIn("Ctrl+K", html)
        self.assertIn("<!doctype html>", html.lower())

    def test_styles_and_scripts_are_inline_and_offline(self):
        html = self.build()
        self.assertIn("<style>", html)
        self.assertIn("<script>", html)
        # 允许内联 data: 图标；外部样式/脚本一律不允许
        self.assertNotRegex(html, r'<link[^>]+href="(?:https?:)?//')
        # 只允许 svg 命名空间这一处 http，任何 src/href 外链都算失败。
        for match in re.finditer(r'(?:src|href)\s*=\s*"([^"]*)"', html):
            self.assertFalse(
                match.group(1).lower().startswith(("http://", "https://", "//")),
                f"发现外链：{match.group(0)}",
            )

    def test_note_warn_and_table_escaping(self):
        manifest = sample_manifest()
        manifest["chapters"][1]["blocks"][1]["rows"] = [
            ["<script>alert(1)</script>", "1"]
        ]
        html = self.build(manifest)
        self.assertIn("看什么", html)
        self.assertIn("最容易画错", html)
        self.assertIn("先看边界，再看调度方向。", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_figure_has_horizontal_scroll_hint(self):
        html = self.build()
        self.assertIn("图可横向滑动查看", html)

    def test_search_index_includes_svg_labels(self):
        # 图上出现的节点名也应能被搜索到，否则「按正文过滤」会漏掉图内信息。
        html = self.build()
        match = re.search(
            r'<section class="chapter" id="cluster" data-search="([^"]*)"', html
        )
        self.assertIsNotNone(match)
        self.assertIn("登录节点", match.group(1))
        self.assertIn("gpu 节点", match.group(1))


if __name__ == "__main__":
    unittest.main()
