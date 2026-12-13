# Product reasoning and review order

## Design contract

For the target surface, answer: who is using it, what triggers entry, what question must be answered, what evidence is necessary, what decision/action follows, and what must remain available? A monitoring or reference page can be valuable without an immediate action. Classify the surface as operate, learn/read, persuade or experience; apply standards appropriate to that surface, not to the product's brand alone. A frequent-use operations console and a marketing landing page have different needs.

Read explicit requirements and existing project conventions before deriving assumptions. Record data availability and source semantics; verify critical fields when code/API access permits. Do not assume the user's complaint is the complete specification or the whole problem. Separate explicit constraints from inherited implementation, and propose changes to constraints only with reasons.

## Six dimensions (dependency order)

| Dimension | Evidence and decision questions | Recurring defects |
|---|---|---|
| Product value | What real task does this feature serve? What is the consequence if it is removed or combined? Is the workflow complete? | Feature exists because an API exists; useless destination; dead end |
| Information architecture | Which information belongs together? Which destination supports an independent task? How does a user navigate without losing context? | Backend-shaped tabs; redundant cards; fragmented detail; repeated routes |
| Information presentation | Which form helps users compare, diagnose, scan, retrieve or act? Does it match the volume and relationship of the data? | Metric-per-card; detail lists without grouping; unhelpful chart; empty rigid shell |
| Interaction | Can a user find, execute, understand and recover from actions? Are feedback and navigation clear? | Ambiguous control, lost filter context, inaccessible actions, silent failure |
| Visual craft | Does the first visual impression reflect priorities? Are scale, alignment, grouping, type, contrast and rhythm deliberate? | Oversized shell, competing accents, excessive UI chrome, random spacing, lack of density/clarity |
| Functional integrity | Do state labels, timings, units, aggregation, permissions and outcomes match reality? | Missing=0, misleading durations, inaccurate totals, ghost actions |

Functional integrity is cross-cutting: a misleading value or broken core flow blocks acceptance even if discovered late. Review high-level design before proposing styling fixes. Use the visual inspection rules in [design-judgment.md](design-judgment.md) and data guidance in [presentation.md](presentation.md).

## Map user questions to surfaces

For each important screen or destination, trace `entry intent -> question -> necessary evidence -> decision/action -> feedback/next step`. Use a compact table for complex products. Identify unique value, duplicated context, data dependencies and independent work. Retain persistent identity/status in headers when it prevents confusion; do not mechanically deduplicate every repeated fact.

Challenge an independent tab/page if it duplicates another destination, contains only incidental metadata, or lacks the data required for its promised purpose. Consider grouping, inline details, progressive disclosure, a separate work view, or deferring a feature until data exists. A low-record-count tab can be justified for a substantial task when populated; evaluate representative data, not one empty snapshot. Preserve discovery of rare but necessary workflows and stable navigation where users benefit.

## Repetition audit

For every fact that appears more than once (identity, status, timestamps, resources, actions), name its primary home. A second appearance is justified only when it prevents context loss in a different state (sticky header, cross-scroll comparison) or serves a different task. Same fact, same state, same task means redundant; merge it. Do not deduplicate identity or status that users need while scrolled away, and do not preserve echoes merely because they already exist. In the report, list repeated facts as keep, merge or remove, with the reason.

## From symptoms to root causes

Look for patterns across comparable components and screens: backend schema dictating layout; rigid containers disconnected from data; inconsistent task/state models; no visual hierarchy; unnecessary decomposition; different components implementing the same semantics; lack of feedback. For a systemic finding, show multiple instances or a verified shared cause. If only one instance is seen, label wider reach as a hypothesis and check a sample rather than inventing prevalence.

Select a coherent remedy at the lowest level that resolves the actual cause. Changing a shared layout primitive may fix multiple symptoms; redesigning every screen is not always warranted. Document what remains unchanged, and surface high-impact dependencies instead of assuming the frontend can solve every issue.
