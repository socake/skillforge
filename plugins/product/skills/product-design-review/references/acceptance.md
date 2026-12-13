# Prioritization, acceptance and review report

## Severity: impact, not aesthetic disgust

| Level | Criterion | Examples |
|---|---|---|
| P0 | A confirmed critical workflow or safety/data-integrity failure with severe consequence | Irreversible action targets wrong object; critical status materially misleads an operator into a dangerous decision |
| P1 | Important user goal blocked or substantially impaired; verified systemic defect; material incorrectness | Key diagnosis inaccessible, repeated architecture hides necessary evidence, important wrong duration semantics |
| P2 | Meaningful but non-blocking friction or localized inconsistency | Avoidable clicks, difficult comparison, localized overflow with working alternative |
| P3 | Small craft issue with limited task impact | Minor alignment or inconsistent spacing |

Prioritize by task importance, frequency, affected scope, consequence and confidence. Do not classify every unattractive detail as P1. Separate **issue severity** from **evidence coverage**: an untested critical workflow blocks full acceptance, but is not automatically a confirmed defect. Distinguish verified issue, supported concern, hypothesis and blocked check. Escalate safety/permission concerns immediately; do not test destructive production paths.

## Findings

For each material root cause, provide:

- Stable ID and severity; route/component/state(s); evidence type and confidence.
- Actual observation (screenshot, interaction trace, data/contract or source reference); clearly label inference.
- User goal and concrete consequence; why this is a problem, not just a style preference.
- Root cause and reach (confirmed or hypothesized); list representative symptoms without duplicating findings.
- Recommended structural or local change, protected capabilities and dependencies.
- Observable acceptance condition: given context/state, when user acts or reads, then expected result. Include what should remain unchanged. Avoid vague criteria like "make beautiful", "more modern", or "score 9/10".

Example: Given a queued task with a known enqueue timestamp and no start timestamp, the summary identifies the correct elapsed interval, never labels it training runtime, and exposes the real queue evidence or explicitly states that a reason is unavailable. Verify against the data contract and rendered state. Do not invent a queue reason to pass.

## Pre-edit decision record

Freeze the scope, protected requirements, selected design, agreed constraints, baseline evidence, finding IDs, relevant scenarios and acceptance conditions before implementation. A new issue can be added during retest, but do not rewrite existing criteria to match what happened to be implemented. Record any user-approved change of scope or exception separately. A proposed backend change is not a completed frontend fix.

## Verification result per condition

- **PASS:** expected behavior observed with appropriate evidence for that condition.
- **FAIL:** observed behavior contradicts the condition.
- **BLOCKED:** missing capability, data, access or safe test environment prevents verification.
- **NOT TESTED:** in-scope condition was not exercised; disclose why.
- **N/A:** demonstrably irrelevant to this scope, with rationale.
- **ACCEPTED EXCEPTION:** user explicitly accepted a known issue or agreed limitation; retain evidence and risk.

A code-only check can pass a source-level criterion, not a rendered or end-to-end criterion. Screenshots can pass visible layout criteria, not prove interactions, backend integrity or every viewport. The successful completion of an edit command is never evidence of improvement.

## Product acceptance gates

| Gate | Required evidence for a full pass within scope |
|---|---|
| G1 Purpose and structure | Primary task is clearly supported; independent destinations have distinct value; every fact repeated within one state has a stated role; no confirmed material redundancy or empty shell impeding work |
| G2 Truthful information | Relevant status, unit, time, coverage and data semantics agree with available evidence; limitations and unknowns are distinguishable |
| G3 Functional completion | Representative primary workflow and critical alternative/error states actually exercised; required controls and permissions intact |
| G4 Design craft | Actual target viewport inspected; visual hierarchy, density, container proportions, alignment, readability and applicable accessibility checks meet the brief and quality floor; container bounds stay stable when switching affected tabs/states |
| G5 Regression | Relevant changed/shared surfaces checked; comparable before/after evidence for improvements; project tests exercised where applicable; no known material regressions |
| G6 Ownership | No unaccepted P0/P1, no unresolved critical evidence gap, no silent reduction of requirements or unauthorized changes |

Mark each applicable gate PASS/FAIL/BLOCKED/NOT TESTED/N/A/ACCEPTED EXCEPTION with evidence. Do not count N/A as a passed test. For a plan, these become explicit future acceptance conditions, not a shipped-product pass. For review-only work, report actual current evidence and findings, not the verification of proposed fixes.

## Overall verdict

- **PASS (within named scope):** all critical applicable gates evidenced, no unaccepted P0/P1 and no known material regression. State noncritical limitations.
- **CONDITIONAL:** only explicitly accepted exceptions or noncritical verification gaps remain; name conditions and never equate this with unconditional release approval.
- **FAIL:** observed material failure, especially an unaccepted P0/P1 or material regression.
- **BLOCKED / INSUFFICIENT EVIDENCE:** no known material failure establishing FAIL, but a critical gate cannot be verified. If both known failure and missing evidence exist, use FAIL and list blocked gates separately.

## User-facing report

1. Verdict and scope, including evidence mode (live, static-only, plan) and independence (independent or self-review).
2. Top root causes and evidence, ordered by impact. Provide specific design decisions rather than generic advice; for extensive reviews attach/group detailed instances.
3. Recommended target design or verified changes; what stays, merges, moves, is disclosed, removed or added; rationale and dependencies. Include the realistic layout when needed.
4. Acceptance/coverage: key scenario results, before/after evidence and checks. Identify unresolved items and related surfaces not verified.
5. Only decisions the user genuinely needs to make. Do not ask them to approve routine visual minutiae or re-review every finding. Never say all issues are fixed if the evidence does not support it.
