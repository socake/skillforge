---
name: plan-exec
description: Use when executing an already-approved implementation plan — dispatch work in file clusters, review each diff by risk tier, and keep progress in a ledger so context loss mid-run is recoverable. Triggers: plan-exec, 执行计划, 按计划实施. Does not write plans; a confirmed plan must exist first.
---

# plan-exec

## When to use

- A confirmed plan exists under `docs/plans/` and the work now is to implement it.
- The change spans several files or clusters and progress must survive context loss.
- Not for writing the plan, and not for a one-file edit.

把 `docs/plans/*-impl-*.md` / `*-plan-*.md` 里的 task 变成代码。

**不负责写计划** —— 那是 `brainstorm` + writing-plans 的活。这个 skill 只管把**已经确认过的**计划高效执行完。

三条不可让的原则：

1. **无计划不开工。** 找不到对应的 impl/design 文档就停下来问，不许凭对话里的口头描述直接写代码。
2. **按文件簇派发，不按 task 派发。** 一 task 一派发 + 一评审 = 每 task 至少 2 次 agent 往返。13 个 task 就是 26 次，每次都要重建上下文、重跑测试套件。
3. **评审按 diff 风险定档。** 一律深审会让评审吃掉四成墙钟（实测：给一个"照抄 brief"的 task 审了 11.2 分钟，是实现耗时的 4 倍）。

## 第 0 步：定位计划、装载约束、记基线

```bash
ls docs/plans/*impl*.md docs/plans/*plan*.md 2>/dev/null
```

三件事必须在派第一个 agent 之前做完：

**① 认计划。** 多份就问用户要哪一份。计划里的 `## Global Constraints` 段先完整读进来。

**② 装环境约束。** 读**项目内**的 `docs/plans/constraints/<repo>.md`（随仓库走，不随 skill 分发）。
这是环境陷阱的**唯一真源** —— 派发时把它整段塞进每个实现 agent 的 brief，
不要指望 agent 自己发现。没有对应文件就跳过，但要在输出里说一句"本仓库无已知约束记录"。
格式见本 skill 的 `constraints/example.md`。

**③ 现场量基线，不抄文档。** 计划里写的基线数字会随其他分支合入漂移（实测抄过期文档拿到 716/163，真实是 870/170）。

```bash
# 动手前跑一次，记下数字。命令从项目配置里认，不要硬编码。
cd backend && python -m pytest 2>&1 | tail -3
cd frontend && npx vitest run 2>&1 | tail -5
```

回归判据统一写成 **`基线 +N，无原有用例转红`**。数字对不上就查，不许改数字迁就结果。

## 第 1 步：分簇（决定派几个 agent）

分簇是**两维**判据，不是一维：

```
文件重叠      → 必须同簇（否则并行改同一文件会冲突）
模型档位不同  → 应该分段（否则要么低配跑错，要么简单 task 烧贵模型）
```

### 一维：文件重叠（决定簇边界）

**判据是"文件是否重叠"，不是"任务是否相关"。**

| 情况 | 做法 |
|---|---|
| 同一个文件被 N 个 task 碰（如 `PfsView.vue` 被 4 个 task 碰） | **一个** agent 串行做完这 N 个 task |
| 文件集零重叠（前端 `*.vue` vs 后端 `*.py`） | 两簇并行，各自 worktree |
| 某簇依赖另一簇的接口契约 | 被依赖的排前面，先合进主线再开下游 |

### 二维：模型档位（决定簇内分几段）

**批内 task 串行跑在同一个 agent 里，一个 agent 只有一个模型** ——
所以模型必须够得上批里**最难那个 task**，不是平均难度。
异质 task 捆一起会迫使你在"低配跑错"和"简单 task 烧贵模型"之间二选一。

**解法：簇内按档位分段。** 同一个 worktree 串行交接，不冲突，但模型能分档。

```js
// 同一 worktree 内分两段：转写型先用便宜档，集成型再用标准档接手
await agent(brief(转写型task组), {model: 'sonnet', label: '簇A-转写段'})
await agent(brief(集成型task组), {model: 'opus',   label: '簇A-集成段'})
```

档位映射（来自 superpowers SDD `SKILL.md:157-192`，不要靠回忆）：

| task 性质 | 判别信号 | 档位 |
|---|---|---|
| 转写型 | 计划里有完整代码，实现≈照抄；1-2 个文件 | 便宜档 `sonnet` |
| 集成型 | 多文件协调、删字段/改公共契约要扫调用点 | 标准档 `opus` |
| 数据敏感 | 动存量数据、带人工待填项、不可逆操作 | 标准档 `opus` |
| 设计判断 | 需要大范围代码理解或架构取舍 | 最强档 |
| 修复循环 4-5 轮 | 前面轮次没修好 | 比卡住的实现者**高一档** |
| 最终全分支评审 | 合并前终检 | 最强档，**不要用 session 默认** |

两条容易踩的：

- **派发时必须显式写 `model`。** 省略会继承 session 模型（通常是最贵的那个），
  整套分档静默失效 —— 这是 SDD 原文点名的坑。
- **轮次比单价贵。** 便宜模型在多步任务上常花 2-3 倍轮次，总成本反而更高。
  所以便宜档只给"计划里有完整代码"的转写型，**不给**对着散文描述写代码的 task。
  评审和写散文型实现的下限是中档，不是最便宜档。

### 两维冲突时

Task 5（删 fileset_type）和 Task 9（趋势落盘）都碰后端文件，但难度差一档 ——
**优先按文件分簇保正确性**，再在簇内分段调模型。
分不开就按最难 task 定模型：简单 task 烧点贵模型，比低配跑错便宜。

并行的**前置条件**：下游依赖的接口契约必须已经合并进主线，下游才是对着真代码写。
若某接口还没实现，把它排到上游簇最前面，并在下游 brief 里**钉死响应形状** —— 否则下游对着想象的形状写，合并后才暴露。

派发用 `Workflow`，形状固定：

```js
// 不相交的簇并行；每簇内部 task 串行由同一个 agent 做完
const results = await parallel(clusters.map(c =>
  () => agent(实现brief(c), {label: c.label, isolation: 'worktree'})
))
```

`isolation: 'worktree'` 只在**多簇并行改文件**时加，单簇不要加（白花 200-500ms + 磁盘）。

## 第 2 步：派发 brief

每个实现 agent 的 brief 必须带这六样，缺一样就会出返工：

```markdown
## 你要做的 task
<从计划里原样复制这几个 task 的完整段落，包括代码片段和测试片段>

## 文件边界
只改这些文件：<簇内文件清单>
碰到清单外的文件要改 → 停下来报告，不要自己扩范围。

## 环境约束（开工就得知道，别自己重新发现）
<整段贴 docs/plans/constraints/<repo>.md>

## 既有约定
<同类功能现在怎么写的，指到具体文件:行。不给基准 agent 会按自己品味重新发明规范>

## 回归判据
基线 <现场量到的数字> +N，无原有用例转红。
验证命令：<从项目配置认>

## 禁区
<计划里"禁止事项"段原样搬过来>
```

**作者自验前置**：计划里写的测试片段和关键实现片段，派发前你自己先跑一遍。
实测有个 task 花 33 分钟，大头是踩两个本该先发现的坑 —— 别让实现者当排雷工。

## 第 3 步：评审分档

先看 diff 性质，再决定档位。**不要一律深审。**

| diff 性质 | 判别 | 档位 | 评审 prompt |
|---|---|---|---|
| **转写型** | 计划里有完整代码，实现≈照抄 | 便宜核对 | `templates/review-transcribe.md` |
| **逻辑型** | 判定链、过滤、状态机 | 深审 | `templates/review-logic.md` |
| **集成型** | 改公共函数、动多处调用点 | 深审+全调用点 | `templates/review-integration.md` |

转写型可以先用 `diff` 机械验证，字节相同就不必派 agent 读一遍。

深审的关键指令是**"独立复现"而非"阅读判断"** —— 实测两个 Important 缺陷（N+1、DELETE 键退化）
都是评审自己跑代码复现出来的，光读代码会漏。这句话在模板里，不要省。

需要完整的多维度审查（合并前把关）时，别在这儿手搓，直接转 `clean-review`。
这个 skill 的评审是**逐簇快检**，clean-review 是**分支级终检**，两者不重复。

## 第 4 步：记 ledger

上下文压缩会丢会话记忆，ledger 文件和 `git log` 不会。

写到 `docs/plans/.ledger/<计划文件名>.md`（目录不存在就建）：

```markdown
## <计划名> — 基线 后端<N>/前端<M>
- [x] Task 1-2（簇A/后端）实现 3.4min 评审 便宜核对 通过
- [x] Task 3（簇A/后端）实现 33.4min 评审 深审 → 2 Important 已修
- [ ] Task 7-8（簇B/前端）阻塞：等 Task 11 的 range 参数合主线
### 延后的小问题
- <一行一条，附原因>
### 实测基线漂移
- <每次跑全量套件的真实数字，带日期>
```

每个 task 完成、每轮修复、每条延后都追加一行。**恢复时信 ledger 和 `git log`，不信自己的记忆。**

## 禁区

- **不许 commit。** 改完 `git add` 进暂存区，让作者看过暂存 diff 再落。
- 不许改计划里的基线数字来迁就跑出来的结果。
- 不许在 brief 里省掉环境约束段，"这个 agent 应该知道"是错的，实测被独立重新发现过两次。
- 不许把 `-q` 叠加到 pytest 命令上（`pyproject.toml` 的 addopts 已含 `-q`，再叠会吞掉 `N passed` 汇总行）。
- 不夹带计划外的顺手重构。

## 常见自我合理化

| 借口 | 事实 |
|---|---|
| "这两个 task 挺相关的，一起派" | 判据是文件是否重叠，不是相关性。不重叠的合并只是让串行变长。 |
| "前端后端一起开，快" | 前端依赖的接口没合主线，前端就是对着想象写。契约先行。 |
| "这个 diff 小，扫一眼就行" | 小 diff 也能藏 N+1 和键退化。看的是 diff 性质，不是行数。 |
| "基线数字计划里有，直接用" | 会漂移。现场量一次的成本是 30 秒。 |
