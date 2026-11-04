# Round 102: Paired Local Physical Effects

Date: 2026-08-09  
Result: **not accepted (7/11 gates)**  
Evidence: `data/round-102-paired-local-physical-effects.json`

Round 102 keeps the Round 101 goal-independent absolute predictor and learns an
integrable five-dimensional residual field from all 7,920 unordered source
sibling pairs. Six preregistered ridge/absolute-consistency candidates are
selected using leave-one-friction-out source folds only.

No candidate satisfies the preregistered dependence constraints. The diagnostic
winner uses ridge `100` and absolute-consistency weight `0.1`. It improves
source/untouched normalized ranking regret from Round 101's
`0.17471/0.20318` to `0.13412/0.16934`, but untouched regret remains above
`0.15` and Spearman rho is only `0.11560` versus `0.40` required.

Physical prediction remains bounded at `0.21826/0.21625` source/untouched.
However, removing state improves paired residual RMSE by `3.30%`, and removing
mechanism features improves it by `1.68%`. The full factorized absolute-model
feature expansion is therefore too statistically complex for local residual
effects. Antisymmetry and cycle closure are exact at zero numerical error.

No paired local-effect authority is accepted. The next experiment must replace
the full expansion with a preregistered low-dimensional physical contrast basis:
current relative pose/velocity, ordered action impulses, contact opportunity,
and a small set of mechanism interactions.

Evidence SHA-256:
`79fe672aefc18591106aa9f1f77f6b73350e24a0cdaff6aaf37bd82048075261`.
