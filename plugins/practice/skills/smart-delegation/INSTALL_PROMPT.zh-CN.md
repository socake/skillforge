# 复制下面这段给你的 Claude Code

请把我提供的 smart-delegation v0.1.0 Skill 包安装到当前项目的 `.claude/skills/smart-delegation/`。
先阅读包内 README.zh-CN.md 和 SKILL.md，并确认当前项目的真实根目录。
已有同名 Skill 时先展示差异、保留原件，不覆盖我的本地修改；没有则复制完整目录。
不要改我的主模型、API 地址、密钥、MCP、权限、CLAUDE.md 或 Git 历史，不自动安装新服务。
执行包内 Python 单元测试，然后加载 `/smart-delegation init`。
核验我已配置的 DeepSeek 工具与 schema、可信模型路由证据、数据外发许可、只读与隔离能力。
没有实际 Worker 时就明确列出缺项，不假装启动，不把原生 Claude subagent 说成 DeepSeek。
默认启用项目级反馈记录和有限规则更新；核心策略、权限及预算放宽必须给我确认。
最后报告实际安装路径、脚本测试结果、Worker 接入是否可用、哪些尚未实测，并给一个可直接使用的调用示例。
