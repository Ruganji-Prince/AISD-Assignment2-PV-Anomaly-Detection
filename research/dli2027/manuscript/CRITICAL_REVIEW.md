# Critical peer-review assessment

Three independent review perspectives simulated for internal author review. These assessments are prospective editorial judgments, not external peer reviews.

## Reviewer 1 — ML methodology and validity

**Recommendation: borderline / major scientific limitations.**

Strengths: common raw inputs and frozen splits, TRAIN-only preprocessing, macro averaging, explicit subtype constraints and separate threshold selection. The saved matrices reproduce class metrics and support the reported RF/ANN choices.

Major weaknesses:
- TEST had prior exposure; neither the retrospective ANN lead nor its apparent improvement is an independent confirmation.
- Source-order blocks reduce adjacent-row mixing but timestamps and fault-event identifiers are absent. Independent groups and effective sample size are unknown. Row counts cannot justify narrow confidence intervals.
- One run and unequal bounded search budgets do not establish family-wide superiority. No event-level uncertainty or repeat-run variance is available.
- Hardware alert optimality is empirical on B14. Probability calibration and prospective threshold stability remain open.

Minor weaknesses: clarify the threshold tie rule, validation B14 FPR, model sizes and timing boundaries. These are now explicit. The manuscript preserves subtype recall and aggregate alert results separately.

## Reviewer 2 — PV engineering relevance

**Recommendation: borderline / revise physical interpretation.**

Strengths: four string voltage/current measurements are operationally plausible; the environmental shade class is included, hardware faults are independently assessed and resource costs are measured.

Major weaknesses:
- Single Brazilian installation and induced hardware faults limit transfer across module technologies, electrical topologies and climatic settings. The source-order segmentation itself uses irradiance offline.
- Instantaneous current and voltage may be ambiguous between shade and other causes. The study does not identify causal electrical mechanisms or validate protective controls.
- False-positive rates per record do not establish operator alert burden per hour. Missing events and misdiagnosis have different maintenance and safety consequences.
- CPU-local p95 and serialized size do not establish resource use, energy or reliability on embedded field hardware.

Minor weaknesses: explicitly describe operating labels and measured channel units, clarify that CNN operates along feature axis, and distinguish artifact size from peak runtime memory. Revised discussion and ethical statement address these points. Independent timestamped field data remain essential for strong deployment claims.

## Reviewer 3 — novelty, literature and publication

**Recommendation: borderline / empirical contribution.**

Strengths: practical constrained selection question, comparison spanning six families, transparent separation of raw electrical inputs and historical representations, source-related works and limited-instrumentation relevance.

Major weaknesses:
- Established models on a previously published corpus make algorithmic novelty weak. The empirical contribution rests on a reproducible controlled common-input comparison, leakage-aware design, explicit hardware sensitivity and competing predictive/resource selection criteria.
- Existing shared-corpus studies differ in class definitions and partitioning; their reported metrics cannot support a direct performance leaderboard. Avoid a first-ever claim.
- African relevance is motivation only. The systematic review's geographic map is based on first-author affiliation and cannot establish African experimental coverage or performance.
- IEEE 9668848 remains unresolved. Full-text access to Masita and Ye is incomplete. Literature coverage can be improved before submission if these sources become available.

Minor weaknesses: reduce repetitive numerical narrative, define abbreviations, keep frozen threshold and resource criteria interpretable, and retain the AI-use and ethical statements. Revisions address these items.

## Editorial conclusion

The empirical comparison is defensible as a bounded single-source study. A fresh installation/event-level evaluation, repeated runs and an embedded benchmark would materially strengthen the scientific contribution, but these would require new experiments outside the completed experiment scope. Publication acceptance remains uncertain.
