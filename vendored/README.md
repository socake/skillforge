# Vendored skills (third-party)

> **Not my work.** This directory collects useful **third-party / community** Claude Code
> skills, copied in verbatim for personal cross-machine reuse. They are **not** authored by me
> and are **deliberately kept out of the marketplace** (`.claude-plugin/marketplace.json`) —
> the `plugins/` toolkits are my own work; this folder is not.

## Why it exists

skillforge has two jobs: a curated portfolio of skills I wrote (`plugins/`), and a portable
kit I can pull onto any machine. This folder serves only the second job, for skills I didn't
write but want to carry around. Keeping them here — separate, labelled, and unregistered —
keeps the portfolio honest.

## Contents

| Skill | Source / origin | What it does |
|-------|-----------------|--------------|
| `stitch-design-taste` | Third-party community skill (installed via `npx skills`); targets [Google Stitch](https://labs.google/stitch) | Generates an agent-friendly `DESIGN.md` encoding a premium, anti-generic design system. |
| `grilling` | [mattpocock/skills](https://github.com/mattpocock/skills) · MIT © Matt Pocock | Walks a design tree in rounds: asks the whole frontier of questions, each with a recommended answer, and looks facts up itself. Auto-triggers. |
| `tdd` | [mattpocock/skills](https://github.com/mattpocock/skills) · MIT © Matt Pocock | Red-green-refactor doctrine: seams, anti-patterns (implementation-coupled, tautological, mock drift, horizontal slicing), and loop rules. Ships `tests.md` + `mocking.md`. Auto-triggers. |
| `retro` | [mattpocock/skills](https://github.com/mattpocock/skills) · MIT © Matt Pocock | Session retrospective that proposes environment improvements (navigation, checks, standards, tool economy) instead of personal feedback. Explicit-only. |
| `writing-for-agents` | [mattpocock/skills](https://github.com/mattpocock/skills) · MIT © Matt Pocock | Reference for writing anything an agent consumes — skills, `AGENTS.md`, pointer docs: context load vs cognitive load, information hierarchy, completion criteria. Dependency of `retro`. |
| `correct` | [cursor/plugins/pstack](https://github.com/cursor/plugins/tree/main/pstack) · MIT © Lauren Tan | Turns repeated agent mistakes into impossible-to-repeat ones: architecture first, then types, lint, tests, docs last; each check must fail on a real past mistake. Explicit-only. |

## Licenses

- `LICENSE-mattpocock-skills` — MIT, © 2026 Matt Pocock, covering `grilling`, `tdd`, `retro`, `writing-for-agents`.
- `LICENSE-pstack` — MIT, © 2026 Lauren Tan, covering `correct`.

These copies are verbatim upstream snapshots. Local adaptations (for example a Codex
`agents/openai.yaml` declaring explicit-only invocation) belong in the installed copy,
not here.

## Using these

These are **not** installed by `claude plugin install sentinel@skillforge` (they aren't part
of any plugin). To use one, copy the folder into a project's `.claude/skills/` or your
`~/.claude/skills/`:

```bash
cp -r vendored/stitch-design-taste ~/.claude/skills/
```

If a skill here is available upstream via `npx skills`, prefer installing it from source so you
get updates and proper attribution.
