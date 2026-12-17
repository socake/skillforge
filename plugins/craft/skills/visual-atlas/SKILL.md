---
name: visual-atlas
description: Use when turning design docs, code or operating notes into a shareable offline HTML atlas with inline SVG. Supports guided, automatic, template and manual layouts. Triggers include 画图解, 技术图鉴, 架构图汇总 and 单页图解.
---

# visual-atlas

## When to use

用于技术架构、流程、时序与数据关系图解。纯文字摘要或需要在线交互的数据看板使用其他工具。

## Procedure

首次使用按 [环境配置](references/engine.md) 安装依赖。在 Skill 根目录找到 scripts，使用激活的 Python 环境。

只读提取来源、采集时间、实体和有方向的关系。每图只回答一个问题，区分状态和动作、调用和时序、实测和推断。不补造关系或耗时，未知注明原因。源文档禁止写回，敏感信息不进入报告。

优先生成下列语义 JSON。每图一个对象，多图使用数组。名称保留原文。默认自动计算坐标。每条边只表达一个有证据的关系。

```json
{"title":"任务受理","subtitle":"接口先登记请求","nodes":[{"id":"api","label":"API","sub":"接收请求"},{"id":"db","label":"任务表","kind":"db"}],"edges":[{"from":"api","to":"db","kind":"data","label":"写入"}],"note":"看箭头方向","warn":"登记不代表执行完成"}
```

节点 kind 可选 info（默认）、store（运行时）、db、external、danger。边 kind 可选 sync（默认）、async、data、control、danger。标签简短，说明用 sub。简单线性图按阅读顺序给节点，默认每行最多四个。分支图用 layout.rows 二维 ID 数组排网格，空位用 null，或 layout.backbone 主线和 layout.below 父 ID 到子 ID 数组。分组用 groups 数组，每项含 label 和 ids。普通依赖图可用 mode 为 auto。默认 guided。明确的回调可给边 via 为 bottom。避免随意指定坐标。

在本 Skill 的 scripts 目录执行，输出默认放到 ~/share/visual-atlas/ 下独立子目录。
```sh
python3 atlas.py build input.json atlas.html
python3 atlas.py check atlas.html
python3 atlas.py preview atlas.html
```
逐张核对源事实、真实文字和走线。检查失败时按错误修正，禁止缩小字号、删事实或绕过检查。交付离线 HTML 和对应 SVG。未经授权不对外发布。

高级约束、模板和缓存见 references/engine.md。文档提取、旧版六函数、表格和 manifest 见 references/legacy.md。图型选取见 references/diagram-types.md。
