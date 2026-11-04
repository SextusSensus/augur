# Round 46: Joint Identity-Bound Physical Forecast

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-46-joint-physical-forecast.json`

## Accepted system

Round 46 is the first action-conditioned forecast in this project that jointly
outputs, for the same episode and `0.1 s` transition:

- future object position;
- future object velocity;
- probability of force-bearing contact.

Each quantity carries an independent component identity, authority identity,
validity flag, and provenance. The envelope binds the dataset and horizon.
Consumers must explicitly name required quantities and fail closed when any
requested quantity or identity is invalid. Impulse is not part of the schema.

## Simultaneous results

| Split | Joint coverage | Position RMSE | Velocity RMSE | Contact AUROC |
|---|---:|---:|---:|---:|
| Source calibration | 100% | `0.02213 m` | `0.08811 m/s` | `0.9976` |
| Unseen friction | 100% | `0.02106 m` | `0.07704 m/s` | `0.9933` |

On unseen friction:

- position improves 70.0% over persistence;
- velocity improves 76.8% over the better of persistence and passive physics;
- contact Brier score improves 88.8% over prevalence;
- contact ECE is `0.0378`;
- all 60 episodes are jointly valid;
- every chase-family action retains a velocity advantage over persistence.

All 460 episodes across fit, selection, calibration, and interpolation passed
identity-checked three-quantity consumption. Declared position-plus-contact
subset consumption also passed. Fourteen malformed, partial, injected, or
identity-mismatched cases were refused.

## Scientific meaning

This is the first compact world-transition contract in the project that combines
learned statistical state prediction, analytic mechanics, action conditioning,
causal contact reasoning, explicit epistemic authority, and enforced downstream
consumption without visual or video generation.

It remains a deliberately small model of one interaction. The achievement is
not breadth; it is that the quantities agree on one action-conditioned physical
future and cannot silently borrow authority from one another.

## Claim boundary

Accepted: **joint identity-bound position, velocity, and force-contact occurrence
forecasting on one short-horizon simulated friction task**.

Not accepted: impulse magnitude, multi-step rollout, uncertainty for state,
object-general reasoning, planning, closed-loop action policy, robot hardware,
human proximity, or safety.

## Next falsifiable step

Turn the single transition into a short closed-loop rollout: repeatedly observe,
forecast candidate actions, execute one action in simulation, and compare the
next observation. First measure compounding error and calibration drift; do not
optimize a policy until the rollout contract earns validity.
