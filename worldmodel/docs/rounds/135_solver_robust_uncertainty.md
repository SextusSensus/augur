# Round 135: Solver-Robust Equivariant Uncertainty

Date: 2026-08-09  
Result: **rejected; 7/8 gates passed**  
Evidence: `data/round-135-solver-robust-uncertainty.json`

Round 135 freezes the Round 131 exact-equivariant point model and calibrates one
reflection-compatible five-coordinate conformal envelope using 10,800 source
rows across all six solver settings. It then opens 6,480 sealed transfer rows.
All 17,280 initializations are acknowledged and independently reproduced.

The point model remains bit-identical, point and interval reflection errors are
exactly `0.0`, and source marginal coverage reaches the `0.90` target on every
coordinate. The selected radii are `0.55981 m` for both displacement axes,
`0.52695 m/s` for both velocity axes, and `0.59256 N s` for impulse.

The checkpoint is rejected because sealed transfer coverage fails. Pooled
longitudinal displacement coverage is `0.89444`, and worst-solver coverage is
`0.79444`, below the preregistered `0.90/0.85` requirements. Cone-friction-on
settings exceed `0.949` minimum coverage, while cone-friction-off settings
under-cover longitudinal displacement.

The failure is heteroskedastic and action-dependent. No-contact cases have
`1.0` coverage, while contact cases fall to `0.87956`. `mixed_control`, its
reflection, and `fast_pulses` reach only `0.625` minimum coordinate coverage;
friction `0.95` reaches `0.78935`. A single global radius is therefore both
over-wide for passive motion and under-wide for difficult contact programs.

Round 136 must calibrate radii by observable action-program class, pooling exact
reflection partners so set equivariance remains structural. Transfer thresholds
remain unchanged and no transfer row may select a radius.
