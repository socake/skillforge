# Diagrams

Visual notes that explain how the skill library fits together. Each diagram ships
with its source specification so it can be regenerated instead of hand-edited.

| Diagram | What it shows | Source |
|---------|---------------|--------|
| [`skill-intent-flow.html`](skill-intent-flow.html) | The intent flow through the six external skills installed on 2026-12-13: `in-your-own-words` → `grilling` → `tdd` → `retro` → `correct`, with `writing-for-agents` as the cross-cutting reference. Marks which skills trigger automatically and which require an explicit `/name` call. | [`skill-intent-flow.json`](skill-intent-flow.json) |

Open the HTML directly in a browser. It carries its own light/dark switch, legend,
focus and trace views, and PNG/SVG export; [`skill-intent-flow-light.png`](skill-intent-flow-light.png)
is a 2048×1320 static capture for places that can't render HTML.

## Regenerating

The diagrams are authored as Archify workflow specifications. After editing the
JSON, regenerate and re-check:

```bash
node <archify>/bin/archify.mjs validate workflow skill-intent-flow.json --quality showcase --json
node <archify>/bin/archify.mjs deliver  workflow skill-intent-flow.json skill-intent-flow.html --quality showcase --json
```

Keep the `.json` and `.html` in sync in the same commit; the HTML embeds its own
copy of the specification, so a stale HTML is worse than no HTML.
