# Round 28 Context-Conditioned Mechanism Identification

Date: 2026-08-09

## Decision

Frozen automated result: **5/10 — FAIL**  
New accepted mechanism-identification claim: **none**  
Project completion: **false**

## Experiment

Round 28 generates 630 episode-isolated trajectories directly through the
Round 27 physics process: 300 source episodes and eleven exterior/composite
held-out regimes with 30 episodes each. The context model receives diagnostic
position, velocity, force, impulse, penetration, contact timing, command
response, forecast initial state, and eight future commands. It never receives
true mechanism descriptors or future telemetry.

Matched residual-ridge models use context, no context, or privileged true
descriptors. Persistence holds forecast-start object position and velocity.
Position and velocity retain separate units and calibration.

## Combined Held-Out Results

| Model | Position RMSE | Velocity RMSE |
| --- | ---: | ---: |
| context-conditioned | 43,701.448 m | 28,307.260 m/s |
| context-ablated | 3.401 m | 0.172 m/s |
| privileged oracle | 2.789 m | 0.215 m/s |
| persistence | 0.08098 m | 0.04097 m/s |

The context model catastrophically extrapolates rather than adapting. Its
position oracle-gap closure is `-71,359.7`. Context beats ablation in only four
of eleven regimes and only one composite. Every primary prediction gate fails.

## Failure Localization

Most individual regimes remain numerically ordinary, with context position
RMSE around `0.02-0.06 m`. Two exterior regimes dominate the failure:

| Regime | Context position RMSE | Ablated position RMSE | Persistence position RMSE |
| --- | ---: | ---: | ---: |
| low friction | 38,557.172 m | 11.279 m | 0.01345 m |
| high gain | 139,718.740 m | 0.03378 m | 0.11248 m |

The external simulator trajectories remain finite and bounded. The explosion
comes from a source-selected standardized linear context model extrapolating
near-low-variance diagnostic features outside their source range. This is a
model validity failure, not evidence of extreme physical motion.

Even the ablated and privileged oracle linear models extrapolate badly for low
friction, showing that privileged descriptors alone do not make an
unconstrained function class safe outside its fitted range.

## Uncertainty

Source marginal calibration is 92.5% for position and velocity for both
methods. Under held-out regimes:

| Method | Position coverage | Velocity coverage | Complete state | Spearman | Worst-quintile AUROC |
| --- | ---: | ---: | ---: | ---: | ---: |
| leverage | 76.67% | 84.85% | 37.58% | 0.685 | 0.964 |
| local-16 | 63.33% | 74.24% | 40.91% | -0.156 | 0.178 |

Leverage recognizes severe feature-space departure: its mean position
half-width becomes approximately `244,795 m`, while its median remains only
`0.0287 m`. This ranks failures effectively but is not an acceptable forecast.
Local-16 transfers in the wrong direction and remains relatively narrow.

The result establishes a critical architectural rule: detecting extrapolation
must trigger abstention or fallback before output dispatch. Expanding an
interval around an absurd prediction does not make the prediction physically
usable.

## Gates, Refusals, and Reproducibility

Passing gates:

- exact Round 27 identity and 630 external structured episodes;
- strict context information boundary;
- source calibration and shifted reporting;
- thirteen semantic/schema/leakage refusals; and
- exact local/child reproduction with unchanged Round 27 evidence.

Failing gates:

- combined position advantage;
- combined velocity advantage;
- per-regime position advantage;
- oracle-gap closure; and
- transferred local uncertainty ranking.

Core SHA-256:
`1232156d5b6edf407606c9856236c90c966575397d1462475eb830e33fabe0f7`.
Evidence SHA-256:
`7173e0311cce6134004be5677d43f29a4f956178fb0ecf0dac871d8d1dde4e66`.

## Critic and Claim Boundary

The diagnostic context is hand-designed, the model is linear, and only 180
episodes fit a high-dimensional context representation. Ridge selection is
source-distribution optimal but offers no physical bound outside that domain.
The future command protocol also yields low or zero future contact for some
low-gain/latency regimes, making persistence unusually strong.

No context-adaptation, mechanism-identification, transferable uncertainty,
physical generalization, causal, sim-to-real, robot, or safety claim is
accepted.

## Next Direction

Do not tune the failed ridge thresholds after inspection. The next round should
preregister a physically bounded residual architecture and an explicit
abstention contract:

- bound predicted displacement and velocity using reachable/energy envelopes;
- use leverage or another source-distance score before prediction dispatch;
- abstain to persistence or a verified analytical bound outside the source
  support;
- reduce context to identifiable, dimensionally meaningful summaries; and
- require finite plausible output on every held-out regime before comparing
  average RMSE.

## Artifacts

- `src/context_mechanism_model.py`
- `configs/round28_context_mechanism_identification.json`
- `experiments/28_context_mechanism_harness.py`
- `checkpoints/round-28-context-mechanism-v0_1.json`
- `data/round-28-context-mechanism-identification.json`
- `docs/rounds/28_context_mechanism_identification_plan.md`
