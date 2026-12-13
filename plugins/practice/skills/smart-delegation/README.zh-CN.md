# Smart Delegation v0.1.0

**主 Agent（优先 Opus）负责决策与验收；DeepSeek Worker 负责可独立、可验证的执行；通过反馈逐步修正调度。**

## 安装

将本文件所在的整个 `smart-delegation` 目录复制到以下任一位置：

- 项目使用：`你的项目/.claude/skills/smart-delegation/`
- 个人全局使用：`~/.claude/skills/smart-delegation/`

优先先在一个项目试用。不要同时安装同名全局与项目版本，以免加载到另一份。
复制前检查目标目录不存在；已有版本先备份并比较，不直接覆盖。然后打开该项目的 Claude Code 会话。
目录中的 `SKILL.md` 必须保留这个名称，不要只复制 README 或把 zip 当 MCP 安装。

本包是本地文件 Skill。官方支持上述位置及 `/skill-name` 显式调用。创建顶层 skills 目录后若当前会话未发现它，重开会话。

## 开始使用

```text
/smart-delegation init
```

Agent核验你当前已经具备的 DeepSeek 工具、模型路由证据、数据外发权限与隔离能力。
**这一步不会安装 DeepSeek MCP，也不会改全局 API 地址。缺少 Worker 接入时，策略仍可运行，但任务由主 Agent直做并说明缺项。**

随后：

```text
/smart-delegation 按已确认的方案统一这些组件。你决定哪些任务委派给 DeepSeek，最后你自己验收。
```

默认没有 `context: fork`，也不强制设置主模型；Skill 留在当前主会话中。希望用 Opus 主控时，先让当前会话使用实际可用的 Opus。
自动触发受 Agent判断影响，不能保证每次触发；要显式使用就写 `/smart-delegation`。

## 最有用的反馈方式

直接说问题和期待，不必写结构化数据：

```text
/smart-delegation feedback 这次漏了异常路径。以后同类实现必须检查失败分支，不要只看 build。
/smart-delegation feedback 这个小修改不应该开三个 worker，以后同类任务优先直接做。
/smart-delegation evolve
/smart-delegation status
/smart-delegation rollback
```

Agent先区分是路由、任务描述、执行、验收还是接入问题，修当前问题后再决定是否形成规则。
模糊的一次抱怨只记录；明确的用户改进要求或不同任务的重复证据，才可能形成自动更新。

## “自动加强”实际做什么

`SKILL.md` 是稳定核心；本项目 `.smart-delegation/state.json` 保存反馈、有限学习规则、版本和回退记录。
每次调用读取相关项目规则，所以跨会话生效；全局安装时也不会把一个项目的经验带到另一个项目。

默认可自动增加检查、优先直做、收紧并发或返修。不能自动放宽权限、删除验收、增加预算、更换提供商或重写核心。
更新先标记 `pending_live`；真实同类任务完成且验收通过后才可确认一次应用通过。
修改核心策略依然支持：先给 diff 和回归计划，用户确认后修订 core 版本。不是永远禁止改核心。

这是“在你使用 Skill 的任务/反馈会话中”迭代；不是模型训练、后台守护进程、定时升级，也不承诺越用必然越好。

## 目录

```text
smart-delegation/
  SKILL.md                     调度与反馈入口
  README.zh-CN.md               安装与用法
  INSTALL_PROMPT.zh-CN.md       可直接交给 Agent的安装提示
  CHANGELOG.md / TEST_REPORT.md 版本与实测范围
  references/                  路由、接入、合同、反馈、评测（按需读取）
  templates/                   任务、回报、接入、反馈、学习规则模板
  scripts/skill_state.py        本地状态、版本冲突检测、原子保存与回滚
  tests/test_skill_state.py     无模型调用的单元测试
  evals/cases.json              调度与反馈行为回归案例
```

## 依赖与边界

Claude Code须能加载本地 Skills；反馈状态脚本需要 Python 3.9+，仅用标准库，无 pip 安装。
脚本无模型调用、无网络、无业务 shell 执行，只操作选定项目的 `.smart-delegation/`。该目录默认 gitignore，含最小化记录但不应含密钥。
规则脚本校验结构与受限变更，不证明用户身份、证据真实性、模型质量，也不能代替真正的工具权限/沙箱。
没有 Python 时可使用调度策略和候选提示，但不能声称脚本化反馈已经持久化。

实际 DeepSeek 接入、云端密钥、模型价格、延迟与模型能力由你的运行环境决定，不在本包硬编码。
本包没有在你的机器安装，也未连接你的 Opus/DeepSeek 服务。真实集成验收按 references/runtime-binding.md 和 evaluation.md 执行。

## 官方依据（核验日期：2026-09-23）

- Claude Code Skills：安装、显式触发、内联/fork、按需加载及评测。
- Claude Code Subagents：真实模型选择、工具与权限配置。
- Anthropic 多 Agent实践：明确任务边界、控制复杂度与评估协调成本。
- 官方 skill-creator：反馈与回归测试驱动迭代。

```text
https://code.claude.com/docs/en/skills
https://code.claude.com/docs/en/sub-agents
https://www.anthropic.com/engineering/multi-agent-research-system
https://github.com/anthropics/skills/tree/main/skills/skill-creator
```

这些来源用于机制和设计方法；本包的具体阈值、规则及脚本是本次制定的初版方案，不是官方推荐配置。
