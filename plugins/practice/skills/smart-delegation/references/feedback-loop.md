# Feedback 闭环与有限自更新

## 用户最简单的用法

`/smart-delegation feedback 上次没必要拆那么多，以后同类前端任务优先由主 Agent做。`
`/smart-delegation feedback 这次漏了接口错误分支，以后这类实现必须检查异常路径。`
`/smart-delegation evolve`
`/smart-delegation status`
`/smart-delegation rollback`

自然语言反馈也可触发本流程。用户不需要写 JSON；由主 Agent整理事实、调用状态工具。
不确定是哪一轮时使用当前可见任务；没有足够上下文只记为 unknown，不捏造此前执行记录。

## 先归因，后决定是否改 Skill

| category | 识别问题 | 优先修什么 |
|---|---|---|
| routing | 小事拆太细、依赖未分清、先读全仓再委派 | 路由规则 |
| brief | 漏需求、缺边界、缺验收条目 | 当次任务合同；确有复用价值再提规则 |
| worker | 清晰要求下仍漏做或实现错误 | 当次代码；多次证据后再调路由 |
| verification | 主 Agent只信完成报告、漏测异常分支 | 验收检查 |
| integration | 冲突、共享文件被并发改动、回归 | 隔离与整合 |
| runtime | 超时、工具不兼容、没有接入 | 接入层，不用更长 prompt 修工具问题 |
| skill | 策略本身矛盾、触发失准、记录不生效 | 最小规则修订 |
| unknown | 证据不足 | 只记录，不强行解释 |

先修复当前用户问题，再决定是否需要可复用规则。一次任务特例不升格为全局禁令。
反馈记录只含摘要、task_id、task_type、category、source、observations、去敏 evidence_refs 、实际使用的 policy_revision 与真实指标（未知值为 null）。
用户反馈/主 Agent 实际验收是改进依据；Worker 自我表扬不构成质量证据。

## 自动更新范围（默认）

自动写入项目 `.smart-delegation/state.json`，不写全局 `SKILL.md`，不改 CLAUDE.md、MCP、权限或模型配置。
脚本仅允许四类结构化规则：

1. `require_check`：增加一项验收检查。
2. `prefer_direct`：同类任务优先主 Agent执行。
3. `limit_parallelism`：收紧到 1 或保持上限 2。
4. `limit_repairs`：收紧到 0 或保持上限 1。

`task_type` 必须是：`exploration / logs / implementation / refactor / tests / frontend / debugging / architecture / production`。
`require_check` 可选值：`acceptance_matrix / negative_path / boundary_case / targeted_test / diff_scope / ui_interaction / api_compatibility / test_assertions`。
含义分别为验收逐条映射、异常路径、边界、相关测试、范围检查、界面交互、接口兼容、测试断言质量。

自动落地还必须同时满足：
- 至少一条用户明确提出该行为改进的反馈，或至少两个不同 task_id 的同类问题证据。
- 来源类别与新规则相符，适用 task_type 一致；主 Agent核对 evidence_refs，而非只看数量。
- 检查一个应该应用的场景和一个不应扩大应用的反例，确认不违背核心/用户约束。
- 本轮最多新增一条规则，总数不超过 12，不重复，不放宽已有上限。
- 记录来源反馈及静态检查的案例标识；写入后标记 `pending_live`，不声称已经提升质量。

以下只能提案：改默认 provider/模型、放宽权限或验收、扩大外发、增加并发/重试、删规则、跨项目共享、自由文本新策略、改核心文件/脚本。
用户明确确认后另走普通受控文件编辑流程；这个有限规则脚本不会执行这些改动。

## 执行步骤与工具

脚本只依赖 Python 3.9+ 标准库。下面的 SKILL_DIR 和 PROJECT 表示已确定的真实绝对路径；实际调用必须替换并正确引号。
用户反馈不能拼进 shell。先用 Write 工具写结构化 JSON，再把该文件路径传给脚本。

```bash
python3 "SKILL_DIR/scripts/skill_state.py" --project "PROJECT" init
python3 "SKILL_DIR/scripts/skill_state.py" --project "PROJECT" show
python3 "SKILL_DIR/scripts/skill_state.py" --project "PROJECT" record --input "PROJECT/.smart-delegation/feedback-input.json"
python3 "SKILL_DIR/scripts/skill_state.py" --project "PROJECT" apply --input "PROJECT/.smart-delegation/rule-input.json" --expected-revision 0 --approval auto
```

`--expected-revision` 必须来自本次最新 show；冲突先重新读取并重做差异判断，禁止盲重试覆盖其他会话。
`--approval confirmed` 仅限当前用户已经明确确认该具体项目规则，不是主 Agent自己授予权限的开关；仍受规则枚举及上限约束。
脚本无法证明反馈真来自用户、证据可信或静态推理正确，主 Agent必须负责真实性；它不是安全边界。

新增规则生效后，在下次**真实同类业务任务**应用并收集验收结果；不额外发起付费任务来给自己凑证据。
可用新的验收反馈确认规则曾在实际任务上通过：

```bash
python3 "SKILL_DIR/scripts/skill_state.py" --project "PROJECT" confirm --rule-id "rule-..." --feedback-id "fb-..." --expected-revision 1
```

确认要求是规则创建后另一个同类任务的反馈，accepted=true、有真实证据，并且记录的实际 policy_revision 包含该规则。这只表示一次实际应用通过，不表示统计意义的性能提升。
若变慢、无收益或产生误伤，显示最近变更并按用户 rollback 请求回退；保留反馈与审计记录，不回退业务代码。

```bash
python3 "SKILL_DIR/scripts/skill_state.py" --project "PROJECT" rollback --expected-revision 2
```

默认回退最近 policy 修改；指定 `--to-revision N` 可恢复更早规则集。回退也生成新 revision，不篡改旧记录。
state 文件损坏、版本不识别、锁冲突或写入受限时停止更新，业务任务可按稳定核心继续，明确记录失败。
没有 Python 时可继续执行委派策略并给出反馈/规则候选，但本版不宣称原子写入或自动持久化成功。

## 防止规则越积越差

每次 evolve 都检查重复、冲突、过度泛化和额外验证成本。
任何规则删改/合并先给对比；不因追求分数而改弱验收或修改原始反馈。
状态最多记录 500 条反馈；超过上限先提出归档方案，不静默删历史。只读 show 默认只显示最近 3 条反馈。
要升级核心时：备份旧包→写最小 diff→增加真实失败对应的回归案例→新会话对照旧版→用户确认→更新 CHANGELOG/版本。
稳定核心版本与每个项目的 policy revision 分开。更新 Skill 包不能覆盖项目反馈状态。
