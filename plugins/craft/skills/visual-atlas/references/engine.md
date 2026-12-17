# Visual Atlas V9 使用指南

## 环境配置

在 Linux 上使用 Python 3.11+、Node.js 20+、npm、fontconfig 与 Noto Sans CJK SC。Debian 系可安装 fontconfig 和 fonts-noto-cjk。进入本 Skill 的可写副本运行下列命令，首次安装需要访问公开软件源。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
npm ci --ignore-scripts --no-audit --no-fund
python3 -m unittest discover -s scripts -q
python3 scripts/atlas.py build benchmarks/fixtures/examples.json .results/example.html
python3 scripts/atlas.py check .results/example.html
```

安装后可离线构建。ELK.js 由 package-lock.json 固定版本。vendor/svg 包含 svg.path 7.0，解析器改用相对导入以避免与本地 svg.py 重名，保留 MIT 许可。输入和输出只放到受信目录。

## 输入

以 SKILL.md 为最小示例。可选 version 为 1。单图或图数组，第一图可指定 report 作为全书标题。source 写证据来源和时间。图的 title 是要说明的问题，subtitle 给出结论，note 和 warn 分别说明阅读方法和易误读之处。图中实体、时序、状态与证据须由作者核对。JSON Schema 负责常用字段和类型，编译时复核 ID 和几何约束。

- guided 默认采用网格。layout.rows 数组按从上到下的顺序给出各行，每个 ID 应出现一次，null 表示空位。分支可改用 layout.backbone 与 layout.below，二者与 rows 同时指定时优先 rows。layout.locked 可给出 ID 到左上角 [x,y] 的映射。groups 按成员包围框绘制，建议同组节点相邻。legend 可按边 kind 自定义短文案。
- 每条边用 ports 指定两个出入面，例如 EW 或 SN。via 为 bottom 时优先走下方，受阻会改走外侧。显式 ports 优先。最多比较 6 组间距，检测交叉、绕行和折点。有冲突时拆分或改变 rows，不能压缩文字或编造更短的实体名。
- auto 用 ELK 计算层级与端口方向，之后仍用本地路由。适合方向一致的短调用图。窄长、复杂嵌套或自环优先使用 guided 分解或 manual，无法满足条件时报错。
- manual 为每个节点指定 x、y、w，自动测量高度。边可用 points 给折点数组，端点必须落在对应节点边界上。原版完全固定尺寸走 legacy 的 canvas。
- template 的 type 取 sequence、swimlane、state、er 时分别给 actors 与 steps、lanes 与 steps、states 与 transitions、entities 与 relations。字段沿用 diagram-types.md。timeline 与 waterfall 使用 spans 数组，每项含 label、数值 start、end，subtitle 必须说明时间单位和来源。同一时轴按比例画条，零时长用 1 个画布单位标记。

## 运行

在 scripts 中执行。build 先在临时位置进行几何和浏览器检查，通过后输出 HTML 及同名 .figures 目录。check 额外检查交互、离线刷新、主题、打印和手机视口。preview 使用系统浏览器，bench 对单个 JSON 图执行 30 次布局。只检查本机可信报告，旧 manifest 的 text.html 会直接插入页面。

默认主题 classic。--theme refined 或 --theme compact 用于对比。缓存写入输出旁的 .atlas-cache，缓存与报告同等敏感，仅使用自己的受控目录，禁止直接分享缓存。--no-cache 关闭缓存。导出时只取本次清单对应的 SVG。修改节点优先复用原始 JSON。引擎不推断业务事实，检查通过后仍须核对来源并审阅箭头、文字与分组。

## 维护与验证

V9 保留 V8 的 CLI、JSON、engine 和 svg 导入接口。生成链按 typography 字体测量、layout 网格和 ELK、routing 走线、scoring 评分、solver 选优与 painting 绘制拆分。templates/common.py 共享 SVG 原语和 marker 编号，各图型独立，timeline 与 waterfall 共用 time_axis。

themes/tokens.json 定义共享颜色、字体和几何参数。css.json 保留浅色、深色与打印的变量映射，构建 HTML 时由 styles.py 填回 assets/atlas.css 的主题标记。classic、compact、refined 分别定义各自的间距和样式覆盖。更改主题或模板后重新启动 CLI，缓存按内容自动失效。固定基准和比较命令见 benchmarks/README.md。
