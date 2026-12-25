# skillforge

**English** | [中文](README.zh-CN.md)

> A portable **forge of Claude Code skills** — triage, cloud governance,
> engineering practice and deliverables, packaged as installable plugins.
> Install on any machine in one command, no clone required.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin%20marketplace-d97757)](https://code.claude.com/docs/en/plugin-marketplaces)
[![Validate](https://github.com/socake/skillforge/actions/workflows/validate.yml/badge.svg)](https://github.com/socake/skillforge/actions/workflows/validate.yml)

**21 skills · 5 plugins · 1 command to install.** 🌐 [Landing page](https://socake.github.io/skillforge/)

Skills are folders of instructions that Claude Code loads on demand to do
specialized tasks in a repeatable way. This repo packages mine as a proper
**plugin marketplace** so they're versioned, CI-validated, and portable across
machines — not a pile of symlinks tied to one laptop.

## Install

On any machine with [Claude Code](https://code.claude.com) installed — **no clone
needed**. Add the marketplace once, then install whichever plugin you want:

```bash
claude plugin marketplace add socake/skillforge

claude plugin install sentinel@skillforge   # K8s / EKS / ACK triage, incident RCA, Dockerfile audit
claude plugin install thrift@skillforge     # AWS cost scan, IAM / RAM least-privilege audit
claude plugin install craft@skillforge      # PRs, diagrams, HTML reports, atlases, knowledge maps, Feishu cards
claude plugin install practice@skillforge   # ops sessions, kickoff, plan execution, delegation, e2e
claude plugin install product@skillforge    # requirement review, product-design review
# restart Claude Code, then:  claude plugin list
```

Or from a local checkout (for development): `./scripts/install.sh`. Remove with
`./scripts/uninstall.sh`.

## Skills

### `sentinel` — triage & incident response

| Skill | What it does |
|-------|--------------|
| [`k8s-triage`](plugins/sentinel/skills/k8s-triage/SKILL.md) | Read-only, evidence-first triage of an unhealthy Kubernetes workload — fixed order, a named root cause, not a log dump. |
| [`eks-triage`](plugins/sentinel/skills/eks-triage/SKILL.md) | EKS-specific triage: nodegroup won't join, VPC CNI CrashLoop, IRSA/IAM gaps, Karpenter not scaling, subnet IP exhaustion. |
| [`ack-triage`](plugins/sentinel/skills/ack-triage/SKILL.md) | Aliyun ACK-specific triage: ECI image-pull timeouts, node pools, Terway CNI, CCM/SLB with no backends. |
| [`incident-rca`](plugins/sentinel/skills/incident-rca/SKILL.md) | Methodical root-cause analysis: timeline, change correlation, parallel hypotheses under evidence discipline, then a postmortem. |
| [`dockerfile-audit`](plugins/sentinel/skills/dockerfile-audit/SKILL.md) | Audit a Dockerfile across security, size, reproducibility and maintainability — severity-ranked issues with fixes. |

### `thrift` — cost & least privilege

| Skill | What it does |
|-------|--------------|
| [`aws-cost-scan`](plugins/thrift/skills/aws-cost-scan/SKILL.md) | Read-only sweep for AWS waste — idle load balancers, unattached EIPs, orphan snapshots, over-provisioned pools — ranked by monthly savings. |
| [`ram-iam-audit`](plugins/thrift/skills/ram-iam-audit/SKILL.md) | Least-privilege audit for AWS IAM + Aliyun RAM — wildcard actions, FullAccess sprawl, stale keys, privilege-escalation combos. |

### `craft` — deliverables

| Skill | What it does |
|-------|--------------|
| [`pr-describe`](plugins/craft/skills/pr-describe/SKILL.md) | Turn a diff into a clear, reviewer-friendly PR description — what/why/how, risks, testing, rollback, reviewer notes. |
| [`pr`](plugins/craft/skills/pr/SKILL.md) | Open the PR/MR end-to-end — detect GitLab vs GitHub, derive the body from the real diff, show the draft, then create it. |
| [`drawio-arch`](plugins/craft/skills/drawio-arch/SKILL.md) | End-to-end draw.io diagrams — architecture, flows, topology — rendered to PNG/SVG via the CLI, with a semantic style system. |
| [`html-report`](plugins/craft/skills/html-report/SKILL.md) | Render a long markdown report into a polished, self-contained HTML onepager — cards, tables, collapsible sections, filter chips. |
| [`visual-atlas`](plugins/craft/skills/visual-atlas/SKILL.md) | Turn long design or operations docs into one scannable HTML atlas — 16 diagram types, index, search, deep links, light/dark. |
| [`knowledge-map`](plugins/craft/skills/knowledge-map/SKILL.md) | Turn notes into an offline, interactive mind map with expandable branches, linked explanations, topic views and editable JSON. Requires Node.js 20+ to build. |
| [`feishu-bot-card`](plugins/craft/skills/feishu-bot-card/SKILL.md) | Send Feishu interactive cards from a bot (alerts, progress and execution boards) and debug cards that render blank. |

### `practice` — engineering practice

| Skill | What it does |
|-------|--------------|
| [`ops-session`](plugins/practice/skills/ops-session/SKILL.md) | A structured operational-session protocol — Plan→RootCause→Action→Verify→Learn; weak root causes hard-block writes, conclusions cite evidence. |
| [`task-kickoff`](plugins/practice/skills/task-kickoff/SKILL.md) | An opening protocol for complex, long tasks — plan/implement split, externalized state, HITL gates, stop-loss after two failures. |
| [`browser-verify`](plugins/practice/skills/browser-verify/SKILL.md) | Verify real browser flows locally or over CDP. Compare UI and API values, review 4K visual diffs, correlate logs and run CI suites. [Demo](plugins/practice/skills/browser-verify/README.md) |
| [`plan-exec`](plugins/practice/skills/plan-exec/SKILL.md) | Execute an approved plan in file clusters — review each diff by risk tier, keep progress in a ledger so context loss is recoverable. |
| [`smart-delegation`](plugins/practice/skills/smart-delegation/SKILL.md) | Decide what to delegate to a cheaper worker, write the task contract, budget retries, and enforce structured acceptance. |

### `product` — product judgment

| Skill | What it does |
|-------|--------------|
| [`product-review`](plugins/product/skills/product-review/SKILL.md) | Turn a messy requirement or PRD into a one-page build / no-build / change call, then the reasoning. |
| [`product-design-review`](plugins/product/skills/product-design-review/SKILL.md) | Systemic product/UX review of an existing interface — value, information architecture, data presentation, craft — with coherent alternatives. |

_Every skill is vendor-neutral and secret-free._

## Add your own skill

```bash
./scripts/new-skill.sh my-skill sentinel   # scaffolds a spec-compliant SKILL.md
$EDITOR plugins/sentinel/skills/my-skill/SKILL.md
./scripts/install.sh                       # reload
```

Authoring conventions live in [`CLAUDE.md`](CLAUDE.md); CI enforces them.

## Why a marketplace (not symlinks)?

- **Portable** — `marketplace add socake/skillforge` works on a fresh box with
  zero local state. No absolute paths baked in.
- **Versioned & validated** — plugins carry semver; [CI](.github/workflows/validate.yml)
  checks every `SKILL.md`'s frontmatter, naming, and manifest consistency on each push.
- **One-command lifecycle** — install / update / uninstall / enable / disable via
  the official `claude plugin` CLI.

Design notes and trade-offs: [`docs/design.md`](docs/design.md). Diagrams: [`docs/diagrams/`](docs/diagrams/).

## Repository layout

```
.claude-plugin/marketplace.json   marketplace entry (lists plugins)
plugins/<plugin>/                 sentinel · thrift · craft · practice · product
  .claude-plugin/plugin.json      plugin manifest
  skills/<skill>/SKILL.md         a skill (+ optional references/, assets/)
scripts/                          install · uninstall · new-skill · validate
site/                             GitHub Pages landing page
vendored/                         third-party skills (NOT my work; unregistered)
.github/workflows/                validate.yml (CI) · pages.yml (deploy)
CLAUDE.md                         authoring guide
```

## Vendored (third-party) skills

[`vendored/`](vendored/) holds third-party / community skills I carry for cross-machine reuse.
They are **not my work** and **not part of the marketplace** — only `plugins/` is mine. See [`vendored/README.md`](vendored/README.md) for origins and attribution.

## License

[MIT](LICENSE) © Wenzhuo Huang
