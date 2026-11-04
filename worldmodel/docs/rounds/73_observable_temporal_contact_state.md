# Round 73: Observable Temporal Contact State

Date: 2026-08-09  
Result: **rejected (9/10 gates passed)**  
Evidence: `data/round-73-observable-temporal-contact-state.json`

## Model

Round 73 augments the deployed state-action input with one observable preceding
transition: initialization flag, action, object displacement, object velocity
change, contact, and normal impulse. Root memory is exactly zero. Non-root
memory is constructed from exactly one parent transition. No depth, action
name, context, role, friction, goal, utility, or future outcome enters the
model.

The frozen Round 72 interaction router remains in use. Independent polynomial
heads are selected per regime and quantity by held-source-context validation
with balanced context-depth training. Single-class regimes use the selected
source-global temporal contact head.

## Results

| Quantity | Calibration improvement by depth 0/1/2 | Unseen improvement by depth 0/1/2 | Gate |
|---|---|---|---|
| Position | 69.29% / 72.52% / 71.51% | 66.31% / 68.42% / 54.32% | pass |
| Velocity | 50.22% / 55.75% / 52.15% | 48.65% / 47.47% / 13.38% | fail |
| Impulse | 50.75% / 47.13% / 42.63% | 58.83% / 48.06% / 29.49% | pass |
| Contact balanced accuracy | 100% / 96.62% / 95.46% | 100% / 91.67% / 91.99% | pass |

Relative to Round 72 at unseen depth 2, position RMSE falls from `0.08113 m`
to `0.02689 m` (66.86%) and velocity RMSE from `0.40925 m/s` to `0.25244 m/s`
(38.32%). Zeroing history worsens those RMSEs by 72.58% and 12.17%, proving
that the temporal signal is materially used.

## Scientific interpretation

One-step observable memory resolves most of the regime aliasing identified in
Round 72. The remaining velocity failure is narrow but real: deep unseen
velocity is better than Round 72 yet does not beat persistence by the required
20%. A flexible absolute-velocity head still extrapolates too aggressively
across the unseen physical condition. The next test should predict a bounded
velocity change or source-selected residual around persistence, retaining the
temporal state and all unchanged evaluation gates.

## Claim boundary

Teacher-forced observable-history conditional transition authority is not
accepted because one gate fails. Parent outcomes in this round are observed;
autonomous recursive rollout, planning, policy, hardware safety, and deployment
remain unproven.

## Identities

- core audit SHA-256: `fc23f0e65b806257ecfb734f1560817ca5c6a424c3f843059b979754a2ef772c`;
- checkpoint file SHA-256: `ad3eda6911c118edc234b6a79c38ede247d286d52efcf935c0cff17c9c624b4f`;
- evidence file SHA-256: `d95795a23e563317a7a552a77d47d3540e5b11435037ed8809773278dda2d9a6`.

## Next falsifiable step

Preregister a source-selected, physically bounded residual velocity head around
persistence using the same temporal inputs. Freeze all non-velocity Round 73
heads and require the unchanged velocity gates plus non-degradation of every
already passing output.
