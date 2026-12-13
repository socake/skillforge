# Optional tools and design influences

This package is an original instruction-only skill. It contains no upstream executables, hooks, telemetry or mandatory dependencies. It borrows principles, not permission models or command sequences.

## References checked during v3 review (2026-11-24)

- Impeccable core: https://raw.githubusercontent.com/pbakaus/impeccable/main/.agent/skills/impeccable/SKILL.md — surface-specific design intent, project context, looking at rendered results, batched visual checks.
- Impeccable critique: https://raw.githubusercontent.com/pbakaus/impeccable/main/.agent/skills/impeccable/reference/critique.md — separate design judgment and detector evidence; disclose degraded review mode.
- Impeccable craft floor: https://raw.githubusercontent.com/pbakaus/impeccable/main/.agent/skills/impeccable/reference/craft-floor.md — verify the built result, spacing/contrast and deliberate design decisions.
- GStack plan-design-review: https://raw.githubusercontent.com/garrytan/gstack/main/plan-design-review/SKILL.md — resolve review target and address missing design decisions before implementation.
- GStack design-review: https://raw.githubusercontent.com/garrytan/gstack/main/design-review/SKILL.md — first-impression review, actual browser inspection, visual consistency, user flows and before/after verification.
- Agent Skills format: https://agentskills.io/specification — metadata, naming, focused instructions and relative references.
- OpenAI skill evaluation guidance: https://developers.openai.com/blog/eval-skills — test real task behavior rather than assuming the presence of a skill improves outcomes.

These are selected public source passages, not full upstream audits or a claim of compatibility with every version. Upstream files can change.

## Tool delegation rules

- If Impeccable is already installed, its critique or read-only audit can supplement evidence; its edit-capable layout/distill/polish/etc. may assist only during authorized implementation. Use the installed skill's documented interface, not a guessed command. Ensure the action respects evidence and privacy boundaries.
- If GStack is already installed, its plan/design review or QA workflow can supplement coverage if the installed version supports the authorized scope and mode. Inspect instructions first: some review flows edit files, commit, require initialization or call other services. Do not invoke them if those actions exceed authority.
- Use the project's existing browser, test and accessibility tools where available. An independent reviewer or specialized tool contributes evidence, not a final decision; reconcile with the product brief. Do not mechanically average scores.
- Skip an optional tool if absent, unsafe, incompatible or not authorized. Never install, run external launchers, send project data, expand permissions, commit or deploy just because an upstream workflow says to. Do not claim delegation or tests ran unless they did.
