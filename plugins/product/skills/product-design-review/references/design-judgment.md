# Visual judgment and design quality floor

## Review the design, not only the components

For an existing UI, open the full target-viewport image before reading automated detector results or inspecting small details. Look at it at normal scale; then zoom in to check craft. Describe the first focal point, dominant visual mass, actual scan path and how these match the user's top task. If the first impression is poor, explain the concrete relationships responsible: an oversized modal around sparse data, unbalanced columns, dispersed labels, competing headings, redundant containers, ambiguous grouping or incoherent controls. Do not replace judgment with adjectives such as "modern", "premium" or "clean".

### Three viewing passes

1. **Composition:** viewport proportion, visual gravity, coherent alignment, useful versus idle space, scan path, prominent information and actions. Inspect navigation, shell and content together. Do not mistake filling space for good design.
2. **Hierarchy and structure:** group things by meaning and task; examine what is emphasized, repeated, hidden, fragmented or missing. Compare alternate structures when the current one is wrong. Choose the appropriate component from [presentation.md](presentation.md) and decide its actual placement/relationship to neighbors.
3. **Craft and interaction:** typography, labels, numeric alignment, spacing rhythm, controls, contrast, color semantics, focus, overflow, responsiveness, selected/disabled/loading/error states. Check the system as a whole, not isolated samples.

## Quality floor (observable, context-sensitive)

| Check | What good looks like | How to verify |
|---|---|---|
| Visual hierarchy | Main task and its primary evidence dominate; metadata and secondary actions are subordinate | Inspect first viewport; identify what the eye is drawn to and compare with brief |
| Composition | Container scale suits its job and data; blank space supports grouping; no unnecessary oversized blank panel | Compare representative sparse/normal/dense states at target viewport; inspect scrolling and shell stability |
| Alignment and rhythm | Shared edges, baselines and consistent spacing across comparable regions; semantic grouping is clear | Inspect screenshots and computed layout where available; compare repeated elements |
| Type and density | Readable text, few meaningful levels, aligned comparable numbers, useful data visible without avoidable scrolling | Compare against established screens and supported viewport; check zoom, long labels and dense data |
| Visual language | Existing tokens/components used consistently when sound; limited, purposeful emphasis; no accidental style islands | Inspect neighbors, shared components, actual styles and selected/error states |
| Accessibility | Keyboard-operable interactions; visible focus; readable contrast; status not encoded by color alone | Exercise keyboard and focus; measure contrast where tools exist; do not claim WCAG compliance from a screenshot |
| Surface mechanics | No clipped controls, overlapping content, accidental horizontal scroll, dead or misleading affordances | Inspect viewport and interaction; test smaller supported viewport and content overflow |
| Container stability | A dialog, drawer or panel keeps the same size across tabs, states and data volumes; content scrolls inside instead of resizing the shell | Switch every affected tab/state at one viewport and compare container bounds; per-view sizing that makes the shell jump is a regression |
| Restraint | Cards, pills, borders, dividers, shadows, icons and charts each perform a job | Challenge repeated treatments; remove only if meaning and discovery survive |

A quality floor is not a mandate for identical styling. In an operations surface, favor efficient scanning, precise labels, stable dense tables and deliberate empty states; in reading surfaces, favor readable line length and hierarchy; in expressive surfaces, honor the user's visual intent. Never import marketing hero patterns into a console by default. Never enforce universal font sizes, row counts, whitespace percentages, palette counts or arbitrary visual scores. Existing conventions can be challenged when evidence shows they harm the task.

## Reference calibration

Use the best comparable screens from the same product first, especially user-approved examples and existing component patterns. If the design brief provides references, extract their principles (hierarchy, density, grouping, interaction, not exact appearance). A well-matched external reference can inform a decision when accessible and requested/allowed, but is not mandatory; do not invent a reference, claim you visited it, imitate proprietary branding, or substitute inspiration for usability evidence. If no reference is available, judge against the brief and the quality floor and label subjective preferences as such.

## Structural alternatives

For substantial redesign, compare current structure with at least two materially distinct feasible approaches. For each: primary user task, content layout and priority, state behavior, path to key actions, actual data/limitations, tradeoff and protected capabilities. Use a concise annotated wireframe/relative layout when helpful; keep realistic proportions, text scale, density and representative data. Do not present color-only alternatives or add fictitious metrics. Select a single recommended direction. Do not require image generation or a working prototype for a small change; if a real prototype is used, inspect it and distinguish it from production evidence.

## Anti-patterns to challenge, not mechanically ban

One field per card, one API per tab, huge modal with tiny content, endlessly nested containers, raw technical stages as the main UI, unearned charts, repeated labels/actions, oversized headings, tiny low-contrast text, arbitrary badges, excessive decorative accents, deceptive empty/success states. Explain the specific cost and what to retain. Do not fix whitespace by adding filler, or fix density by sacrificing readability.

Immediately before a UI edit, revisit the selected direction and this floor. After the edit, inspect the integrated screen and affected states before declaring improvement.
