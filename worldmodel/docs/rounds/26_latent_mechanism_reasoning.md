# Round 26 Latent Physical-Mechanism Reasoning

Date: 2026-08-09

## Decision

Frozen automated result: **4/10 — FAIL**  
New accepted capability claim: **none**  
Project completion: **false**

## What Was Built

The process-isolated PyBullet bridge now accepts validated object mass,
friction, damping, robot/object radius, command latency, and actuator gain while
preserving defaults for existing callers. A deterministic generator obtains
four probe transitions and eight forecast transitions directly from PyBullet.
Object poses are represented as sixteen ordered boundary coordinates; no image,
video, depth, or generated 3D world enters the model.

Three matched residual-ridge models were trained only on source regimes:

- context-conditioned, using observed probe actions and responses;
- context-ablated, using forecast initial state and future commands; and
- oracle, using privileged true mechanism descriptors.

The Round 25 local-16 method and a leverage baseline were fitted/calibrated on
source episodes only and frozen before shifted evaluation.

## Mechanism Audit

Every shifted episode reuses its matched nominal initial state and command
sequence. Endpoint effects measure object-center displacement from that matched
nominal target.

| Regime | Mean paired effect | Episodes above `1e-5 m` | Context RMSE | Ablated RMSE | Oracle RMSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| heavy mass | 0.00000 m | 0/30 | 0.03509 m | 0.03541 m | 0.03481 m |
| low friction | 0.00000 m | 0/30 | 0.03509 m | 0.03541 m | 0.03586 m |
| latency 3 | 0.01916 m | 30/30 | 0.04602 m | 0.04624 m | 0.04725 m |
| large radius | 0.06435 m | 30/30 | 0.05533 m | 0.05525 m | 0.05551 m |
| low gain | 0.03496 m | 30/30 | 0.04918 m | 0.04860 m | 0.04995 m |
| composite | 0.06597 m | 30/30 | 0.05425 m | 0.05199 m | 0.04624 m |

The mechanism-validity gate fails. Mass and friction have exactly zero effect
because this bridge runs with zero gravity and forcibly clears object velocity
after every 240 Hz substep. Under those quasi-static choices, surface friction
has no supporting normal force and mass-dependent momentum is intentionally
removed. Calling these physical shifts would be false.

## Prediction Finding

Across all 180 shifted episodes:

| Model | Dynamic endpoint RMSE |
| --- | ---: |
| context-conditioned | 0.04656 m |
| context-ablated | 0.04612 m |
| privileged oracle | 0.04554 m |
| persistence | 0.10261 m |

Context improves slightly for mass, friction, and latency, but worsens for
radius, gain, and the composite. Combined context error is 0.94% higher than
ablation and its oracle-gap closure is `-0.748`. The context and oracle gates
therefore fail. Four observed probe transitions are not sufficient evidence of
useful latent-mechanism adaptation with these features and simulator dynamics.

## Uncertainty Finding

Source calibration reaches 90.625% marginal coverage for both local-16 and
leverage. On combined shifts:

| Method | Marginal coverage | Spearman | Worst-quintile AUROC | Low-risk-half / overall RMSE |
| --- | ---: | ---: | ---: | ---: |
| local-16 | 86.67% | 0.140 | 0.599 | 0.958 |
| leverage | 91.11% | 0.317 | 0.784 | 0.880 |

The Round 25 local-neighbor advantage does not transfer to mechanism regimes;
simple leverage is substantially stronger. This directly limits the Round 25
candidate result to its original Push-T distribution.

## Gates and Reproducibility

Passing gates:

- backward-compatible bridge behavior and invalid-parameter refusal;
- independent targets, split boundary, and zero future/descriptor leakage;
- source calibration plus complete shift reporting; and
- all fourteen negative cases.

Failing gates:

- mechanism validity;
- combined context advantage;
- per-regime context advantage;
- oracle-gap closure;
- shifted discriminative uncertainty; and
- byte-identity of all prior evidence.

The Round 26 scientific core and generated dataset reproduce in a child process
with SHA-256
`83be7b8cb1aec9aacbf506fa3ddcd3ab17ef3a7f68bce25f2c9ef03a6bad68ca`.
Round 13, 14, and expected-failing Round 25 harness statuses reproduce. The
prior-evidence byte gate fails because Round 13 records nondeterministic measured
wall-clock latency and RSS on each successful run; the pre-run tracked evidence
was restored after diagnosis. Round 26 evidence SHA-256 is
`f5906f556c9ecd5b2c0c24519dca40225f19b095de16c8fff3683af95f8e0416`.

## Critic and Claim Boundary

Round 26 is a valuable architectural failure. The bridge was designed for
stable quasi-static deployment tests, not mechanism-identification research.
Adding parameter fields does not make every parameter dynamically meaningful.
The context features are hand-designed summaries, source regimes are synthetic,
and only object pose—not force, velocity, impulse, or contact state—is observed.

No latent-mechanism, OOD, causal, physical-generalization, sim-to-real, robot,
or safety claim is accepted.

## Next Direction

Do not tune the context model against this failed benchmark. First create a
mechanism-valid simulator contract with gravity or a planar support model,
without forcibly erasing the dynamics being studied. Expose structured object
velocity, force/impulse, and contact state. Independently verify that mass,
friction, compliance, and latency each change matched targets before training.
Only then preregister a new system-identification experiment.

## Artifacts

- `simulators/pybullet_planar_bridge.py`
- `src/mechanism_reasoning.py`
- `configs/round26_latent_mechanism_reasoning.json`
- `experiments/26_latent_mechanism_reasoning_harness.py`
- `checkpoints/round-26-mechanism-reasoning-v0_1.json`
- `data/round-26-latent-mechanism-reasoning.json`
- `docs/rounds/26_latent_mechanism_reasoning_plan.md`
