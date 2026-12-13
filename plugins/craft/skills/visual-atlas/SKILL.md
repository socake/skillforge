---
name: visual-atlas
description: Use when turning long design or operations docs into a shareable single-file HTML atlas — pick from 16 engineering diagram types, hand-place facade diagrams, auto-layout structural ones (layered, sequence, state machine, ER, swimlane), inline SVG on a 1180 canvas, with left index, search, deep links, zoom and light/dark. Triggers: 画图解, 技术图鉴, 文档汇总成图, 架构图汇总.
---

# visual-atlas

把「长文档」变成「可扫读的图 + 一行说明」。核心不是画得花，而是每张图
都回答一个明确问题，并且事实与原文逐条对得上。

## When to use

- 画图解 / 技术图鉴 / visual atlas
- 把这几份文档汇总成一张图 / 单页图解
- 架构图汇总 / 设计文档可视化 / 文档变成可分享的 HTML

## 输入

- **源文档**：用户提供的文档 token / URL 列表（在线文档或本地 Markdown）。只读，
  不做任何写回。数量不限，每份产一章。
- **输出目录**：由用户指定；未指定时用 `~/share/visual-atlas/`（下文记作 `$OUT`）。
- **视觉基线**：`references/style-guide.md` 与 `assets/atlas.css`。
- **图型规则**：`references/diagram-types.md`。

## 五步流程

每一步都有明确的命令或人工动作，没有「视情况处理」。

### 第 1 步：抽取（只读）

把每份文档导出为 XML，保留标题层级与表格：

```bash
mkdir -p "$OUT/source"
# 任意能把文档导出成结构化文本的命令均可，例如：
<docs-cli> export --doc <token> --format xml > "$OUT/source/<name>.xml"
```

- 人工动作：按 `<h1>`/`<h2>` 分节，抽出实体、流程步骤、状态词、权限表，
  写入 `$OUT/content.json`。
- 完成判据：四份 XML 非空；`content.json` 每章至少含 `entities`、`flows`、
  `states`、`tables` 四类中的相关项；抽查 5 个实体名/状态名与原文逐字一致。
- 禁止：任何 `docs +update`、`drive` 写入、对源文档的编辑调用。

### 第 2 步：选型（人工判断）

对 `content.json` 里的每个章节，先写下一句「这章要回答什么问题」，再从
`references/diagram-types.md` 的「回答什么问题」列反查图型。

产出选型表（可直接写进 manifest 注释）：

| 章节 | 问题 | 图型 | 输入要素 |
| --- | --- | --- | --- |
| 集群 | 服务分成哪些层、依赖往哪走 | 分层架构图 | 层、节点、依赖边 |
| 队列 | 提交一次任务谁先找谁 | 时序图 | 参与者、消息、返回 |
| 用户组 | 审批单经历哪些状态 | 状态机图 | 状态、事件、转移 |
| 用户体系 | 用户/角色/队列什么关系 | ER 图 | 实体、字段、基数 |

- 完成判据：每章至少 1 张图，且图型能直接回答表里的问题；同一问题不重复
  画两张同型图。
- 选型失败时改图型，不硬套模板；脚本未支持的图型按
  `diagram-types.md` 末尾的人工绘制要求交付。

### 第 3 步：渲染（脚本）

六个图函数在 `scripts/svg.py`，签名固定：

```python
canvas(title, subtitle, width, height, nodes, edges,
       groups=None, legend_kinds=None)           # 手工绝对坐标（门面图）
layers(title, nodes, edges, groups=None)         # 分层架构
sequence(title, actors, steps)                   # 时序
state_machine(title, states, transitions)        # 状态机
er(title, entities, relations)                   # 实体关系
swimlane(title, lanes, steps)                    # 泳道
```

**先决定手排还是自动**（详细判据见 `references/style-guide.md` 的
「手排还是自动布局」）：连线走向本身承载语义的图（系统上下文、对象映射、
状态分支）用 `canvas()` 给绝对坐标；结构规整的图（时序、ER、三列以内分层）
用自动布局。**状态机图里的节点必须全是状态**，不能把「写 Volcano」「回读确认」这类动作画成状态节点；动作走边标签或另画流程图。`er()` 的实体可带 `column`（0 起）显式指定列，按关系分列能消掉
大量跨列绕行；`swimlane()` 内容超过 1180 会打 WARN，需要拆步骤。
`canvas()` 的节点字段是
`{id, x, y, w, h, kind, label, sub}`，连线是
`{points: [(x,y)...], kind, label, label_at, arrow: bool}`，分组是
`{label, x, y, w, h}`。

```python
canvas("系统上下文", "平台只做登记与探测", 1180, 420,
       nodes=[{"id": "p1", "x": 300, "y": 180, "w": 220, "h": 100,
               "kind": "service", "label": "控制面", "sub": "登记 / 探测"}],
       edges=[{"points": [(560, 230), (700, 230)], "kind": "sync",
               "label": "kubeconfig", "label_at": (620, 224)}],
       legend_kinds=["sync"])
```

生成图并取回 SVG 字符串：

```bash
cd ~/.claude/skills/visual-atlas/scripts
python3 - <<'PY'
import json
from svg import layers, sequence, state_machine, er, swimlane

figure = {
    "kind": "figure",
    "svg": layers("集群分层", [
        {"id": "login", "label": "登录节点", "sub": "开发入口", "layer": 0},
        {"id": "gpu", "label": "GPU 节点", "sub": "训练负载", "layer": 1},
    ], [{"from": "login", "to": "gpu", "label": "调度"}]),
    "caption": "图 1 · 集群分层",
    "note": "先看边界，再看调度方向。",
    "warn": "不要把逻辑分层当成机器分层。",
}
print(json.dumps(figure, ensure_ascii=False))
PY
```

把输出的 figure block 粘进 manifest（或由一次性生成脚本写入）。所有 SVG
必须原样内联，禁止转成图片或外链。

- 完成判据：每个 SVG 能被 XML 解析器解析；文字不超框；同一页 marker id
  不重复（函数内部已按调用序号生成唯一 id）。
- 输入结构见 `references/diagram-types.md` 的「输入契约」。

### 第 4 步：组装（脚本）

manifest 结构：

```json
{
  "title": "系统图解",
  "chapters": [
    {
      "id": "cluster",
      "title": "集群",
      "summary": "一句话说明本章问题",
      "blocks": [
        {"kind": "figure", "svg": "<svg ...>", "caption": "图 1 · 分层",
         "note": "看什么", "warn": "最容易画错"},
        {"kind": "text", "html": "<p>受信正文…</p>"},
        {"kind": "table", "headers": ["列 1"], "rows": [["值"]]}
      ]
    }
  ]
}
```

- `note` / `warn` 可选，纯文本，分别渲染为「看什么」「最容易画错」。
- `text.html` 是受信 HTML，原样插入；其余字段全部转义。

```bash
cd ~/.claude/skills/visual-atlas/scripts
python3 build_atlas.py "$OUT/manifest.json" "$OUT/atlas.html"
```

- 完成判据：输出单文件 HTML，含左侧目录、顶部搜索、`#chapter-id` 深链、
  `data-theme` 明暗切换；CSS/JS 全部内联。

### 第 5 步：自检（脚本 + 人工）

先跑自动化检查：

```bash
cd ~/.claude/skills/visual-atlas/scripts
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v

python3 - <<'PY'
import json, os, xml.etree.ElementTree as ET
path = os.path.expanduser(os.environ.get("OUT", "~/share/visual-atlas") + "/manifest.json")
manifest = json.load(open(path, encoding="utf-8"))
count = 0
for chapter in manifest["chapters"]:
    for block in chapter.get("blocks", []):
        if block["kind"] == "figure":
            ET.fromstring(block["svg"])
            count += 1
print("svg ok:", count)
PY

python3 - <<'PY'
import os, re
path = os.path.expanduser(os.environ.get("OUT", "~/share/visual-atlas") + "/atlas.html")
html = open(path, encoding="utf-8").read()
bad = re.findall(r'(?:src|href)\s*=\s*"(?:https?:)?//[^"]*"', html)
assert not bad, bad
print("offline ok")
PY
```

再跑版式规格断言（画布宽度统一、无外链）：

```bash
python3 - <<'CHECK'
import os, re
html = open(os.path.expanduser(os.environ.get("OUT", "~/share/visual-atlas") + "/atlas.html"), encoding="utf-8").read()
widths = {int(float(m.group(1))) for m in
          re.finditer(r'viewBox="0 0 ([0-9.]+) [0-9.]+"', html)}
widths.discard(10)  # 箭头 marker 自身
assert widths == {1180}, f"画布宽度不统一：{sorted(widths)}"
assert not re.search(r'(?:src|href)\s*=\s*"(?:https?:)?//', html), "存在外链"
print("layout ok: viewBox 1180, offline")
CHECK
```

再做人工检查（逐项打勾，缺一项不算完成）：

- [ ] `file://` 打开页面，控制台无报错。
- [ ] 左侧目录每条都能跳到对应章节，URL 带 `#chapter-id`。
- [ ] 搜索框输入章节标题与正文关键词，命中章节数正确；Ctrl+K 能聚焦。
- [ ] 明暗切换生效，刷新后保持；断网刷新仍可打开。
- [ ] 打印预览无截断，宽图不撑破页面。
- [ ] 每张图都有「看什么」与「最容易画错」，且与原文事实一致。
- [ ] 跑 `python3 scripts/check_atlas.py <atlas.html>` 全绿（画布/字号/省略号/外链/占比/穿框/标签重叠七项）。
- [ ] 相邻两张图的节点字号、框高、线宽看起来一致（画布宽度统一后应自动满足）。
- [ ] 连线不穿节点、标签不互压（放大到 100% 逐张扫一遍）。

## 禁止事项

1. **不改原文**：源文档只读；不调用 `docs +update` 或任何写接口。
2. **不引外链**：不加 CDN、外部字体、外链图片、JS 框架；HTML 中不允许
   `src="http…"` / `href="http…"`（SVG 的 `xmlns` 命名空间除外）。
3. **不编造事实**：原文没有的实体、状态、时间不补；缺数据标「未知」。
4. **不混图型**：动作不是状态；依赖不是调用顺序；消息间距不是耗时；
   部署图不是网络拓扑。
5. **不绕过脚本**：五类图必须用 `svg.py` 生成，保证字号、间距、配色一致；
   需要新图型先扩展脚本与测试，再写进选型表。
6. **不放占位符**：交付页里不允许「TBD」「待补充」「视情况」这类占位。
7. **不改画布宽度**：所有图 `viewBox` 宽固定 1180；窄图靠内容居中，不缩画布。
8. **不靠省略号收尾**：标签放不下先换行、再缩短文案；截断成 `…` 视为未完成。
9. **不留大片空框**：图内容宽度不足画布 60% 时不允许交付。自动布局会在 stderr 打
   `[visual-atlas] WARN 图「…」内容宽 …/画布 …（…%），低于 60%`；看到就改手排
   （放大节点、拉开间距）或补充内容。状态机、流程这类节点少的图优先 `canvas()`。

## 目录

```
~/.claude/skills/visual-atlas/
├── SKILL.md
├── references/
│   ├── diagram-types.md   # 16 种图型的选型与输入契约
│   └── style-guide.md     # 字号/间距/状态色规范
├── assets/
│   └── atlas.css          # 单页样式，全部内联进产物
└── scripts/
    ├── svg.py             # 五类图渲染（仅标准库）
    ├── test_svg.py
    ├── build_atlas.py     # manifest -> 单文件 HTML
    └── test_build.py
```

## 节点与连线的语义（v1.1）

节点带 `kind` 时按类型着色，连线带 `kind` 时按关系着色，图底部自动生成图例：

| 节点 kind | 含义 | 表现 |
|---|---|---|
| `service`（默认） | 平台内服务 | 白底 + 蓝条 |
| `db` | 数据库 / 持久记录 | 沙色底 |
| `external` | 外部系统 / 外部输入 | 淡紫底 |
| `store` | 存储 / 数据对象 | 淡绿底 |
| `user` | 人或角色 | 白底 + 蓝条 |

| 连线 kind | 含义 | 线型 |
|---|---|---|
| `sync`（推荐默认） | 同步调用 | 蓝实线 |
| `async` | 异步 / 回调 | 紫虚线 |
| `data` | 数据 / 文件流转 | 绿点线 |
| `control` | 管理 / 授权动作 | 橙实线 |
| `danger` | 失败 / 冲突 | 红实线 |

`layers()` 还接受 `groups=[{"label": "...", "ids": [...]}]`，给一组节点画虚线边界框（标出系统边界）。

图注旁自动有「放大」按钮，点开是全屏 lightbox。

（示例：`layers(title, nodes, edges, groups=[{"label":"目标集群边界","ids":["k1","k2"]}])`）

## 已知限制（定版 2026-12-08）

这些是实测边界，不是待办；遇到时按括号里的绕法处理：

1. **ER 在 4 列以上存在绕行穿框**：`er()` 的同层/竖直避障对 3 列内有效；实体再多时，
   拒绝名单这类后排实体的关系线仍可能穿过中间卡。绕法：减实体、拆成两张 ER，
   或改用 `canvas()` 手排。
2. **`swimlane()` 没有自动折行**：步骤多或文案长会超 1180（会打 WARN）。绕法：拆步骤、
   缩短文案，或改 `canvas()`。
3. **`sequence()` 参与者超过 6 个**时列距会被压缩，消息标签趋于拥挤。绕法：拆成两段时序。
4. **`canvas()` 只做校验不做布局**：节点重叠、连线穿框要靠 `check_atlas.py` 兜底，
   坐标写错时它会给穿框/重叠计数。
5. **深色主题下卡片配色跟随主题**：`db/ext/store` 有深浅两套值；新增 kind 时
   必须同时补 `:root` 与 `html[data-theme="dark"]` 的变量，否则深色下会花。

## 定版自检（每次交付跑一遍）

```bash
cd ~/.claude/skills/visual-atlas/scripts
python3 -m unittest -q                       # 19 个单测
python3 check_atlas.py <产物.html>            # 7 项版式断言，必须全绿
```

`check_atlas.py` 覆盖：画布宽度统一 1180、字号白名单、无省略号、无外链、
内容占比 ≥60%、连线不穿节点、标签不重叠。
