# Round 45: Action-Conditioned Hybrid Velocity

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-45-action-conditioned-velocity.json`

## Model

Round 45 retains the frozen passive finite-difference velocity prediction and
adds a learned residual conditioned on observable state and future command. The
residual is multiplied by the frozen Round 43 force-contact probability, so the
model approaches the passive law when force transfer is unlikely.

The selected source-only controls were ridge `0.01` and residual blend `1.0`.
No friction label, action name, future contact label, future impulse, target, or
future telemetry is available at inference.

## Results

| Split | Hybrid RMSE | Best baseline RMSE | Improvement |
|---|---:|---:|---:|
| Source selection | `0.09359 m/s` | `0.30294 m/s` | 69.1% |
| Source calibration | `0.08811 m/s` | `0.30492 m/s` | 71.1% |
| Unseen friction | `0.07704 m/s` | `0.33198 m/s` | 76.8% |

Source calibration grants velocity authority.

## Unseen-friction action audit

| Action | Hybrid RMSE | Persistence | Passive physics |
|---|---:|---:|---:|
| Chase | `0.08033` | `0.12969` | `0.56305` |
| Fast chase | `0.04595` | `0.29370` | `0.76000` |
| Lateral chase | `0.12865` | `0.15057` | `0.38098` |
| Idle | `0.04777` | `0.46114` | `0.04775` |
| Retract | `0.04775` | `0.46114` | `0.04775` |

The model beats persistence for every chase-family intervention while remaining
within 0.06% of passive physics for idle and effectively identical for retract.
This resolves the specific causal failure found in Round 44.

## Accepted claim

An identity-recorded, action-conditioned, contact-gated velocity transition is
authoritative on one short-horizon simulated friction task, including its
untouched interpolation frictions.

## Boundary

This is not yet the joint position-velocity-contact envelope. The occurrence
probability is a learned upstream dependency, and neither impulse magnitude,
long rollouts, action selection, hardware transfer, nor safety is authorized.

## Next falsifiable step

Repeat Round 44 using this accepted velocity checkpoint. Only if position,
velocity, and contact simultaneously pass on identical episodes should the
joint identity-bound forecast contract be implemented.
