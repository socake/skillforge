# Information presentation and data semantics

## Choose an encoding for a question, not a component for a field

| User need | Usually appropriate | Failure mode to challenge |
|---|---|---|
| Identify an entity and its state | Compact identity, state, essential context | Repeating every metadata item in multiple badges and cards |
| Read a handful of attributes | Aligned key-value group, inline metadata, structured detail | A destination or large card per field |
| Compare many records | Table with meaningful aligned columns, sorting/filtering when useful | Oversized repeated cards; inconsistent units or precision |
| Compare quantities or composition | Common-scale bars, ordered table, justified stacked bar | Decorative charts or misleading scales; unclear denominator |
| Understand temporal change | Time series with timestamps, units and meaningful gaps | Treating missing samples as zero or connecting unknown intervals as fact |
| Understand lifecycle | Compact current-stage/observed milestone summary; detailed events separately | Full technical taxonomy with many unobserved steps dominating the screen |
| Diagnose an anomaly | Prioritized observed evidence, relevant metrics and searchable event/log records | Unsupported causal diagnosis; primary evidence hidden below generic summaries |
| Inspect extensive configuration | Grouped fields, sections or expandable raw config if available | Thin configuration tab with duplicated fields or invented spec |
| Inspect history | Compact history for a few runs; comparison table/workspace if enough records and a real comparison task | Current record presented as useful history; oversized single-record view |
| Understand no data | Explicit, compact state, reason and recovery path if known | Blank panel; fake metric; generic button with no real target |

Evaluate tradeoffs: comparison vs retrieval, data volume, task frequency, complexity, viewport, accuracy and accessibility. These are defaults, not mandatory component mappings. Charts and visual summaries must add analytical value. Do not invent values or add mock controls just to make a screen appear complete.

## Data-semantic contract

For consequential information, inspect the contract or available evidence and record its source, unit, denominator, aggregation, time window, freshness, entity scope, and state semantics as applicable. Review labels and transformations together.

- Distinguish requested, assigned, allocated, occupied and actually consumed resources. A quota is not usage. Do not relabel one measure as another to simplify UI.
- Distinguish elapsed, queued, provisioning and running time. Do not calculate stage duration from timestamps belonging to different events or runs. Preserve timestamp precision and time zone when relevant.
- Distinguish zero (observed), not collected, missing, loading, stale, unavailable, failed collection, permission-denied, and not applicable. Display the distinctions needed to avoid misleading decisions. Do not conflate unknown and normal.
- Separate observed facts, inferences and unknowns. A plausible cause is not a diagnosed cause. For an unobserved lifecycle stage, do not assert that it happened, failed or was skipped without evidence.
- Expose relevant coverage, provenance and limitations near the affected result without letting secondary collection details dominate the user's primary task. Preserve legitimate access to raw evidence where available. Never present a prototype or fixture as live data.

## Adapting to actual volume

Test zero, one, ordinary and high record counts when relevant. The same structure should adapt without creating empty fixed-height panels, unpredictable jumps, lost navigation or excessive scrolling. Select the right shell (inline detail, popover, drawer, dialog or dedicated page) by the task, depth and data volume. Preserve stable context where switching states or tabs. Use an explicit empty state for legitimate absent data; collapse secondary details when helpful, but keep important limitations and required actions visible. Do not equate a full viewport with a good viewport.

For desktop operations interfaces, prioritize actual target size, scanning and comparison. Inspect full content plus a normal-scale viewport. Verify long names, numbers, units, truncation, hover/focus detail, zoom, sorting, filters, overflow, pagination and scroll restoration when applicable. On smaller supported screens adapt the reading order rather than shrinking text until it is unreadable. Validate access to essential actions across states.
