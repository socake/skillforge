# 运行时接入与真实性

本包交付调度 Skill、合同、反馈状态工具和评测样例；不包含 DeepSeek MCP server、CLI agent loop 或 API 代理。
只安装本包不等于已经连上 DeepSeek。不要自动安装第三方服务或修改全局环境变量来“完成接入”。

## 已实测的接入形态（v0.2.0 新增）

2026-09-23 在本机核验：**原生 subagent 路径是通且够用的**，不需要 MCP 或外部 CLI。
`~/.claude/settings.json` 里 `ANTHROPIC_DEFAULT_HAIKU_MODEL` 指向 `deepseek-v4-flash`，
网关据此外发。因此 `Agent(model="haiku")` 起的 subagent 就是 DeepSeek worker，
自带完整 Read/Write/Bash tool loop，可直接读写文件、跑测试。

核验证据（每次接入变化后重做一遍）：
- subagent 的 transcript 里 assistant 消息的 `message.model` 字段
- `POST $ANTHROPIC_BASE_URL/v1/messages` 直连返回的 `model` 串

> 别信「别名＝模型」。同一批请求里 `claude-opus-5` 实际返回过 4 种不同 model 串，
> 说明网关后端会漂移。**每次记录实际返回串**，只凭请求参数不算证明。

同网关还有更强档 `deepseek-v4-pro`；当前实验只在 flash 上做过，pro 未测。

## 首次检查

1. 从当前实际工具清单/工具发现能力读取可用 Worker 工具及完整 schema，不猜 MCP 名称。
2. 读取当前用户已授权的接入说明或非敏感配置，确认 provider、请求模型和模型身份的证据来源。
3. 分清三种情况：
   - 原生 subagent：只有运行时确实支持并已配置跨提供商路由时，才可作为 DeepSeek Worker。
   - MCP/自定义工具：必须实际提供独立的 Read/Edit/Tool loop，不只是“给 DeepSeek 发一次消息”。
   - 外部 CLI/SDK：须已安装、调用约定已知、权限及工作区清楚，才可调用。
4. 确认工作区访问、只读限制、文件写入隔离、实际超时/轮数上限、取消机制和输出取回方式。
5. 核实允许将该项目代码/日志发往 DeepSeek。已存在有效授权可复用，不重复询问；无授权不外发。
6. 主模型从可信会话配置取值；Worker 模型从可信路由配置/服务端元数据取值。询问模型“你是谁”不是证明。
7. **给 Worker 的执行条件要留足余量**（实测三次假失败全源于此）：输出上限要覆盖 thinking 开销；
   单次写大文件会被截断且 tool call 断在半截、不报错；偶发空轮要重试一次而不是当收工。

用 `templates/runtime.example.json` 作为字段参考，在项目 `.smart-delegation/runtime.local.json` 记录非敏感结果。
此文件不是 Claude Code/MCP 的安装配置，也不会被脚本当成实际路由执行。不要填 API key、密码或完整凭据路径。
调用时必须仍匹配实际工具 schema；配置记录不能证明工具一定可用。

## 只读不等于一句“不要改文件”

Scout 优先使用运行时真正只读的能力。暴露 unrestricted Bash 的工具不能仅凭 prompt 被称为只读隔离。
测试、build、依赖安装可能写缓存、生成文件或访问外部系统，不放入严格 Scout。
无可验证只读限制时，只在已批准的隔离副本内处理去敏材料；没有此条件就由主 Agent 取证。

## 并行写入

本版不允许多个写 Worker 共用一个工作目录，即使承诺改不同文件。独立 worktree/容器内执行，主 Agent 串行整合与复测。
worktree 是变更隔离，不是完整安全沙箱；它不自动隔离凭据、网络或文件系统其他目录。
无法确认旧 Worker 停止时，不在同一目录继续修复。取消失败也不能通过另建一个 Worker 解决。

## 不可用时

报告具体状态：`worker_unavailable / identity_unknown / disclosure_not_approved / isolation_unavailable / schema_mismatch`。
在现有授权范围内改用主 Agent；用户要求“必须只用 DeepSeek”时，停在该执行条件并列出缺项，不冒充已执行。
不要重试一串猜测的工具名，不改变主会话 provider，也不声称 Skill 自动完成了接入。

## 最小烟测

只有在现有授权允许时，做一个无业务数据、无凭据、无生产资源的微型临时项目：
只读读取标记文件；受限写模式修改独立文件；核验文件结果、模型路由证据与任务终止。
先 1 个 Worker 验证成功，再验证隔离并行。烟测有真实成本，不应静默无限重复。
