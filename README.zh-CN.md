# skillforge

[English](README.md) | **中文**

> 一座可移植的 **Claude Code 技能锻造厂** —— 排障、云治理、工程实践与交付物,
> 打包成可安装插件。一条命令装到任何机器,无需克隆。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin%20marketplace-d97757)](https://code.claude.com/docs/en/plugin-marketplaces)
[![Validate](https://github.com/socake/skillforge/actions/workflows/validate.yml/badge.svg)](https://github.com/socake/skillforge/actions/workflows/validate.yml)

**13 个技能 · 4 个插件 · 1 条命令安装。** 🌐 [在线落地页](https://socake.github.io/skillforge/)

技能(skill)是一组指令文件夹,Claude Code 按需加载,用可复现的方式完成专门任务。这个仓库
把我的技能打包成正规的 **插件市场(plugin marketplace)** —— 带版本、经 CI 校验、跨机器
可移植,而不是绑死在某台笔记本上的一堆软链。

## 安装

在任何装了 [Claude Code](https://claude.com/claude-code) 的机器上 —— **无需克隆**。先注册市场一次,
再按需安装:

```bash
claude plugin marketplace add socake/skillforge

claude plugin install sentinel@skillforge   # K8s / EKS / ACK 排障、根因分析、Dockerfile 审查
claude plugin install thrift@skillforge     # AWS 成本扫描、IAM / RAM 最小权限审查
claude plugin install craft@skillforge      # PR 描述、架构图、单文件 HTML 报告
claude plugin install practice@skillforge   # 运维会话、长任务开场、真实浏览器 e2e 验证
# 重启 Claude Code,然后:  claude plugin list
```

或从本地副本(开发用):`./scripts/install.sh`。卸载用 `./scripts/uninstall.sh`。

## 技能

### `sentinel` — 排障与应急

| 技能 | 干什么 |
|------|--------|
| [`k8s-triage`](plugins/sentinel/skills/k8s-triage/SKILL.md) | 对异常 Kubernetes 工作负载只读、证据优先地排障 —— 固定顺序,给有据的根因而非一堆日志。 |
| [`eks-triage`](plugins/sentinel/skills/eks-triage/SKILL.md) | EKS 特有排障:节点组不上线、VPC CNI 崩、IRSA/IAM 不足、Karpenter 不扩容、子网 IP 耗尽。 |
| [`ack-triage`](plugins/sentinel/skills/ack-triage/SKILL.md) | 阿里云 ACK 特有排障:ECI 拉镜像超时、节点池、Terway CNI、CCM/SLB 无后端。 |
| [`incident-rca`](plugins/sentinel/skills/incident-rca/SKILL.md) | 系统化根因分析:时间线、变更关联、并行验证假设,产出根因卡或无指责复盘。 |
| [`dockerfile-audit`](plugins/sentinel/skills/dockerfile-audit/SKILL.md) | 从安全/体积/可复现/可维护四轴审查 Dockerfile —— 按严重度给问题清单和修法。 |

### `thrift` — 成本与最小权限

| 技能 | 干什么 |
|------|--------|
| [`aws-cost-scan`](plugins/thrift/skills/aws-cost-scan/SKILL.md) | 只读扫 AWS 浪费 —— 闲置负载均衡、未关联 EIP、孤儿快照、超配节点池 —— 按月省钱额排序。 |
| [`ram-iam-audit`](plugins/thrift/skills/ram-iam-audit/SKILL.md) | AWS IAM + 阿里云 RAM 最小权限审查 —— 通配 action、FullAccess 滥用、过期密钥、提权组合。 |

### `craft` — 交付物

| 技能 | 干什么 |
|------|--------|
| [`pr-describe`](plugins/craft/skills/pr-describe/SKILL.md) | 把 diff 变成清晰、reviewer 友好的 PR 描述 —— what/why/how、风险、测试、回滚、关注点。 |
| [`drawio-arch`](plugins/craft/skills/drawio-arch/SKILL.md) | 端到端用 draw.io 出图 —— 架构/流程/拓扑 —— CLI 渲染 PNG/SVG,带语义化样式体系。 |
| [`html-report`](plugins/craft/skills/html-report/SKILL.md) | 把长 markdown 报告渲染成精致的单文件 HTML —— 卡片、表格、可折叠区、筛选 chip。 |

### `practice` — 工程实践

| 技能 | 干什么 |
|------|--------|
| [`ops-session`](plugins/practice/skills/ops-session/SKILL.md) | 结构化运维会话协议 —— Plan→RootCause→Action→Verify→Learn,弱根因硬阻断写操作、结论必带证据。 |
| [`task-kickoff`](plugins/practice/skills/task-kickoff/SKILL.md) | 复杂长任务开场协议 —— plan/implement 分离、状态外化、人在环节点、两次失败止损。 |
| [`browser-verify`](plugins/practice/skills/browser-verify/SKILL.md) | 容器化真实浏览器 e2e 验证(CDP) —— 走点击流程、抓 console/network、关联后端日志,给过/挂结论。 |

_每个技能都厂商中立、不含密钥。_

## 加自己的技能

```bash
./scripts/new-skill.sh my-skill sentinel   # 生成合规的 SKILL.md 骨架
$EDITOR plugins/sentinel/skills/my-skill/SKILL.md
./scripts/install.sh                       # 重新加载
```

编写规范见 [`CLAUDE.md`](CLAUDE.md),CI 会强制校验。

## 为什么用市场,而不是散装技能

- **可移植** —— `marketplace add socake/skillforge` 在全新机器上零本地状态重建一切,不含任何绝对路径。
- **带版本 · 经校验** —— 每个插件语义化版本;[CI](.github/workflows/validate.yml) 在每次 push 校验每个技能的 frontmatter、命名和 manifest。
- **一条命令的生命周期** —— 安装 · 更新 · 卸载 · 启用 · 禁用,全走官方 `claude plugin` CLI。

设计与权衡见 [`docs/design.md`](docs/design.md)。

## 仓库布局

```
.claude-plugin/marketplace.json   市场入口(列出插件)
plugins/<plugin>/                 sentinel · thrift · craft · practice
  .claude-plugin/plugin.json      插件清单
  skills/<skill>/SKILL.md         一个技能(可选 references/、assets/)
scripts/                          install · uninstall · new-skill · validate
site/                             GitHub Pages 落地页
vendored/                         第三方技能(不是我的作品,不注册进市场)
.github/workflows/                validate.yml(CI) · pages.yml(部署)
CLAUDE.md                         编写指南
```

## 第三方(vendored)技能

[`vendored/`](vendored/) 放的是我为了跨机复用而携带的第三方 / 社区技能。它们**不是我的作品**,
也**不进市场** —— 只有 `plugins/` 是我写的。来源与署名见 [`vendored/README.md`](vendored/README.md)。

## 许可证

[MIT](LICENSE) © Wenzhuo Huang
