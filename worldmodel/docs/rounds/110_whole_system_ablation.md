# Round 110: Whole-System Causal Ablation

Date: 2026-08-09  
Result: **not accepted (9/10 gates)**  
Evidence: `data/round-110-whole-system-ablation.json`

Round 110 changes only ablation scope. For each candidate and friction fold it
refits the absolute baseline and local correction as full, no-state, and no-
mechanism complete systems. Correction targets are recomputed against their own
ablated baselines, and degradation is measured on final terminal pair effects.

All four candidates are source-feasible. The selected ridge/absolute weight is
`100/0.1`. Removing state from the complete system worsens pair error by
`14.55%`; removing mechanism worsens it by `13.36%`. Both exceed the frozen
`10%` gate. This establishes state and mechanism necessity for the controlled
physical-effect system; the residual-only conclusions from Rounds 105–109 were
incomplete.

Physical and untouched ranking behavior remain bounded: source/untouched error
is `0.30111/0.19212`, untouched regret `0.07570`, and untouched Spearman
`0.69707`. Overall authority is rejected because source regret is `0.15232`,
missing the `0.15` gate by `0.00232`.

The remaining problem is decision alignment, not causal identifiability. Round
111 should retain goal-independent physical outputs while weighting paired
physical-effect equations by their analytic relevance across the frozen goal
suite.

Evidence SHA-256:
`19b6378c4328c40a024b88ae8357ca953871f468afd0e7d931a8b68ed1b1f5ce`.
