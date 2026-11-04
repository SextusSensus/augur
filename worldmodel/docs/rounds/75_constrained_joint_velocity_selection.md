# Round 75: Constrained Joint Velocity Selection

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-75-constrained-joint-velocity-selection.json`

## Model selection

Round 75 exhaustively evaluates all 1,024 vectors in
`{0.25, 0.50, 0.75, 1.00}^5` using source data only. A vector is feasible only
if aggregate velocity RMSE at every source depth stays within 5% of frozen
Round 73. Thirty-two vectors are feasible.

The preregistered ranking selects scales `(1.0, 1.0, 0.25, 1.0, 1.0)` in
canonical `lateral_clear`, `overlap`, `separating`, `closing`,
`separated_nonclosing` order. Thus only separating motion is shrunk; every
other regime retains the Round 73 velocity exactly.

## Results

| Quantity | Calibration improvement by depth 0/1/2 | Unseen improvement by depth 0/1/2 | Gate |
|---|---|---|---|
| Position | 69.29% / 72.52% / 71.51% | 66.31% / 68.42% / 54.32% | pass |
| Velocity | 50.22% / 55.75% / 51.98% | 48.65% / 47.47% / 32.61% | pass |
| Impulse | 50.75% / 47.13% / 42.63% | 58.83% / 48.06% / 29.49% | pass |
| Contact balanced accuracy | 100% / 96.62% / 95.46% | 100% / 91.67% / 91.99% | pass |

Maximum source-depth degradation relative to Round 73 is 0.34%, below 5%.
Unseen depth-2 velocity RMSE falls from `0.25244 m/s` to `0.19639 m/s`, a
22.20% improvement over Round 73. Position, impulse, and contact outputs remain
exactly frozen, and every velocity component remains convexly bounded.

## Scientific interpretation

The transfer error was concentrated in observable separating motion rather
than requiring global damping. Joint constrained selection finds that sparse
intervention while protecting source behavior. This validates the combination
of observable temporal state, physical-regime routing, and a source-constrained
inductive bias on this benchmark.

## Accepted claim and boundary

Round 75 accepts **teacher-forced observable-history conditional transition
authority** on the frozen matched-simulation benchmark. Parent outcomes are
observed when constructing temporal state. The result does not establish an
autonomous recursive world model, learned planning, a policy, real-hardware
transfer, safety, broad robotics competence, or deployment readiness.

## Identities

- selection SHA-256: `0254dee1cdfcd665b0ab1a1dcaf512f7f7f72a504c1d8d7e1922a9c623eebf00`;
- core SHA-256: `701589112895add88f978579cf7c543b6f9499c3aee926e59cc344e25ad032bf`;
- checkpoint file SHA-256: `1721ec1e2eda008df31ccd2b2435fb1d9d5c5b55640ad7d72883124ddf97ddc5`;
- evidence file SHA-256: `7b2feeadc3f8bed45c28c82d71cea13f67194fd5eb3d6bfacddf232f456e30ee`.

## Next falsifiable step

Run a closed recursive rollout audit. Starting only from each root state,
construct child state and temporal memory exclusively from Round 75 outputs and
chosen actions, never from recorded parent outcomes. Measure depth-wise state
error, support, plan ranking, and error accumulation against the frozen oracle
tree before permitting learned planning.
