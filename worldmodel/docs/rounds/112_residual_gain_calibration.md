# Round 112: Residual Gain Calibration

Date: 2026-08-09  
Result: **accepted for the bounded controlled-state slice; 11/11 gates passed**  
Evidence: `data/round-112-residual-gain-calibration.json`

Round 112 returned to Round 110's unweighted physical estimator and tested only
the amplitude of its local residual. The source-only selection grid was
`{0.5, 0.75, 1, 1.25, 1.5}`. The selected gain was `0.5`; the untouched
interpolation set was not read during selection.

The calibrated system reduced source normalized ranking regret from Round 110's
`0.15232` to `0.12617`, below the frozen `0.15` limit. Untouched regret was
`0.08606` and untouched Spearman correlation was `0.66574`. Source and untouched
physical errors were `0.30113` and `0.20548`, both below `0.50`.

Whole-system ablations still passed: removing state increased paired physical
error by `11.20%`, and removing mechanism increased it by `11.65%`. The selected
full/no-state/no-mechanism pair RMSE values were `0.22606/0.25137/0.25239`.
All prephysics identity, forbidden-field, strict-refusal, immutable-lineage, and
independent-process reproducibility gates passed.

This accepts a narrow claim: a goal-independent, state- and mechanism-dependent
physical residual with a fixed scalar calibration supports analytic candidate
ranking on the isolated planar, zero-initial-velocity, controlled-state slice.
It does not establish general dynamics, moving-state transfer, closed-loop
control, hardware safety, or robot deployment authority.

## Next falsifiable step

Freeze this checkpoint and test moving initial object states crossed with the
same mechanisms and actions. Velocity must be an explicit preregistered
intervention, not a state produced by settling. Select any adaptation using
source velocities only, reserve at least one velocity regime for untouched
audit, and retain physical, causal-ablation, ranking, identity, and
reproducibility gates.
