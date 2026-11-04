# Round 105: Probe–Task Episode Isolation

Date: 2026-08-09  
Result: **not accepted (9/13 gates)**  
Evidence: `data/round-105-probe-task-episode-isolation.json`

Round 105 separates mechanism identification and task-state construction into
independent simulator episodes. All 6,912 rows record a reset, zero probe
terminal states equal their task initialization, and `episode_latent` is the
only permitted boundary field. Independent-process reproduction matches.

The causal change repairs the dataset. Every context now has twelve distinct
task pre-state digests. Minimum relative-pose and object-velocity span are
`1.0087 m` and `0.1350 m/s`, comfortably above the frozen thresholds. Exact
population, sibling identity, equal depth/progress, and coverage all pass.

No training candidate satisfies dependence constraints. The diagnostic winner
uses ridge `10` and absolute weight `0.1`. Source/untouched physical error is
`0.19482/0.16747`; regret is `0.10244/0.08633`; untouched Spearman rho improves
to `0.22281` but remains below `0.40`. State ablation worsens pair error by only
`0.25%`, and mechanism ablation by `5.30%`, both below `10%`.

This rejection localizes the next problem to representation. The linear contact
basis cannot express discontinuous contact onset, radial/tangential geometry,
or state-dependent time-to-contact. Round 106 should add those physical
nonlinearities while freezing the repaired dataset and reset boundary.

Evidence SHA-256:
`49d502f735e4a1a4a7fd99d4be21d49945490da43f1aa2ebec5bacb61682c3d9`.
