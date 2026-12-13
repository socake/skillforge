# Worked example: training-job detail in an operational console

> **Evaluation fixture.** This file demonstrates expected reasoning for skill tests. Do not load it during a live review, especially of the same product; it would bias findings.

This example is derived from four supplied screenshots of one job detail dialog. It illustrates the expected review reasoning, not a prescribed layout, a validated redesign or live functional evidence. Different captures may represent different points in the job lifecycle. Do not combine their values as if observed simultaneously.

## Evidence and intent

The screenshots show an oversized dialog with an overview, logs/events, same-name history, monitoring, and configuration/resources. The visible overview repeats status and metadata; the queued capture labels an interval as running and shows unavailable compute metrics. Configuration repeats several basic attributes and says that full submitted spec was not persisted. History contains only the current run in the shown sample. Logs/events presents a long vertical stage list with many unobserved states and actual events lower down. The screenshots do not establish the underlying metric contract, whether a queue reason is available, or how many historical runs typically exist.

The likely primary tasks are to determine current state, understand delays/failures, inspect allocated/requested resources and efficiency, and compare runs when records exist. Confirm this against actual product intent. Keep essential task identity, monitoring, configuration access, diagnostic evidence and history where useful.

## Root-cause findings and constraints

| Finding | Observed evidence and consequence | Recommended decision | Acceptance condition |
|---|---|---|---|
| Information architecture follows data categories rather than user tasks | Overview and configuration repeat attributes; an independent destination offers little new evidence in the sample | Merge basic attributes into a compact overview; preserve meaningful configuration access if full data is actually available | In a sparse spec case, user sees basic configuration in context and understands unavailable details; no duplicate empty destination; full config remains reachable when supported |
| Rigid container and weak hierarchy | A large modal surrounds a few rows or a single history item; the main diagnostic evidence is visually subordinate | Fit the shell to the task and representative data; group compact summaries and make actual events easy to reach | Compare sparse, normal and dense states at the same target viewport; useful information visible without avoidable scrolling; navigation stays usable |
| Ambiguous lifecycle/time semantics | The queued overview shows an interval labeled running; many stage entries lack observations | Check timestamp contract; distinguish queue, elapsed and running duration; prioritize observed events; expose unknowns | Queued and completed examples match actual intervals; no missing stage represented as failed, skipped or completed without evidence |
| Weak historical comparison | The shown history includes the current run only | Show the absence of prior runs honestly; keep a dedicated comparison workspace only if the actual task and volume warrant it | Zero/one/many-run states remain useful; current and prior runs are distinguished; historical comparison remains accessible when supported |

Provisional severity depends on confirmed task impact and data semantics. Do not assert these are verified backend defects or that every job has the same history. Review monitoring and logs through live evidence before concluding coverage.

## Compare real alternatives

- A: Compact overview with identity, state, core metadata and observed lifecycle/events; separate investigation and monitoring when content warrants them; history as contextual disclosure or a full comparison view based on verified usage.
- B: Dedicated job investigation page or wider drawer, if high-volume logs, full configuration, multiple-run comparison and sustained diagnostic work are common. Keep a compact preview for routine triage. This has more navigation cost but can support deep work.

For the observed sparse state A is the lower-friction provisional direction. If the actual workflows support prolonged investigations and rich data, B may be better. Do not force a fixed tab count or dialog size. Compare realistic states before choosing.

## What not to do

Do not add fabricated queue causes, charts, placeholder KPIs or false stage times to fill white space. Do not delete logs, monitoring or legitimate configuration/history just because one screenshot is sparse. Do not present a polished mockup as proof of working functionality. The original screenshots allow static review only; live acceptance is blocked until the actual states, contracts and interactions are examined.
