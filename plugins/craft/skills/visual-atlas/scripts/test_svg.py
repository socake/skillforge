"""五类图渲染函数的行为测试。

先写断言、再写实现：后续调整布局或字宽估算时，这些用例能立刻暴露
「SVG 不合法 / 文字溢出 / 多图 id 冲突」这类回归。
"""

import re
import unittest
import xml.etree.ElementTree as ET

import svg


def assert_valid_svg(case, markup):
    """所有图型共有的结构约束，集中一处避免各用例漏检。"""
    case.assertTrue(markup.startswith("<svg"), "返回值必须以 <svg 开头")
    case.assertIn('xmlns="http://www.w3.org/2000/svg"', markup)
    case.assertIn('viewBox="', markup)
    case.assertIn('width="100%"', markup)
    case.assertNotIn("NaN", markup)
    case.assertNotIn("undefined", markup)
    ET.fromstring(markup)  # 解析失败说明生成的不是合法 XML


class LayersTest(unittest.TestCase):
    NODES = [
        {"id": "web", "label": "Web 前端", "sub": "Vue · 操作界面", "layer": 0},
        {"id": "api", "label": "训练 API", "sub": "FastAPI · 接收提交", "layer": 1},
        {"id": "db", "label": "PostgreSQL", "sub": "存任务记录", "layer": 2},
        {"id": "k8s", "label": "Kubernetes", "sub": "外部作业系统", "layer": 2},
    ]
    EDGES = [
        {"from": "web", "to": "api", "label": "HTTPS"},
        {"from": "api", "to": "db", "label": "SQL 写入"},
        {"from": "api", "to": "k8s", "label": "创建 Job"},
    ]

    def test_shape(self):
        assert_valid_svg(self, svg.layers("分层架构", self.NODES, self.EDGES))

    def test_node_and_edge_counts(self):
        markup = svg.layers("分层架构", self.NODES, self.EDGES)
        self.assertEqual(markup.count('data-role="node"'), 4)
        self.assertEqual(markup.count('data-role="edge"'), 3)

    def test_long_label_is_wrapped_or_truncated(self):
        long_label = "超长节点名称" * 10
        markup = svg.layers(
            "长文本", [{"id": "x", "label": long_label, "layer": 0}], []
        )
        assert_valid_svg(self, markup)
        self.assertNotIn(long_label, markup)
        self.assertIn("…", markup)


class SequenceTest(unittest.TestCase):
    ACTORS = ["训练用户", "训练 API", "PostgreSQL"]
    STEPS = [
        ("训练用户", "训练 API", "提交训练"),
        ("训练 API", "PostgreSQL", "写入任务记录"),
        ("PostgreSQL", "训练 API", "返回记录 ID"),
    ]

    def test_shape(self):
        assert_valid_svg(self, svg.sequence("提交时序", self.ACTORS, self.STEPS))

    def test_counts(self):
        markup = svg.sequence("提交时序", self.ACTORS, self.STEPS)
        self.assertEqual(markup.count('data-role="actor"'), 3)
        self.assertEqual(markup.count('data-role="message"'), 3)

    def test_return_prefix_draws_dashed_arrow(self):
        markup = svg.sequence(
            "返回", ["A", "B"], [("A", "B", "请求"), ("B", "A", "~响应")]
        )
        self.assertIn("stroke-dasharray", markup)
        self.assertIn("响应", markup)
        self.assertNotIn("~响应", markup)


class StateMachineTest(unittest.TestCase):
    STATES = [
        {"id": "queued", "label": "排队"},
        {"id": "running", "label": "运行中", "tone": "warn"},
        {"id": "ok", "label": "成功", "tone": "ok"},
        {"id": "fail", "label": "失败", "tone": "diff"},
        {"id": "unknown", "label": "待确认", "tone": "unknown"},
    ]
    TRANSITIONS = [
        {"from": "queued", "to": "running", "label": "作业开始"},
        {"from": "running", "to": "ok", "label": "训练完成"},
        {"from": "running", "to": "fail", "label": "运行报错"},
        {"from": "queued", "to": "queued", "label": "重试排队"},
    ]

    def test_shape(self):
        assert_valid_svg(
            self, svg.state_machine("任务状态", self.STATES, self.TRANSITIONS)
        )

    def test_counts_and_tone_colors(self):
        markup = svg.state_machine("任务状态", self.STATES, self.TRANSITIONS)
        self.assertEqual(markup.count('data-role="state"'), 5)
        self.assertEqual(markup.count('data-role="transition"'), 4)
        self.assertIn("var(--atlas-ok", markup)
        self.assertIn("var(--atlas-warn", markup)
        self.assertIn("var(--atlas-diff", markup)
        self.assertIn("var(--atlas-unknown", markup)


class ErTest(unittest.TestCase):
    ENTITIES = [
        {"name": "用户", "fields": ["id: string", "name: string", "role: enum"]},
        {"name": "任务", "fields": ["id: string", "owner_id: string", "state: enum"]},
        {"name": "队列", "fields": ["name: string", "priority: int"]},
    ]
    RELATIONS = [
        {"from": "用户", "to": "任务", "label": "提交", "cardinality": "1:N"},
        {"from": "队列", "to": "任务", "label": "承载", "cardinality": "1:N"},
    ]

    def test_shape(self):
        assert_valid_svg(self, svg.er("实体关系", self.ENTITIES, self.RELATIONS))

    def test_counts_and_fields(self):
        markup = svg.er("实体关系", self.ENTITIES, self.RELATIONS)
        self.assertEqual(markup.count('data-role="entity"'), 3)
        self.assertEqual(markup.count('data-role="relation"'), 2)
        for field in ("owner_id: string", "priority: int"):
            self.assertIn(field, markup)


class SwimlaneTest(unittest.TestCase):
    LANES = ["训练用户", "训练平台", "Kubernetes"]
    STEPS = [
        {"lane": 0, "label": "提交表单", "order": 0},
        {"lane": 1, "label": "校验并登记", "order": 1},
        {"lane": 2, "label": "接收 Job", "order": 2},
        {"lane": 1, "label": "同步状态", "order": 3},
    ]

    def test_shape(self):
        assert_valid_svg(self, svg.swimlane("泳道流程", self.LANES, self.STEPS))

    def test_counts(self):
        markup = svg.swimlane("泳道流程", self.LANES, self.STEPS)
        self.assertEqual(markup.count('data-role="lane"'), 3)
        self.assertEqual(markup.count('data-role="step"'), 4)


class UniqueIdTest(unittest.TestCase):
    def test_two_diagrams_do_not_share_marker_ids(self):
        # 同一页内联多张 SVG 时，marker id 重复会让所有箭头指向同一个 marker。
        first = svg.layers("一", [{"id": "a", "label": "A", "layer": 0}], [])
        second = svg.layers("二", [{"id": "b", "label": "B", "layer": 0}], [])
        # 每种连线语义一个箭头，所以同一张图里会有一组 marker。
        ids = re.findall(r'id="([^"]+)-arrow-(?:sync|default)"', first + second)
        self.assertEqual(len(ids), 4)
        self.assertNotEqual(ids[0], ids[2])


if __name__ == "__main__":
    unittest.main()
