# Round 35: Physics-Residual Velocity Model

Date: 2026-08-09  
Result: **failed (9/10 gates passed)**  
Evidence: `data/round-35-physics-residual-velocity.json`

## Experiment

Round 35 trained a nine-feature ridge model to correct the residual error of the
accepted Round 34 finite-difference physics baseline. Source fit trained the
weights, source selection chose among 28 frozen ridge/blend combinations, and
source calibration independently determined authority.

The selected model used ridge `1e-8` and full residual blend `1.0`.

## Source result

The model performed strongly on source calibration:

- hybrid RMSE: `0.023786 m/s`;
- physics baseline RMSE: `0.096418 m/s`;
- persistence RMSE: `0.417999 m/s`;
- improvement over physics: 75.3%;
- valid coverage: 100%.

It therefore passed the frozen source-authority requirement.

## Generalization failure

On unseen-friction interpolation:

- hybrid RMSE: `0.092918 m/s`;
- physics baseline RMSE: `0.043625 m/s`;
- persistence RMSE: `0.459364 m/s`;
- valid coverage: 100%.

The residual model remained much better than persistence but was 113% worse
than the physics baseline. The frozen interpolation noninferiority gate failed,
so the overall round and learned velocity claim are rejected.

## Scientific interpretation

Coordinate-range support was insufficient to predict residual transfer. The
unseen friction values lay inside the fit-derived observable ranges, yet the
learned correction overfit residual structure at the discrete source friction
levels. In-distribution feature containment is not the same as mechanism-
interpolation validity.

The next selection protocol should simulate the intended generalization test
inside source data: leave one source friction level out at a time, score each
candidate on that held-out mechanism, and select by worst-friction validation
rather than pooled source RMSE. The external interpolation split must remain
untouched.

## Claim boundary

No learned velocity authority is accepted. Round 34's physics substrate and
baseline remain valid; Round 32's partial position contract remains valid.
Nothing authorizes velocity consumption, robot actions, hardware, or safety.
