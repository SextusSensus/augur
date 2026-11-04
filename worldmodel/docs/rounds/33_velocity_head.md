# Round 33: Dedicated Residual-Velocity Head

Date: 2026-08-09  
Result: **failed (6/10 gates passed)**  
Evidence: `data/round-33-velocity-head.json`

## Experiment

Round 33 replaced the joint model's velocity output with a dedicated residual
velocity ridge head. It used only the structured initial state, past diagnostic
context, and planned commands. Training used source fit, ridge/blend selection
used source selection, and authority used source calibration.

The frozen search evaluated 28 combinations: seven ridge values and four
nonzero learned-residual blends. No held-out data selected the model.

## Result

The selected candidate used ridge `10000` and blend `0.25`, the strongest
regularization and smallest permitted learned correction. It did not earn
velocity authority:

- source-calibration model RMSE: `0.00670993 m/s`;
- source-calibration persistence RMSE: `0.00673042 m/s`;
- improvement: approximately 0.30%, below the frozen 10% requirement;
- velocity validity coverage: 0% by design after authority denial.

The more serious diagnostic is source-selection instability. Even the winning
candidate had selection RMSE `97.8718 m/s`; lower regularization produced errors
from thousands to more than one million metres per second. Held-out raw RMSE was
`618.179 m/s`. The physical/validity contract prevented these values from
becoming authoritative.

## Interpretation

The failure is not evidence that velocity is inherently unpredictable. The
current source-fit design is poorly conditioned for velocity generalization,
and forecast-start velocity is already a strong baseline because many episodes
settle near zero velocity. A small residual head cannot learn a robust signal
from weak excitation and split-dependent feature support.

The next experiment should change the scientific substrate, not the authority
margin. It should create velocity-identifying trajectories with nonzero motion
at forecast boundaries, balance mechanism regimes across fit/selection/
calibration, audit feature-support overlap before training, and compare against
both persistence and a physics-derived decay baseline.

## Gate outcome

Passed: exact lineage, role separation, exact frozen selection, speed
containment, no inference leakage, and deterministic replay with unchanged prior
evidence.

Failed: source-calibration authority, calibration valid coverage/advantage,
held-out valid coverage/noninferiority, and the valid-consumer acceptance group
because no valid velocity existed.

## Claim boundary

No velocity forecast claim is accepted. Round 32's partial position contract
remains valid. Nothing in Round 33 authorizes velocity consumption, actions,
hardware deployment, or safety claims.
