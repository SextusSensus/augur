# Build and Training Specification

## Document Status

- **Purpose:** Define what must be engineered, what must be learned through
  training, and how evidence will determine whether each component works.
- **Status:** Narrow engineering slices through Round 15 now include learned
  dynamics, bounded rollouts, calibration, MPC, transfer, configuration-driven
  training, independent virtual deployment, broad evaluation, and learned
  structured temporal belief. Physical/HIL and general reasoning remain.
- **Scope:** Reasoning-only world-action core for robotics and virtual
  environments.
- **Primary boundary:** Perception and media generation are external adapters,
  not required components of the core model.

This document is the operational bridge between the architecture, research
paper, implementation roadmap, and future training runs. Numerical values are
initial research targets and must be revised when measurements provide better
evidence.

The external no-code/configuration-driven training experience, open dataset
standard, validation workflow, and export package are specified in
`36_self_service_training_platform.md`.

## 1. System Boundary

The system is intended to sit between upstream observation producers and
downstream control or presentation systems.

```text
External observation producers
vision / tactile / proprioception / language / simulator / sensors
                         |
                         v
              Structured observation contract
                         |
                         v
                 WORLD-ACTION CORE
       belief state / dynamics / causality / uncertainty
         counterfactuals / planning / action intent
                         |
                         v
             Prediction and action contracts
                         |
                         v
External consumers
robot controller / VLA / application / video or 3D visualizer
```

The core must not require image generation, video generation, image
reconstruction, future-frame prediction, three-dimensional scene generation,
or language generation to perform physical reasoning.

## 2. What Must Be Built

Some components are deterministic engineering systems. They define meaning,
interfaces, safeguards, measurements, and execution. Training cannot replace
them.

### 2.1 Canonical State Contract

Build a versioned state representation containing, where relevant:

- time, time step, and control frequency,
- coordinate frames and transformations,
- embodiment identifier and morphology description,
- joint position, velocity, acceleration, and effort,
- end-effector pose and twist,
- actuator mode, limits, and health,
- object identity, pose, twist, geometry, and known physical attributes,
- relations such as support, containment, proximity, reachability, and
  attachment,
- contact points, normals, forces, and contact confidence,
- environment parameters when known,
- task goal, progress, costs, and termination conditions,
- hard and soft constraints,
- observation masks, provenance, timestamps, and uncertainty.

The contract must distinguish observation from belief. An observed quantity is
not automatically true, and an inferred quantity must preserve its uncertainty
and provenance.

### 2.2 Canonical Action Contract

Build two action levels:

1. **Shared action intent**, which is as embodiment-independent as the task
   permits.
2. **Embodiment command**, which maps intent to hardware-specific control.

Supported command families may include:

- joint torque,
- joint velocity,
- joint position,
- Cartesian pose or velocity,
- base motion,
- gripper position, force, or open/close command,
- discrete skills with explicit continuous parameters.

Every action must define its reference frame, units, duration, bounds,
preconditions, expected effects, and safety limits.

### 2.3 Embodiment Description and Adapter Interface

Build a machine-readable embodiment description containing:

- kinematic tree or graph,
- degrees of freedom,
- link and joint semantics,
- joint and actuator limits,
- available sensors,
- supported control modes,
- control frequency and latency,
- reachable workspace,
- payload and gripper constraints.

Build adapters that translate between company-specific state/action formats and
the shared contracts. Adapters must not contain hidden planning or learned
world-dynamics logic.

### 2.4 Mathematical and Physics Baseline

Build the simplest adequate analytical transition model for each benchmark:

\[
\tilde{s}_{t+1}=f_{\mathrm{physics}}(s_t,a_t;\eta),
\]

where \(\eta\) contains known or estimated physical parameters.

The baseline may use kinematics, rigid-body approximations, geometric contact,
known actuator constraints, and task-specific cost functions. It must state its
assumptions and units. Its purpose is to provide a falsifiable baseline and a
stable prior, not to simulate every physical effect.

### 2.5 Constraint and Safety Engine

Build independently enforced checks for:

- joint, torque, velocity, acceleration, and workspace limits,
- collision and separation limits,
- force, payload, stability, and contact limits,
- forbidden regions and task permissions,
- stale, missing, or invalid observations,
- model uncertainty and out-of-distribution conditions,
- safe stop, action rejection, and human override.

Learned safety predictions may inform decisions but must not replace available
hardware limits, watchdogs, interlocks, or emergency stops.

### 2.6 Dataset and Replay System

Build a versioned trajectory format, collectors, validators, dataset manifests,
and reproducible splits. The data system must support simulation and hardware
without changing core semantics.

Each transition should preserve at least:

\[
(o_t,s_t,a_t,e,g,c_t,s_{t+1},r_t,d_t,m_t),
\]

where:

- \(o_t\): observation and provenance,
- \(s_t\): belief or ground-truth state used for learning,
- \(a_t\): action and execution metadata,
- \(e\): embodiment description,
- \(g\): goal,
- \(c_t\): constraints,
- \(s_{t+1}\): resulting state,
- \(r_t\): reward, cost, or progress signal,
- \(d_t\): termination and outcome status,
- \(m_t\): masks, quality flags, and auxiliary metadata.

Trajectory records must include software versions, simulator or hardware
configuration, random seed where applicable, control timing, calibration
identity, and failure annotations.

### 2.7 Training Infrastructure

Build:

- configuration-controlled training entry points,
- deterministic seeding where supported,
- checkpoint and resume behavior,
- metric and artifact logging,
- train/validation/test isolation,
- numerical stability and gradient monitoring,
- distributed execution only when measurements justify it,
- model export and quantization paths,
- experiment lineage from dataset to checkpoint to evaluation report.

### 2.8 Planner and Runtime

Build a planner that can evaluate candidate action sequences through the learned
dynamics model. Initial planning may use sampling-based model-predictive control
or another method suitable for continuous actions.

The runtime must support:

- recurrent belief updates,
- bounded-horizon rollout,
- constraint-aware candidate rejection,
- risk- and uncertainty-aware scoring,
- action execution through an adapter,
- observation of the result,
- comparison of predicted and observed state,
- online logging and optional adaptation.

### 2.9 Evaluation and Gauntlet Harness

Build reproducible evaluations for:

- one-step and multi-step dynamics,
- counterfactual prediction,
- control and task success,
- uncertainty calibration,
- safety and constraint compliance,
- distribution shift,
- cross-task and cross-embodiment transfer,
- simulation-to-hardware transfer,
- inference latency and memory use.

Every Gauntlet round must state a hypothesis, baseline, dataset split, metric,
pass/fail threshold, expected failure mode, and evidence artifact before the
model is evaluated.

## 3. What Must Be Trained

### 3.1 Belief-State Estimator

Train a model to combine partial, noisy, delayed, or conflicting structured
observations into a temporally consistent belief:

\[
z_t=E_\theta(o_{\le t},a_{<t},e,g).
\]

The estimator should learn missing-state inference and temporal memory while
preserving calibrated uncertainty. In early experiments using simulator ground
truth, this component may begin as an identity mapping, but it remains required
for real deployment.

### 3.2 Action-Conditioned Dynamics Model

Train the central world model:

\[
p_\theta(z_{t+1:t+H}\mid z_t,a_{t:t+H-1},e).
\]

It must predict how alternative actions change future state. Training must
include diverse actions; passive trajectories alone cannot identify action
effects reliably.

Candidate designs to compare include:

- fully learned latent dynamics,
- structured object- or graph-centric dynamics,
- deterministic plus stochastic state-space models,
- physics-residual dynamics,
- ensembles or distributional predictors for epistemic uncertainty.

### 3.3 System and Physical-Parameter Identification

Train or infer latent environment parameters such as:

- mass and inertia effects,
- friction,
- compliance,
- actuator response,
- control delay,
- contact regime,
- unmodeled disturbances.

The model should update these estimates from interaction history rather than
assume that every deployment matches simulation.

### 3.4 Causal and Counterfactual Predictor

Train and test the model on interventions that vary one or more action or
environment variables. It should distinguish:

\[
p(s_{t+1}\mid s_t,a_t)
\]

from correlations in passively observed trajectories. The exact causal claims
must remain limited to the intervention coverage and assumptions of the data.

### 3.5 Uncertainty Model

Train the model to predict aleatoric uncertainty from noisy or stochastic
dynamics and estimate epistemic uncertainty under unfamiliar conditions.

Possible outputs include distribution parameters, quantiles, conformal
intervals, ensemble disagreement, or a combination. Calibration must be tested
separately from average prediction error.

### 3.6 Goal, Value, and Outcome Heads

Train heads to estimate:

- goal progress,
- success probability,
- failure or blocked probability,
- safety and constraint violation probability,
- cumulative task cost or value,
- time to completion when meaningful.

These targets must derive from explicit task definitions and recorded outcomes,
not retrospective narrative labels alone.

### 3.7 Action Policy or Proposal Model

The first system can plan directly through the dynamics model without a trained
policy. Later, train a policy or action-proposal head for faster inference:

\[
a_t\sim\pi_\phi(z_t,g,c_t,e).
\]

It may learn from demonstrations, successful planner trajectories, offline
reinforcement learning, online reinforcement learning in simulation, or a
combination. The trained policy must remain measurable against direct planning
and model-free baselines.

### 3.8 Cross-Embodiment Representation

Train a shared representation using multiple embodiments and explicit body
descriptions. The objective is to separate transferable physical/task structure
from robot-specific geometry and commands.

Evidence requires evaluation on held-out morphology, actuation, or robot
configuration. Testing on another instance of an otherwise identical robot is
not sufficient evidence of broad cross-embodiment transfer.

### 3.9 Adaptation Components

Train small embodiment or environment adapters where a shared model alone is
insufficient. Compare:

- zero-shot deployment,
- frozen core with trained adapter,
- partial fine-tuning,
- full fine-tuning,
- online system identification without weight updates.

The smallest adaptation that achieves the required result should be preferred
for deployment stability and company integration.

## 4. What Is Not Trained in the Initial Core

The first core model does not train:

- an image or video encoder,
- an image or video generator,
- a future-frame predictor,
- a photorealistic simulator,
- a three-dimensional scene generator,
- a neural renderer,
- a general-purpose language model,
- a speech or audio model.

Companies may attach these capabilities through observation or output adapters.
If the project later trains a sensor front end, its dataset, loss, model size,
and evidence must be reported separately from the reasoning core.

## 5. Proposed Model Boundary and Size

The first learned system should favor a shared temporal backbone with explicit
heads rather than an extremely large monolithic network:

```text
State + action + embodiment + goal tokens/features
                        |
                        v
              shared temporal backbone
         /          /          |          \
  dynamics   uncertainty   outcome/value   action proposal
```

Initial size targets:

| Stage | Core parameters | Approximate FP16 weights | Purpose |
| --- | ---: | ---: | --- |
| first learned experiment | 5M-30M | 10-60 MB | establish dynamics and training validity |
| multi-task research core | 30M-150M | 60-300 MB | multiple tasks and controlled embodiments |
| external developer core | 100M-300M | 200-600 MB | broader transfer and integration testing |
| scale study | 300M-1B | 600 MB-2 GB | only after data and ablations justify scaling |

These are hypotheses, not fixed requirements. Scaling must be justified with
validation curves, capacity studies, latency targets, and deployment needs.

## 6. Training Curriculum

### Stage 0: Contracts and Non-Learned Baselines

Build and validate the contracts, simulator interface, deterministic physics
baseline, safety constraints, dataset format, metrics, and reproducible harness.

**Exit gate:** The same transition can be collected, replayed, scored, and
serialized reproducibly; invalid inputs and unsafe actions are rejected.

### Stage 1: One-Step Dynamics

Train on tuples \((s_t,a_t,e,s_{t+1})\).

**Exit gate:** The learned model beats a persistence baseline and is compared
fairly with the analytical or simulator-informed baseline on held-out
trajectories.

### Stage 2: Multi-Step Rollout

Train and evaluate autoregressive or latent rollouts over increasing horizon
\(H\):

\[
\mathcal{L}_{\mathrm{rollout}}
=\sum_{k=1}^{H}w_kD(\hat{s}_{t+k},s_{t+k}).
\]

**Exit gate:** Prediction remains useful at a predeclared planning horizon and
failure growth is measured rather than hidden by one-step averages.

### Stage 3: Uncertainty and Distribution Shift

Introduce observation noise, missing variables, parameter changes, unseen
objects, and unfamiliar dynamics.

**Exit gate:** Confidence is calibrated on in-distribution data and meaningfully
degrades or triggers abstention under specified out-of-distribution conditions.

### Stage 4: Counterfactual Planning

Use the model to rank candidate action sequences:

\[
a^*_{t:t+H-1}
=\arg\min_a\mathbb{E}[J(\hat{s}_{t:t+H},a,g,c)].
\]

**Exit gate:** Planning through the model improves task success or cost against
predeclared heuristic, physics-only, and model-free baselines.

### Stage 5: Policy Distillation or Action Proposal

Train a fast policy from planner results or interaction data.

**Exit gate:** It approaches the planner's task performance while satisfying a
measured inference-latency target and preserving safety behavior.

### Stage 6: Multi-Task and Cross-Embodiment Training

Mix tasks, objects, dynamics, and robot descriptions using balanced sampling and
held-out embodiments.

**Exit gate:** Shared training improves or preserves performance on held-out
conditions relative to separate specialist models after controlling for data
and parameter count.

### Stage 7: Sim-to-Real Adaptation

Deploy under conservative hardware limits, collect small diagnostic datasets,
measure the reality gap, and adapt the minimum required components.

**Exit gate:** Hardware performance exceeds the safety and task thresholds
defined before deployment, with complete failure and intervention logs.

### Stage 8: Continual Correction

Use prediction errors and outcomes to update parameter estimates, replay data,
or approved model components without catastrophic forgetting.

**Exit gate:** Adaptation improves the target environment while the full
regression suite prevents unacceptable degradation elsewhere.

## 7. Training Objectives

A provisional total objective is:

\[
\mathcal{L}=\lambda_s\mathcal{L}_{\mathrm{state}}
+\lambda_1\mathcal{L}_{\mathrm{one\text{-}step}}
+\lambda_H\mathcal{L}_{\mathrm{rollout}}
+\lambda_c\mathcal{L}_{\mathrm{contact}}
+\lambda_u\mathcal{L}_{\mathrm{uncertainty}}
+\lambda_o\mathcal{L}_{\mathrm{outcome}}
+\lambda_p\mathcal{L}_{\mathrm{physical}}
+\lambda_\pi\mathcal{L}_{\mathrm{policy}}.
\]

Candidate terms include:

- normalized continuous-state error,
- orientation-aware pose error,
- categorical contact or event error,
- probabilistic negative log-likelihood or proper scoring rule,
- multi-step rollout error,
- success, failure, blocked, and unsafe classification loss,
- constraint or invariant violation penalty,
- imitation or reinforcement objective for the policy.

Every loss term must have a corresponding metric and ablation. A loss should be
removed if it adds complexity without improving the target capability.

## 8. Dataset Strategy

### 8.1 Initial Data Source

Begin with structured simulator trajectories for one benchmark. Simulation
provides ground-truth state, controlled interventions, repeatability, and safe
failure generation.

### 8.2 Data Diversity

Randomize variables that the model should learn to handle:

- initial configuration,
- goals,
- action sequences,
- object geometry and scale,
- mass, inertia, friction, and compliance where supported,
- actuator strength, noise, delay, and control frequency,
- observation noise, missingness, and latency,
- disturbances and constraint changes.

Randomization ranges must remain physically meaningful and recorded in the
dataset manifest.

### 8.3 Intervention Coverage

Collect exploratory and targeted actions, not only successful expert behavior.
The dataset needs safe failures, near-boundary cases, and alternative actions
from similar states to support causal and counterfactual evaluation.

### 8.4 Splitting Rules

Avoid random frame-level splitting. Split by complete episodes and hold out
meaningful factors such as objects, parameter ranges, environment layouts,
tasks, or embodiments. Maintain:

- training data for gradient updates,
- validation data for selection and tuning,
- an untouched test set,
- explicit out-of-distribution test suites,
- a later hardware evaluation set.

### 8.5 Initial Data Scale

For the first task, start with approximately \(10^5\) structured transitions
and expand toward \(10^6\) only if learning curves show benefit. Data quality,
intervention coverage, and split integrity matter more than reaching an
arbitrary transition count.

## 9. First Recommended Benchmark

Planar pushing is the current leading candidate because it exercises object
dynamics, action conditioning, contact, friction, goal-directed planning,
uncertainty, and sim-to-real transfer while remaining measurable.

The initial state could contain:

\[
s_t=\{x_r,v_r,x_o,v_o,R_o,\omega_o,g,\mu,\text{contact},\Sigma_t\},
\]

where robot/end-effector state, object state, goal, friction estimate, contact,
and uncertainty are explicit.

The action might be a bounded end-effector displacement or velocity over a
fixed interval. Initial metrics should include position/orientation prediction
error, contact-event accuracy, goal success, action cost, constraint violations,
uncertainty calibration, and robustness to held-out mass/friction/object shape.

The benchmark choice remains a decision to make collaboratively before data
generation begins.

## 10. Baselines and Ablations

Required baselines should include:

- no-change or constant-velocity prediction,
- analytical physics or kinematic baseline,
- heuristic controller,
- fully learned dynamics without explicit physics structure,
- physics-residual dynamics,
- model-free policy with comparable data and capacity,
- simulator oracle where appropriate.

Required ablations should test:

- no embodiment encoding,
- no physical prior or constraint loss,
- no uncertainty model,
- no temporal memory,
- no intervention-balanced data,
- one-step-only versus multi-step training,
- planning versus direct policy,
- shared versus separate task or embodiment models.

## 11. Evaluation Metrics

### Prediction

- normalized one-step state error,
- horizon-dependent rollout error,
- pose, velocity, and contact-event error,
- negative log-likelihood or other proper probabilistic score.

### Calibration and Robustness

- expected calibration error where appropriate,
- interval coverage and sharpness,
- out-of-distribution detection or risk-coverage curve,
- performance by held-out factor and severity.

### Control and Planning

- task success rate,
- final goal error,
- completion time and action count,
- control effort or energy proxy,
- replanning and recovery success.

### Safety

- constraint violation rate,
- false-safe and false-stop rates,
- minimum safety margin,
- emergency intervention count.

### Transfer and Deployment

- simulation-to-hardware degradation,
- held-out embodiment performance,
- adaptation data and steps required,
- inference latency, throughput, peak memory, and model size.

## 12. Compute and Storage Planning

The exact requirement must be measured after selecting the architecture and
benchmark. Early experiments should fit on a single modern GPU when possible.

Track separately:

- checkpoint weight size,
- optimizer and gradient memory,
- activation memory by batch and horizon,
- trajectory storage,
- simulator throughput,
- training wall-clock time and energy estimate,
- runtime latency on target edge and server hardware.

Do not scale parameter count until data-scaling and model-scaling experiments
show that additional capacity improves held-out capability.

## 13. Sim-to-Real Safety Process

Before hardware execution:

1. Freeze and version the evaluated checkpoint.
2. Verify units, frames, timing, and action scaling.
3. Run replay, simulation, and adversarial safety tests.
4. Enforce independent actuator, workspace, collision, and force limits.
5. Start with low energy, low speed, and conservative workspace bounds.
6. Require an emergency stop and human supervision.
7. Log commands, observations, model predictions, uncertainty, and overrides.
8. Stop expansion when prediction error or uncertainty exceeds the declared
   envelope.
9. Expand operating conditions only after a reviewed Gauntlet pass.

## 14. Artifact Layout to Create When Implementation Begins

The exact filenames may evolve through an architecture decision, but the
implementation should eventually contain:

```text
worldmodel/
  src/
    contracts/
    dynamics/
    uncertainty/
    planning/
    policy/
    adapters/
    safety/
    runtime/
  training/
    configs/
    datasets/
    losses/
    train.py
  experiments/
  evaluations/
  data/
    manifests/
  checkpoints/
  docs/
    rounds/
```

Large datasets and checkpoints should normally live in external artifact
storage and be addressed by versioned manifests rather than committed directly
to Git.

## 15. Evidence Required Before Claiming a Working Model

The project may claim a working first world-action model only when:

- the learned dynamics are action-conditioned rather than passive prediction,
- multi-step performance beats declared baselines on untouched test data,
- alternative actions yield measurably different and useful predictions,
- uncertainty is evaluated and changes at least one decision pathway,
- planning through predicted state improves a task metric,
- safety constraints affect execution,
- failures and negative cases are recorded,
- the checkpoint, dataset manifest, configuration, and evaluation are
  reproducible.

Claims of general physical reasoning, cross-embodiment transfer, or production
readiness require additional direct evidence and cannot follow from the first
benchmark alone.

## 16. Decisions Required Before Training Starts

We must decide together:

1. The first benchmark task.
2. The simulator and its licensing/deployment constraints.
3. The initial embodiment and action interface.
4. The exact state variables, units, and coordinate frames.
5. The train/validation/test and out-of-distribution splits.
6. The smallest baseline model and learned architecture.
7. Numerical Gauntlet thresholds.
8. Available training and target deployment hardware.
9. The first real robot or hardware path, if available.

These choices should be recorded before generating a large dataset or training
a large model.
# Implemented Transfer Training Slice (Round 11)

The first cross-embodiment training slice now supports declared embodiment
descriptors, source-only hyperparameter selection, frozen target testing,
few-shot target adaptation, specialist comparison, lineage-checked JSON
checkpoints, and an external JSON-lines simulator adapter. Hidden execution
parameters are excluded from model features. This is the concrete substrate
for the future code-free training workflow; it is not yet that workflow.

## Implemented Configuration-Driven Slice (Round 12)

One supported recipe can now be invoked entirely from a strict JSON project.
The platform owns dataset checks, training-only normalization, source-validation
selection, frozen target evaluation, baseline comparison, uncertainty and
safety gates, safe JSON checkpointing, artifact hashing, model/failure cards,
and eligibility decisions. This establishes local Platform Stage A. Dataset
conversion, arbitrary tasks, larger architectures, and external deployment
remain unimplemented.

## Implemented Virtual Runtime Slice (Round 13A)

The exported package now runs in a standalone process with complete artifact
verification, strict compatibility, independent safety ownership, shadow and
active modes, hash-chained telemetry, measured latency/RSS, candidate staging,
and rollback. The same contract controls the reference environment and
third-party PyBullet. Physical/HIL deployment, force and collision interlocks,
middleware timing, emergency-stop wiring, and hardware review remain open.

## Implemented Learned Belief Slice (Round 15)

A 33-feature temporal physics-residual estimator now learns from noisy,
missing, delayed, and conflicting structured measurements. Seven bootstrap
members and split-conformal scaling provide a calibrated risk radius; training,
normalization, selection, and calibration exclude test episodes. Across five
unseen corruption schedules it beats last-observation and analytical filters on
aggregate and improves oracle-relative action direction. Risk changes online
execution, but the current policy only matches 4/4 success while using 10.25
additional steps. Raw perception, real sensor calibration, hardware state
estimation, and general scene understanding remain outside the evidence.
