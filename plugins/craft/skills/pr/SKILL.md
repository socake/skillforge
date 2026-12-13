---
name: pr
description: Use when opening a PR/MR for the current branch — detects GitLab vs GitHub, derives the title and body from the real diff with a per-type template (fix/feat/refactor/perf/chore/docs/test), shows the draft and waits for approval, then creates it. Never claims what was not verified.
---

# pr

## When to use

- Opening a PR or MR for the current branch, or rewriting an existing description.
- The diff is ready and verified; the missing piece is the writeup.
- Not before the work is pushed — or when the user wants to review the draft first, in which case stop after showing it.

Turn the current branch into a review request whose description a reviewer can act on
without reading the diff first. The body is **derived from the diff and from what was
actually verified**, never from the branch name or from what the change was supposed to do.

Order is fixed: gather facts → pick type → draft → **show the user and wait** → commit/push
→ create → report the URL. Never create the PR/MR before the user has approved the text.

## 1. Detect the forge

```bash
git remote get-url origin
```

- host contains `gitlab` → GitLab MR via REST API (no `glab` on these boxes)
- host contains `github` → GitHub PR; prefer `gh pr create` if `gh` exists, else REST API

Credentials live in `~/.config/credentials.env` (`GITLAB_HOST`, `GITLAB_USER`, `GITLAB_PAT`).
Load with `set -a; . ~/.config/credentials.env; set +a` — never echo the token, never paste
it into a URL that gets logged. Pass it as a `PRIVATE-TOKEN:` header.

Resolve the project id from the remote path, don't hardcode it:

```bash
P=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=''))" "<group/sub/repo>")
curl -s -H "PRIVATE-TOKEN: $GITLAB_PAT" "https://$GITLAB_HOST/api/v4/projects/$P"
```

Target branch = the repo's `default_branch` from that response unless the user says otherwise.

## 2. Gather facts before writing a word

```bash
git log --oneline origin/<default>..HEAD
git diff origin/<default>...HEAD --stat
git diff origin/<default>...HEAD          # read it; the body must match the code
```

**Read the CI config before claiming anything passes** — `.gitlab-ci.yml`,
`.github/workflows/`, `.pre-commit-config.yaml`, `Makefile`. Run the pipeline's own
commands, verbatim, and honour its pinned versions and runtime:

- A pinned linter (`RUFF_VERSION: "0.15.11"`) must be installed at that exact version.
  A newer one can format differently and turn CI red after a locally-green check.
- Lint usually runs over the whole tree (`ruff check .`), not just your diff.
- The CI interpreter may differ from the local one (here: py3.10 vs local 3.12). Check
  your new code for constructs newer than the target, and lint with the target version.
- CI installs only `requirements.txt` (+ test runner). A new third-party import that
  works locally will fail there.
- On a slow/blocked network use the mirror the CI config already specifies
  (`PIP_INDEX_URL`) rather than fighting the default index.
- Jobs for parts you didn't touch (frontend, docs) still run; confirm your change
  can't affect them instead of assuming.

Also collect, because the template needs them:
- the test command actually run and its **real** output counts
- linter/formatter results, produced by the pipeline's own commands and versions
- any real-world incident, ticket, or user report that motivated the change
- what you deliberately did **not** fix, and why

If a section would be guesswork, leave it out rather than inventing it. A wrong "已验证"
is worse than a missing one.

## 3. Title

`<type>(<scope>): <一句话说清做了什么>`

- `type`: fix / feat / refactor / perf / chore / docs / test / build / ci
- `scope`: the subsystem, from the paths that changed (`image-build`, `storage`, `frontend`)
- Chinese summary, imperative, no trailing period. Keep the whole line under ~72 chars.
- Say the outcome, not the mechanism: "提前拦截 rootless pod 读不到的构建" beats "加一个校验函数".

## 4. Body — per-type templates

Markdown, `##` headings, Chinese prose. Concrete numbers and paths everywhere. Skip any
section that would be empty; never keep a heading with filler under it.

### fix

```markdown
## 问题
<症状 + 谁受影响 + 怎么触发>。根因是 <mechanism>:
1. <失败模式 1: 精确到身份/权限/时序,带真实错误串和 HTTP 码>
2. <失败模式 2>

真实个案: <用户/构建 id/耗时/日志片段>;<证明机制成立的实验>。

## 改动
`<file>` <新增/改了什么>(<关键约束,如"只看 other 位、跳过 symlink、扫描上限 2 万条">):
- `<函数/入口 1>`: <行为变化,以及为什么在这一层拦>
- `<函数/入口 2>`: <同上>

## 测试
- `<test file>` +N(<覆盖了什么分支>)
- <真实跑出来的数字> passed;<linter> 干净
- <真机/端到端验证,写清身份和前提条件>

## 备注
更彻底的根治(本 MR 未做): <方案> —— <代价>。
本 MR 取 <取舍,如"最小侵入 + 快速止损 + 给用户可执行的修复命令">。
```

### feat

```markdown
## 背景
<为什么现在要做;之前用户只能怎么办>

## 方案
<一段话讲清设计和为什么这样选;替代方案为什么没选>

## 改动
`<file>`: <职责>
- <入口/API/配置项>: <行为>

## 兼容性
<老数据/老客户端/默认值;是否需要迁移或配置变更;不动会怎样>

## 测试
- <单测/端到端,真实数字>

## 备注
<后续计划、已知限制、故意不做的部分>
```

### refactor

```markdown
## 动机
<原结构的什么问题在真实地拖慢/坑人,举具体例子>

## 改动
<新结构一句话> —— <各文件职责>
- 删除: <死代码/重复实现>
- 移动/重命名: <前 → 后,为什么>

## 行为不变的依据
<等价性怎么保证:同一套测试、before/after 对照、覆盖了哪些分支>
<如果有故意的行为变化,单独列出来,别藏在"重构"里>

## 测试
- <真实数字>;<linter>
```

### perf

```markdown
## 问题
<慢在哪,怎么量出来的,基线数字>

## 改动
<优化点及原理>

## 效果
| 场景 | 改前 | 改后 |
|---|---|---|
| <case> | <数字> | <数字> |
<测量方法和环境,别只给倍数>

## 风险
<牺牲了什么:内存、精度、可读性、缓存一致性>

## 测试
- <真实数字>
```

### chore / build / ci / docs / test

```markdown
## 改动
<做了什么,为什么现在做>

## 影响
<对开发/CI/部署的影响;有没有需要别人跟着做的动作>

## 测试
- <验证方式,哪怕只是"CI 绿"也要写清是哪条流水线>
```

## 5. Confirm with the user — mandatory

Show the exact title, target branch, and the full rendered body. Ask whether to proceed.
Do not create the MR/PR in the same turn as first showing the text.

## 6. Commit and push

Only commit if there are uncommitted changes, and only what belongs to this change —
stage specific paths, never `git add .`. Flag anything that looks like a secret before
staging it. Commit message = the PR title, plus a short body if the change needs it.

```bash
git push -u origin HEAD
```

Never force-push a branch that may already be under review.

## 7. Create

GitLab:

```bash
curl -s -X POST -H "PRIVATE-TOKEN: $GITLAB_PAT" \
  -H "Content-Type: application/json" \
  "https://$GITLAB_HOST/api/v4/projects/$P/merge_requests" \
  --data @- <<'JSON'
{"source_branch":"...","target_branch":"...","title":"...","description":"...",
 "remove_source_branch":true,"squash":false}
JSON
```

Build the JSON with `json.dumps` (or a heredoc'd file), never by string-concatenating a
body that contains backticks, quotes, and newlines.

GitHub: `gh pr create --title ... --body-file ...`, else `POST /repos/{o}/{r}/pulls`.

Report the returned `web_url` / `html_url`. If creation fails, show the API error verbatim —
a 409 usually means an MR for this branch already exists, in which case offer to update
that one (`PUT .../merge_requests/{iid}`) instead of creating a duplicate.

## Rules

- The body describes what the diff does. If you can't point at the code for a claim, cut it.
- Test numbers are copied from real output. Never write "全部通过" without having run it.
- Say what you didn't do. The 备注 section is where a reviewer's "but what about…" gets
  answered before they ask.
- No "Generated with Claude Code" footers, no emoji, no marketing adjectives.
- Match the repo's existing MR/PR style if `git log` shows a clear convention.
