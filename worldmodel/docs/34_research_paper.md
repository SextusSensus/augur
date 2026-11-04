# A Unified World-Action Model for Physical Reasoning and Embodied Intelligence

> Working research manuscript. This document is a publication-oriented draft,
> not evidence that the proposed system has been implemented or validated.

## Manuscript Metadata

- **Provisional title:** A Unified World-Action Model for Physical Reasoning and
  Embodied Intelligence
- **Authors:** To be determined
- **Affiliations:** To be determined
- **Corresponding author:** To be determined
- **Target venue:** To be selected after the central contribution and evidence
  are established
- **Version:** 0.1 concept scaffold
- **Status:** Early implementation with preliminary synthetic results through
  Round 10; not submission-ready

## Abstract

World models and embodied policies are often developed as separate components:
one predicts how an environment evolves, while the other maps observations or
states to actions. We investigate a unified model system for physical-world
reasoning and embodied control that can be deployed across real robotic
hardware and virtual environments without requiring video generation or
three-dimensional scene generation as its primary objective. The proposed
system is intended to infer a task-relevant state, model action-conditioned
dynamics and causal structure, represent uncertainty and physical constraints,
and select embodiment-compatible actions through a shared internal
representation. This manuscript will formalize the model, state its assumptions,
compare it with relevant world-model and physical-AI research, and evaluate it
on reproducible robotic tasks. At this stage, the paper describes a research
direction only; quantitative claims will be added solely after experiments and
baselines produce direct evidence.

## 1. Introduction

### 1.1 Motivation

Robots operating in real environments must do more than recognize objects or
generate plausible motions. They must estimate the current physical state,
predict the consequences of interventions, reason about contact and constraints,
choose actions compatible with their bodies, and revise their beliefs after
observing the outcome. Virtual environments require many of the same reasoning
capabilities and offer a controlled setting for training, evaluation, and
interactive experiences.

This project studies whether these capabilities can be organized around one
shared world-action model rather than treating world understanding and embodied
action as unrelated systems. Visual generation may be useful in other world
models, but it is not a defining requirement here. The central object is a
predictive and decision-relevant representation of physical change.

### 1.2 Research Question

The primary research question is:

> Can one shared model learn task-relevant physical state, action-conditioned
> dynamics, uncertainty, and embodied action selection well enough to transfer
> between virtual environments and real robotic embodiments?

Supporting questions include:

1. What state representation retains the information required for prediction,
   causal intervention, planning, and control?
2. Which mathematical and physical inductive biases improve generalization and
   data efficiency without imposing incorrect dynamics?
3. How should embodiment-independent intent be translated into actuator-level
   commands for different robots?
4. How should model uncertainty influence exploration, planning, and safe
   stopping?
5. Which experiments can distinguish genuine world modeling from policy
   memorization or simulator-specific shortcuts?

### 1.3 Provisional Contributions

The following are research targets, not accepted contribution claims:

1. A formal definition of a unified world-action model for physical reasoning
   and embodied control.
2. A shared state representation spanning robot configuration, objects,
   geometry, contact, uncertainty, goals, and constraints.
3. An embodiment interface separating shared action intent from robot-specific
   torque, velocity, position, Cartesian, and gripper commands.
4. A training objective combining state estimation, action-conditioned
   prediction, causal consistency, constraint satisfaction, uncertainty
   calibration, and task performance.
5. A reproducible evaluation protocol covering simulation, real hardware,
   transfer, robustness, safety, and ablation studies.

These contributions must be revised or removed if implementation and evidence
do not support them.

## 2. Scope and Definitions

### 2.1 World Model

A world model is a learned or structured model that estimates task-relevant
state and predicts how that state changes under actions, events, and time. It
does not need to generate pixels, video, or three-dimensional scenes if its
internal state is sufficient for prediction and decision-making.

### 2.2 Physical AI and Embodied Intelligence

Physical AI concerns intelligent behavior constrained by physical dynamics,
sensing, actuation, safety, and embodiment. Embodied intelligence emphasizes
the closed loop between an agent's body, actions, observations, and environment.
In this work, the world model supplies predictive physical understanding, while
the embodied component uses that understanding to choose and execute actions.

### 2.3 Intended Deployment Boundary

The intended system should support:

- real robots and other controlled hardware,
- simulators and digital twins,
- virtual interactive experiences governed by explicit state and actions.

General software automation, text-only agency, and photorealistic media
generation are not primary evaluation targets unless later evidence shows they
are necessary to the central contribution.

## 3. Related Work

This section will be written from primary sources and must distinguish the
proposed contribution from prior work in:

- latent and predictive world models,
- model-based reinforcement learning,
- joint-embedding predictive architectures,
- robot foundation models and vision-language-action models,
- neural state-space and system-identification methods,
- differentiable physics and physics-informed learning,
- object-centric and relational representations,
- causal representation learning and intervention modeling,
- uncertainty-aware planning and safe control,
- sim-to-real and cross-embodiment transfer.

For every cited system, record its inputs, predicted targets, action space,
training data, embodiment assumptions, evaluation tasks, and demonstrated
limitations. A citation must not be used merely because its terminology sounds
similar.

### 3.1 Reasoning Transfer, Not Modality Transfer

Our use of frontier world-model research is deliberately selective. NVIDIA
Cosmos 3 combines reasoning, multimodal generation, simulation, and action;
Meta V-JEPA 2 learns predictive representations and later adds
action-conditioned robot planning; Google DeepMind Gemini Robotics-ER separates
high-level embodied reasoning from callable robot policies and tools; and
OMEGA-0 couples compact future-observation prediction to controller-compatible
whole-body action latents for concurrent humanoid locomotion and manipulation.
We use these systems to form hypotheses about predictive representation,
temporal and physical reasoning, planning, action abstraction, uncertainty,
success detection, safety, and closed-loop deployment.

We do not propose to reproduce their visual stacks. The initial model receives
structured state estimates and predicts state or outcome distributions rather
than pixels. Image encoders, video encoders, future-frame decoders,
photorealistic world generators, three-dimensional scene generators, and neural
renderers are outside the central method. If later deployments use cameras or
other high-dimensional sensors, those perception systems will be treated as
separately measured observation adapters.

OMEGA-0 is a particularly close architectural reference because it explicitly
avoids future-video reconstruction and instead predicts compact future
observation embeddings while generating executable action chunks. We transfer
that reasoning principle, not its modality stack: our core predicts explicit
physical state and outcome quantities from structured state and action, while
RGB/depth perception, visual-language features, and visual latent prediction
remain replaceable upstream adapters. Its whole-body action abstraction,
controller replay, and receding-horizon execution motivate future humanoid
experiments, but its reported real-world results are not directly comparable to
our present planar simulated evidence.

This distinction creates a falsifiable research question: whether the reasoning
benefits associated with recent world models can be retained when the learning
target is decision-relevant physical state and embodied action rather than
visual reconstruction or generation.

## 4. Problem Formulation

Consider a partially observed controlled dynamical system. At time \(t\), the
environment has an unobserved physical state \(x_t\), produces multimodal
observation \(o_t\), and receives embodied action \(u_t\):

\[
x_{t+1} \sim p(x_{t+1} \mid x_t, u_t, \xi),
\qquad
o_t \sim p(o_t \mid x_t),
\]

where \(\xi\) contains latent environment properties such as mass, friction,
compliance, actuator response, or other task-relevant parameters.

The model maintains a belief or latent state

\[
z_t = E_\theta(o_{\leq t}, u_{<t}, e, g),
\]

where \(e\) describes the embodiment and \(g\) describes the task goal. Its
action-conditioned dynamics predict a distribution over future states:

\[
p_\theta(z_{t+1:t+H} \mid z_t, a_{t:t+H-1}, e).
\]

A policy or planner selects an embodiment-independent action intent \(a_t\):

\[
a_t = \pi_\phi(z_t, g, c_t),
\]

where \(c_t\) represents physical, operational, and safety constraints. An
embodiment adapter maps this intent to a hardware-compatible command:

\[
u_t = A_e(a_t; q_t, \dot q_t, \mathcal{K}_e, \mathcal{L}_e),
\]

with joint state \((q_t, \dot q_t)\), kinematic structure \(\mathcal{K}_e\),
and actuator limits \(\mathcal{L}_e\).

The formalism must later specify state semantics, identifiability assumptions,
time discretization, coordinate frames, observability, stochasticity, and the
conditions under which transfer claims are valid.

## 5. Proposed Model

### 5.1 Shared State Representation

The state design should be evaluated for its ability to represent:

- robot morphology, joint state, pose, velocity, and actuator status,
- object identity, pose, geometry, motion, and physical attributes,
- relations, affordances, contacts, and interaction graphs,
- coordinate frames and transformations,
- goals, progress, costs, and constraints,
- observed, inferred, missing, and uncertain variables.

The final paper must state whether this representation is vector-based,
object-centric, graph-structured, token-based, continuous, discrete, or hybrid,
and justify that decision experimentally.

### 5.2 Perception and Belief Estimation

Describe how sensor observations become a temporally coherent belief state.
This section must cover multimodal fusion, missing observations, occlusion,
noise, temporal memory, and uncertainty calibration.

### 5.3 Action-Conditioned Dynamics and Causality

Describe how the model predicts changes caused by actions and separates those
effects from passive correlations. Required evaluation should include
interventions, unseen action parameters, changed physical properties, and
counterfactual predictions.

### 5.4 Planning and Policy

Specify whether action selection uses latent-space planning, model predictive
control, a learned policy head, sampling, optimization, or a hybrid. The
planner must be evaluated against policy-only and model-free baselines.

### 5.5 Embodiment Interface

Define the boundary between shared reasoning and embodiment-specific control.
The paper must state what transfers unchanged, what is adapted, and what must be
retrained for a new body.

### 5.6 Safety and Uncertainty

Uncertainty must affect behavior. The model should be able to gather more
information, choose a conservative action, reject an action, or stop when the
predicted risk exceeds an explicit threshold.

## 6. Learning Objective

The detailed division between engineered infrastructure and learned components,
including the staged training curriculum and evaluation gates, is maintained in
`35_build_and_training_specification.md`.

A provisional multi-objective formulation is:

\[
\mathcal{L} =
\lambda_{\text{state}}\mathcal{L}_{\text{state}} +
\lambda_{\text{dyn}}\mathcal{L}_{\text{dynamics}} +
\lambda_{\text{causal}}\mathcal{L}_{\text{causal}} +
\lambda_{\text{task}}\mathcal{L}_{\text{task}} +
\lambda_{\text{unc}}\mathcal{L}_{\text{uncertainty}} +
\lambda_{\text{safe}}\mathcal{L}_{\text{safety}}.
\]

Each term must later receive an exact definition, estimator, unit or scale,
optimization procedure, and ablation. Loss terms that do not improve a relevant
metric should not remain in the final model merely for conceptual appeal.

## 7. Experimental Methodology

### 7.1 First Benchmark Task

The initial executable benchmark uses planar reach and simplified contact-push
tasks over structured state and Cartesian velocity actions. Candidate future tasks are
reaching, planar pushing, or grasping. Selection should favor measurable
dynamics, meaningful interventions, reproducibility, and a credible path from
simulation to hardware.

### 7.2 Research Hypotheses

Initial falsifiable hypotheses should include:

- explicit action-conditioned prediction improves control under changed object
  or environment dynamics,
- calibrated uncertainty reduces unsafe or invalid actions under partial
  observation,
- the shared representation transfers more effectively than an
  embodiment-specific baseline,
- selected physical inductive biases improve sample efficiency or out-of-
  distribution prediction.

Each hypothesis requires a predefined metric, comparison, statistical test or
confidence interval, and rejection criterion.

### 7.3 Baselines

At minimum, compare against:

- a task-relevant scripted or heuristic controller,
- a model-free learned policy,
- a predictive model without the proposed shared or physical structure,
- an oracle or simulator-ground-truth reference where feasible,
- relevant published methods when reproducible implementations exist.

### 7.4 Metrics

Report metrics appropriate to each claim, potentially including:

- state and multi-step prediction error,
- contact-event and success prediction accuracy,
- uncertainty calibration and negative log-likelihood,
- task success and completion time,
- control effort, energy, path length, or intervention cost,
- constraint violations and unsafe-action rate,
- sim-to-real and cross-embodiment performance degradation,
- sample efficiency and inference/control latency.

### 7.5 Ablations

Ablations should isolate the contribution of dynamics learning, physical
structure, uncertainty, memory, causal/intervention data, embodiment encoding,
planning, and each material loss term.

### 7.6 Robustness and Generalization

Test variations in object geometry, mass, friction, initial state, observation
noise, occlusion, control delay, embodiment, goals, and environment layout. Test
sets must be separated from development cases and must not be silently tuned.

### 7.7 Statistical Reporting

Report task counts, random seeds, independent runs, central tendency,
dispersion, confidence intervals, failure counts, and all exclusion rules.
Practical effect size matters in addition to statistical significance.

## 8. Results

### 8.1 Preliminary One-Step Synthetic Dynamics

Round 08 evaluates a 34-parameter physics-residual ridge model on the frozen
Round 07 episode split. The model is fitted on 26 episodes, regularization is
selected on 6 validation episodes, and the final comparison uses 4 test
episodes (48 transitions).

| Model | Test position RMSE (m) | Relative to learned |
| --- | ---: | ---: |
| persistence | 0.047634 | 13.13x |
| analytical kinematic prior | 0.027505 | 7.58x |
| learned physics residual | **0.003628** | 1.00x |

The learned result is action-conditioned: within-task action permutation raises
RMSE to 0.021186 m (5.84x). A new-seed same-distribution diagnostic obtains
0.004408 m RMSE versus 0.033767 m for the analytical prior. These results
support only a narrow claim that learned residual structure corrects the
benchmark's misspecified contact prior.

The analytical model remains exact on reach, while the shared learned residual
introduces 0.000470 m reach RMSE. This negative result motivates future
structure or gating ablations. No uncertainty, long-horizon, embodiment
transfer, or real-world result is yet available.

Results are generated by `experiments/08_learned_dynamics_harness.py` and
recorded in `data/round-08-learned-dynamics.json`; the selected checkpoint is
`checkpoints/round-08-residual-v0_1.json`.

### 8.2 Preliminary Multi-Step Prediction And Calibration

Round 09 fits nine episode-bootstrap residual models and calibrates radial
prediction intervals on validation rollouts. On 48 autoregressive test points,
the learned ensemble obtains 0.069110 m all-horizon RMSE, compared with 0.128560
m for the analytical open-loop prior and 0.332658 m for persistence. RMSE stays
below the predefined 0.03 m useful limit through horizon six, then grows to
0.151129 m by horizon twelve.

The empirical test interval coverage is 89.583% against a 90% operational
target. Coverage at horizon twelve falls to 75%, so the intervals cannot be
interpreted as long-horizon safety guarantees. Under a controlled four-times
action-velocity shift, the detector obtains 0.998264 AUROC and expands mean
interval radius by 3.105x.

An engineered structured belief filter maps exact, noisy, missing, and
conflicting observations to distinct execution dispositions. These results
support narrow multi-step and decision-relevant uncertainty claims only. They
do not establish calibration under real sensor/dynamics shift or learned belief
estimation.

Artifacts are `data/round-09-probabilistic-rollout.json` and
`checkpoints/round-09-ensemble-v0_1.json`.

### 8.3 Preliminary Closed-Loop Planning

Round 10 applies three-step receding-horizon beam search to the Round 09
ensemble. The learned planner completes all four held-out episodes with zero
safety violations. Reactive, direct analytical, and search-matched analytical
MPC each complete only the two reach episodes (50% success), while twenty
seeded random runs complete none.

| Controller | Success | Mean final distance (m) | Safety violations |
| --- | ---: | ---: | ---: |
| learned MPC | **100%** | **0.018731** | **0** |
| reactive | 50% | 0.222050 | 2 |
| direct analytical | 50% | 0.209653 | 2 |
| analytical MPC | 50% | 0.214801 | 2 |
| random | 0% | 0.771438 | 0 |

Analytical MPC shares the learned planner's search horizon, beam width,
candidate generator, score, workspace gate, control limits, and execution
budget. Replacing only the transition/uncertainty model causes both push tasks
to fail, providing an initial controlled indication that the learned world
model contributes to planning rather than merely supplying a common search
wrapper.

The sample contains only four deterministic test episodes, the contact-recovery
proposal is engineered, and the evaluator shares the synthetic generator
family. These results are preliminary and cannot support general robotics or
sim-to-real claims. The artifact is
`data/round-10-model-based-planning.json`.

## 9. Discussion

Interpret what the experiments establish, what they do not establish, and
whether improvements arise from genuine predictive structure, additional model
capacity, additional data, or evaluation-specific choices.

## 10. Limitations, Safety, and Broader Impact

The final manuscript must address:

- distribution shift and model exploitation,
- compounding prediction error,
- uncertain or unmodeled contact dynamics,
- sensor and actuator failure,
- unsafe transfer from simulation to hardware,
- computational and data requirements,
- scope limits on autonomy and deployment,
- potential misuse and human oversight requirements.

No hardware experiment should depend solely on learned safety predictions when
independent control limits or emergency stops are available.

## 11. Reproducibility Statement

The publication package should include:

- source code and exact dependency versions,
- model and optimizer configurations,
- training and evaluation seeds,
- dataset provenance and licenses,
- simulator and hardware specifications,
- calibration and control frequencies,
- checkpoint-selection rules,
- evaluation scripts and raw result artifacts,
- sufficient instructions to reproduce every reported table and figure.

The intended public training interface is configuration-driven: external users
should be able to import canonical trajectories, train supported adapters or
models, reproduce evaluations, and export self-describing packages without
modifying research code. The detailed platform and open-data requirements are
maintained in `36_self_service_training_platform.md`.

### 11.1 Self-Service Adaptation and the Open-Data Research Loop

The proposed system separates scientific implementation from downstream
adaptation. For a supported embodiment, task, action interface, and dataset
schema, a user should supply trajectories, confirm their units, coordinate
frames, timing, action semantics, goals, and operating limits, select a
versioned recipe and compute target, and initiate training. The user should not
need to derive the dynamics equations, implement model components or losses,
write optimization and calibration loops, construct data splits, or recreate
the evaluation harness. Those elements are versioned parts of the research
artifact and remain subject to the same reproducibility and acceptance gates.

This boundary makes community training and open-source data complementary.
Datasets, declarative mappings, embodiment descriptions, task definitions,
recipes, checkpoints, and evidence reports can be contributed and versioned
independently while interoperating through canonical state, action, trajectory,
and evaluation contracts. A contribution is admitted only when its provenance,
license, physical semantics, split isolation, coverage, and benchmark behavior
are validated. Dataset scale alone is not evidence of physical validity or
generalization.

The resulting research loop is:

```text
collect or import -> canonicalize -> validate -> train or adapt
-> evaluate on frozen gates -> package evidence -> contribute improvements
```

This is a design objective, not yet a general no-code result. Current evidence
supports one narrow configuration-driven recipe and guided workflow. A complete
claim requires independent users, independently sourced compatible data,
reproducible runs without source modification or developer intervention, and a
clear separation between `trained`, `evaluated`, `simulation-eligible`, and
`hardware-approved`. Hardware deployment additionally requires embodiment- and
site-specific safety validation outside the learned model.

## 12. Conclusion

This section will summarize only the contributions and limitations supported by
the completed evidence. It must not claim general physical intelligence from a
small set of benchmark tasks.

## References

References will be added from verified primary sources. The final manuscript
should use a consistent scholarly citation format and a bibliography generated
from a maintained source file if the paper is later converted to LaTeX.

## 2026-08-09 Experimental Note: Calibrated Closed Prediction

Round 120 applies a single source-selected scalar only to the learned correction
around the exact inertial reference. Gain `0.75` passes all eight preregistered
gates across 4,608 trajectories. At depth 10, joint held-out physical error,
normalized regret, and Spearman correlation are `0.36877`, `0.12164`, and
`0.52064`; the previously failed held-out-friction correlation rises from
`0.39532` to `0.51648`. This supports closed structured prediction and analytic
program ranking for the frozen planar simulator slice. It is not evidence of
realized controller improvement, perception, hardware safety, or deployment.

## 2026-08-09 Experimental Note: Realized Control Boundary

Round 121 evaluates full-horizon calibrated replanning over 7,680 realized
policy episodes. It improves over local, stationary, and idle policies on all
four partitions, but fails the preregistered old-fixed comparison on held-out
friction. Two matched diagnostics prevent a convenient but unsupported repair:
Round 122 finds no association between reduced switching and success, and Round
123 shows that replanning has lower mean cost than commitment when the predictor
and initial decision are identical. The remaining advantage is specific to the
older predictor-policy combination. Thus accepted closed prediction has not yet
become accepted realized controller authority.

## 2026-08-09 Experimental Note: Missing Passive Dissipation

Rounds 124-125 trace the remaining controller failure to a physical-model
omission rather than a policy heuristic. The constant-velocity inertial anchor
predicts `0.15342 m/s` terminal speed for held-out-velocity idle trajectories
that realize approximately `2.6e-6 m/s`. This error makes active correction look
preferable to passive settling. The finding motivates a dimensioned exponential
decay reference for quiescent chunks, selected on source data and tested without
altering active-action dynamics or transfer thresholds.

Round 126 tests that intervention with source-only rate selection. Exponential
decay at `1.0 s^-1` reduces worst-depth source idle error by `31.19%` relative
to the zero-rate control while preserving exact active predictions and passing
all closed physical and ranking authorities on source and three transfer
partitions. This is predictive evidence only; realized control remains an open
claim.

Round 127 improves realized cost on all four partitions but remains slightly
worse than the older fixed policy on held-out friction. A frozen-record audit
attributes most positive residual gap to the positive-lateral target, whereas
the reflected negative-lateral target strongly favors the repaired controller.
This motivates an explicit reflection-equivariance audit before further model
or controller modification.

Rounds 129-130 perform that audit and close the action-program interface. The
objective is exactly reflection symmetric, whereas model reflection RMSE is
`0.10782` compared with `0.03027` in the four-step simulator substrate. Three
programs lack reflected counterparts; adding their exact mirrors yields a
fifteen-program closed suite but does not improve selection equivariance. The
next falsifiable hypothesis is therefore model-level group averaging under
unchanged source and transfer authority gates.

## Appendix A. Claim-to-Evidence Ledger

| Claim | Hypothesis | Experiment | Baseline | Metric | Artifact | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Structured world-action runtime improves task performance | Rounds 10, 13, 14 | frozen reach/push closed loop | reactive, random, analytical, analytical MPC | success, distance, steps, safety | `data/round-14-broad-evaluation.json` | baseline-beating virtual support |
| A learned residual corrects misspecified one-step contact dynamics | Round 08 | frozen reach/push split | persistence and analytical prior | position RMSE | `data/round-08-learned-dynamics.json` | narrow synthetic support |
| Probabilistic residual dynamics provide useful bounded rollouts and calibrated uncertainty | Round 09 | frozen multi-step reach/push rollouts | persistence and analytical open-loop prior | horizon RMSE, coverage, OOD AUROC | `data/round-09-probabilistic-rollout.json` | narrow synthetic support through horizon six |
| Learned probabilistic dynamics improve closed-loop planning | Round 10 | four frozen reach/push episodes | reactive, random, direct analytical, search-matched analytical MPC | success, distance, steps, safety violations | `data/round-10-model-based-planning.json` | preliminary narrow synthetic support |
| Embodiment conditioning improves generalization | Round 11/14 | held-out embodiment and five fresh seeds | unconditioned residual model | position RMSE | `data/round-14-broad-evaluation.json` | synthetic multi-seed support |
| Uncertainty changes safe behavior | Rounds 09/10/14/15 | missing/noisy belief, learned corruption inference, OOD gates, latency/workspace faults | filters and ungated behavior | coverage, AUROC, dispositions, safe stops | Round 09, 10, 14, and 15 evidence | structured virtual support; no hardware |
| Shared representation transfers across embodiments | Round 11/14 | three embodiments, reference and PyBullet | specialist and unconditioned models | RMSE, adaptation, success | Round 11 and 14 evidence | structured virtual support |
| Learned temporal belief improves structured state inference | Round 15 | five unseen corruption schedules | last observation and analytical propagation | RMSE, coverage, action direction, closed-loop success/cost | `data/round-15-learned-belief.json` | aggregate synthetic support; regime and efficiency negatives |
| External consequence queries improve one-step decisions | Round 16 | 24 seeded reach/push consequence tasks | analytical unit-gain heuristic | actual goal distance, unsafe selection, latency | `data/round-16-external-ai-multi-actor.json` | controlled structured support |
| Revisioned shared state reduces coordination waste | Round 16 | 24 three-actor episodes, 12 failures | stale private views with reconciliation | completion, conflicts, rework, handoff preservation | `data/round-16-external-ai-multi-actor.json` | engineered single-graph-family support |
| Learned graph context improves assignment ranking | Round 17 | source graph families and held-out safety interruption | cost-only, stale-private, full-state oracle, context ablation | accuracy, regret, cycles, conflict, rework, safety | `data/round-17-learned-collaboration.json` | narrow feature-aligned synthetic support |
| Declarative conversion preserves training semantics | Round 18 | vendor-style CSV in cm/cm-s/ms | direct canonical dataset | semantic error, metric difference, deterministic digest, refusal cases | `data/round-18-external-dataset-onboarding.json` | exact format-mechanism support; no independent data |

## Appendix B. Manuscript Quality Gate

Before this manuscript is described as submission-ready, verify that:

- the central novelty is precise and differentiated from prior work,
- every contribution claim has direct experimental evidence,
- equations define all variables and assumptions,
- baselines are strong, fair, and reproducible,
- ablations isolate the proposed contributions,
- evaluation includes failures and out-of-distribution conditions,
- statistical reporting is complete,
- citations have been checked against primary sources,
- limitations are concrete rather than ceremonial,
- artifacts reproduce every table and figure,
- the title, abstract, discussion, and conclusion do not exceed the evidence.
# 2026-08-08 Experimental Note: Cross-Embodiment Transfer

Round 11 adds evidence that a 50-parameter descriptor-conditioned dynamics
model trained on two synthetic embodiments transfers zero-shot to a held-out
third embodiment at 0.005460 m RMSE, versus 0.014834 m without embodiment
conditioning. Full target adaptation reaches 0.002335 m; a target-only oracle
reference reaches 0.000267 m. The non-monotonic few-shot curve is reported in
full. A process-isolated simulator reproduces six family/task cases exactly,
but this is reference-law equivalence—not third-party simulation or sim-to-real
validation. See `rounds/11_cross_embodiment_transfer.md` for protocol details.

## 2026-08-08 Experimental Note: Reproducible Training Interface

Round 12 operationalizes the compact transfer experiment as a strict
configuration-driven local workflow. A clean CLI run validates canonical data,
fits and selects without target-test leakage, evaluates baseline, uncertainty,
and safety gates, and exports a hashed self-describing package. Relocation of
identical data preserves run identity and produces byte-identical weights and
evaluation. A deliberately impossible RMSE gate demonstrates that completed
training is not equivalent to acceptance or deployment eligibility. This is
one fixed Stage-A recipe, not evidence for arbitrary no-code dataset onboarding
or production deployment.

## 2026-08-09 Experimental Note: Independent Runtime And PyBullet

Round 13A loads the exported package in a standalone process that imports no
project implementation, verifies every artifact hash, and independently
enforces runtime safety. Four held-out reference trials and four third-party
PyBullet trials succeed with the frozen checkpoint. PyBullet push execution is
roughly twice as long, exposing a material contact-domain cost. Shadow mode,
hash-chained telemetry, latency/workspace safe stops, corrupt-package refusal,
and verified rollback pass. This supports virtual deployment architecture, not
hardware or production safety.

## 2026-08-09 Experimental Note: Frozen Broad Evaluation

Five unseen seeds contribute 60 test episodes and 710 transitions without
retraining. Conditioned aggregate episode RMSE is 0.003549 m versus 0.009518 m
unconditioned. The source-calibrated interval covers 79.72% of fresh-seed steps,
below its nominal 90% target. Across all twelve held-out embodiment/task
episodes, the frozen runtime succeeds 12/12 in the reference process and 12/12
in PyBullet; reactive control succeeds 6/12 and incurs six workspace
rejections. The spherical-contact descriptor ablation falls from 6/6 to 0/6
PyBullet pushes. Wilson intervals remain wide, and no hardware or matched
frontier benchmark evidence exists.

## 2026-08-09 Experimental Note: Learned Temporal Belief

A seven-member, 476-parameter physics-residual ensemble is trained on mixed
structured observation corruption and evaluated on five unseen schedules.
Aggregate RMSE is 0.03470 m versus 0.06071 m for the last observation and
0.05390 m for analytical propagation; aggregate interval coverage is 88.33%
against a 90% target. Learned action-direction error is 87.43% of the stronger
filter baseline. Under online combined corruption, risk changes estimator or
speed decisions and preserves 4/4 closed-loop success, but requires 10.25 more
steps and has slightly worse final distance. Clean noise slightly favors both
filters, while burst missingness strongly favors analytical propagation. These
results support hybrid learned/physics belief inference, not universal learned
state-estimation superiority.

## 2026-08-09 Experimental Note: External And Shared-State Integration

A process-external advisory client evaluates caller-supplied candidate actions
through the verified runtime. Across 24 controlled one-step tasks, its selected
actions attain 0.007321 m mean actual goal distance versus 0.019425 m for an
analytical unit-gain heuristic, a ratio of 0.3769, with zero unsafe selections.
In a separate 24-episode three-actor benchmark, both revisioned shared state and
stale private views eventually complete every task. Shared state incurs zero
conflicts and zero lost-progress rework; private views incur 36 conflicts and
4.6 rework. All 12 failure handoffs preserve the declared context. This is
evidence for controlled engineered integration, not learned collaboration,
distributed consensus, diverse work graphs, or physical multi-robot operation.

## 2026-08-09 Experimental Note: Learned Collaboration Ranking

A 20-parameter pairwise ranker is selected over a 481-parameter fixed-feature
alternative using complete-graph validation splits. It attains 99.94% source-
family test assignment accuracy. Across three sets of 100 held-out safety-
interruption graphs it completes 100%, makes zero unsafe assignments under hard
feasibility masks, and accumulates 0-0.001929 regret versus 1444.55-1566.87 for
the cost-only heuristic. Removing graph-context features drops assignment
accuracy to 78.83% and adds 150.55 regret units. The supervision utility and
features are co-designed, and accuracy saturates with only 25 episodes per
family; the evidence therefore supports compact rule recovery, not broad
learned social or multi-robot intelligence.

## 2026-08-09 Experimental Note: Declarative Dataset Conversion

A strict declarative mapping converts 108 episodes and 1,289 transitions from
vendor-style CSV columns and centimetre/millisecond units into canonical typed
records. Position, velocity, model RMSE, baseline RMSE, calibration, coverage,
and acceptance metrics match direct canonical training exactly. Output remains
byte-identical after relocation and through the CLI; ten invalid mapping,
numeric, continuity, leakage, license, and checksum cases fail before training.
The fixture is mechanically derived from the canonical dataset, so the result
supports conversion correctness and platform integration—not independent data
validity or usability.

## 2026-08-09 Experimental Note: External Multi-Horizon Reasoning

Using the pinned public Push-T keypoint trajectories, an action-conditioned
autoregressive model remains better than matched action ablation and persistence
through horizons 1, 2, 4, and 8 without reading future observations. Dynamic
endpoint RMSE nevertheless grows by 6.17x from horizon 1 to horizon 8, and the
large teacher-forced/autoregressive gap identifies compounding state-distribution
drift. A horizon-specific direct endpoint model reduces horizon-8 all-window
RMSE from 15.083 to 14.589 and dynamic RMSE from 17.826 to 16.654.

Finite-sample split-conformal intervals reach 89.70% and 89.71% test marginal
coordinate coverage at a nominal 90% for horizons 4 and 8. Complete 16-coordinate
endpoint coverage is only 68.88% and 66.42%. Moreover, interval width has weak
negative Spearman association with realized sample error, and a deterministic
action stress changes leverage by less than 0.10%. Thus the evidence supports
global marginal calibration but not reliable sample-wise failure prediction,
joint-state coverage, or out-of-distribution detection. All values remain
source-native on one simulated task; no causal, physical, or hardware claim is
made.

## 2026-08-09 Experimental Note: Discriminative Risk and a Failed Shift Assumption

A risk-only layer leaves the horizon-8 endpoint predictor frozen and selects
among leverage, episode-ensemble, local-residual, and learned log-residual
scales using episode-disjoint risk-fit and risk-selection data. The selected
16-neighbor local scale reaches 0.6584 test Spearman association with endpoint
error and 0.8902 AUROC for the worst error quintile, compared with -0.0895 and
0.3715 for the prior leverage scale. The lowest-risk half has RMSE 8.8916 versus
14.5886 overall, and marginal coordinate coverage is 91.27% at nominal 90%.

The preregistered round nevertheless fails 9/10. Only the high initial-state
norm tail is harder and receives higher uncertainty; high action-path and
roughness tails have substantially lower error and lower uncertainty than their
complements. The frozen gate incorrectly equated generic covariate extremity
with physical difficulty. No threshold is changed after inspection and no new
capability claim is accepted. The result motivates controlled mass, friction,
latency, contact, or embodiment shifts with genuine targets and preserves the
local method only as a candidate comparator.

## 2026-08-09 Experimental Note: Failed Latent-Mechanism Adaptation

An independent PyBullet protocol was extended with mass, friction, damping,
contact-radius, command-latency, and actuator-gain controls. Matched episodes
use four observed probe transitions and eight forecast commands. Mass and
friction produce exactly zero paired object-endpoint effect because the
quasi-static bridge uses zero gravity and clears object velocity after every
physics substep. Latency, radius, and gain produce mean paired effects of
0.01916 m, 0.06435 m, and 0.03496 m respectively.

Across all shifted regimes, the context-conditioned endpoint model has 0.04656
m RMSE versus 0.04612 m without context and 0.04554 m for a privileged
descriptor oracle. The Round 25 local residual uncertainty reaches only 0.140
Spearman and 0.599 worst-quintile AUROC, below leverage at 0.317 and 0.784.
The preregistered round fails 4/10. This demonstrates that exposing parameter
knobs does not establish a valid physical-mechanism benchmark. No system-
identification or transferable uncertainty claim is accepted; future work must
preserve velocity/impulse dynamics and expose structured contact and force
evidence before training.

## 2026-08-09 Experimental Note: Pre-Model Mechanism Audit

A separate PyBullet research substrate introduces gravity, plane support,
persistent velocity, structured contact force/impulse, compliance, and kinetic
energy. Across 450 matched trials, all seven tested parameter contrasts produce
endpoint changes above `1e-4 m`. Friction, compliance, geometry, latency, and
actuator gain also satisfy their preregistered directions. For example, high
friction reduces coast displacement from 0.29412 m to 0.01900 m, low contact
stiffness reduces peak force from 22.73 N to 5.18 N while increasing penetration,
and latency reduces realized pulse displacement from 0.16005 m to 0.10003 m.

The round fails 8/10 because two direction hypotheses do not hold. A kinematic
pusher imposes nearly equal low/high-mass pulse speed, and support friction makes
the selected damping terminal-speed endpoint numerically uninformative. Mass
and damping are excluded from subsequent learning claims. This pre-model audit
admits only five simulated mechanisms for a later context-identification study;
it is not learned physical reasoning or real-world validation.

## 2026-08-09 Experimental Note: Catastrophic Context Extrapolation

A context-conditioned ridge model is trained from diagnostic position,
velocity, contact, force, impulse, penetration, and command-response histories
over the five mechanisms admitted by the substrate audit. The dataset contains
630 process-external episodes with eleven exterior/composite test regimes.
Despite bounded simulator targets, the context model reaches combined held-out
position RMSE of 43,701.448 m because low-friction and high-gain diagnostic
features leave the source support. Persistence achieves 0.08098 m.

Leverage strongly ranks these failures (0.685 Spearman; 0.964 worst-quintile
AUROC) but produces extremely large intervals; local-neighbor uncertainty fails
to transfer. Thus out-of-support detection is useful only if coupled to
abstention or fallback before action dispatch. No mechanism-identification
claim is accepted. Future architectures must enforce physical reachability and
velocity envelopes before optimizing mean predictive error.

## 2026-08-09 Experimental Note: Catastrophe Containment Without Full Utility

A fail-closed wrapper applies fixed workspace, displacement, and velocity
envelopes plus a source-selection leverage threshold to the unchanged failed
context model. All 60 catastrophic forecasts are abstained to exact persistence,
zero implausible forecast reaches dispatch, and combined position RMSE falls
from 43,701.448 m to 0.043880 m versus 0.080982 m for persistence.

The round still fails 8/10. Combined velocity RMSE is 0.040982 m/s versus
0.040966 m/s persistence, and retained velocity error is 2.55% worse on the
same subset. The leverage threshold is 16.4 million and catches only half the
catastrophes; physical bounds provide the effective containment. This supports
quantity-specific authority and mandatory fallback research, not a trustworthy
model or deployment claim.
# Round 30 research note

## Round 42 research note

Force-bearing occurrence probability transfers with excellent discrimination,
proper-score improvement, and calibration. Conditional impulse magnitude and
conformal uncertainty fail under friction interpolation. Occurrence and force
magnitude therefore require separate epistemic authority in the world model.

## Round 43 research note

When isolated from the failed impulse head, the frozen occurrence component
passes an independent authority test with exact prediction reproduction, strong
proper-score and calibration results, and identity-enforced consumption. This
supports quantity-level epistemic separation: failure of interaction magnitude
does not erase valid evidence for interaction occurrence, but neither may the
latter lend authority to the former.

## Round 44 research note

Same-episode evaluation exposes a compositional failure hidden by separate
benchmarks. Position and calibrated occurrence transfer to the intervention
substrate, but the passive analytic velocity law becomes 37.7% worse than
persistence because chase commands cause new force transfer. Future action is a
causal transition variable, not optional metadata. A joint world-state contract
must therefore earn action-conditioned velocity authority before composition.

## Round 45 research note

A contact-probability-gated residual over passive mechanics resolves the shared-
episode velocity failure. The hybrid improves 76.8% over the best external
baseline, beats persistence for each active chase intervention, and converges to
the analytic passive result for idle and retract. This provides a concrete
learned-physics composition: analytic dynamics supplies the default transition,
while a learned causal correction activates under predicted interaction.

## Round 46 research note

The frozen learned-position, hybrid-velocity, and calibrated contact-occurrence
components retain simultaneous authority on identical intervention episodes.
Unseen-friction joint coverage is 100%, with 70.0% position improvement, 76.8%
velocity improvement, and contact AUROC 0.9933. Independent cryptographic
component and authority identities plus required-quantity consumption turn this
from coincident metrics into an enforced partial world-state contract.

## Round 47 research note

Persistent receding-horizon evaluation falsifies naive temporal reuse. The
frozen model remains accurate at the original boundary but fails after one
executed action despite exact re-observation: unseen position and velocity errors
become eight times their baselines, contact calibration collapses, and envelope
coverage falls to 21.7%. The failure identifies missing temporal state and
support semantics rather than open-loop accumulation. One-step authority cannot
be interpreted as Markov closure.

## Round 48 research note

An invariant-aware source box detects the temporal reference shift and rejects
all later steps, containing every unseen catastrophic transition. It nevertheless
misses two source velocity risks and covers only 91.7% of valid unseen step-0
states. The result separates temporal semantic detection from predictive risk:
one shared support region cannot supply quantity-specific epistemic validity.

## Round 49 research note

Quantity-specific causal dispatch resolves the shared-support failure without
broadening temporal authority. Passive commands select the independently
validated analytic velocity law; supported active commands retain the learned
hybrid; changed temporal semantics invalidate every quantity. This yields 100%
first-transition coverage, zero dispatched catastrophes, and containment or
repair of all 130 prior catastrophic cases while later steps remain invalid.

## Round 50 research note

A matched, time-consistent substrate resolves the representational defect exposed
by receding-horizon failure. The 22-dimensional state explicitly represents
robot-object relative configuration and velocity, previous/future intervention,
elapsed time, and recent contact history. Across 575 transitions, roles remain
balanced, recurrence reconstructs exactly, and untouched friction is isolated.
This establishes training eligibility, not Markov sufficiency or rollout
authority.

## Round 51 research note

Degree-2 residual state dynamics and a separate calibrated occurrence head earn
independent source-calibration and unseen-friction authority on the temporal
substrate. External position and velocity improve 51.0% and 47.9% over their
best baselines; contact achieves AUROC 0.9962 and ECE 0.0434. This supports the
candidate state's one-transition predictive sufficiency but does not establish
recursive closure.

## Round 41 research note

A fixed positive impulse threshold yields a balanced, intervention-sensitive
force-bearing contact target. Twenty-five geometric-only events demonstrate
that topological contact and force transfer are distinct physical quantities
that should be modeled separately.

## Round 40 research note

Matched future-action interventions produced balanced contact outcomes and
strong action effects, but geometric contact-point occurrence was not equivalent
to nonzero normal impulse. Contact reasoning must distinguish topology from
force transfer before classification or uncertainty training.

## Round 39 research note

A unified hybrid state forecast combines mechanism-robust learned position with
identity-bound analytic velocity under one support and validity contract. Both
quantities achieve full calibration and interpolation coverage with large gains
over persistence. This establishes state-transition authority on one simulated
task, not action or long-horizon authority.

## Round 38 research note

The context-only finite-difference velocity predictor earned explicit analytic
authority under the same validity contract as learned forecasts. This validates
a hybrid design principle: provenance is declared, but authority depends on
evidence, support, and physical containment rather than whether a component is
learned.

## Round 37 research note

Observable-region authority yielded source-local learned gains but failed on
intermediate-friction interpolation. This third residual-model failure supports
a hybrid architectural principle: analytically grounded physics can remain the
authoritative component where learned corrections lack transfer evidence.

## Round 36 research note

Leave-one-friction-out selection recovered external interpolation robustness but
reduced source gains below the authority threshold. The result suggests global
residual strength is too coarse: learned correction may require conditional
authority over observable dynamical regions, with physics retained elsewhere.

## Round 35 research note

A learned physics-residual head substantially improved source calibration but
degraded unseen-friction interpolation relative to physics. Observable range
support did not imply residual mechanism transfer. Robust candidate selection
must therefore approximate mechanism shift explicitly, for example through
leave-one-mechanism-out source validation.

## Round 34 research note

A balanced moving-boundary substrate restored velocity identifiability. Friction
produced monotonic deceleration, all evaluation splits remained inside
fit-derived support, and a context-only finite-difference physics baseline
substantially outperformed persistence. This supports learned residual research
against a physics baseline, not against an artificially weak stationary task.

## Round 33 research note

A velocity-specific residual head failed to earn authority: source-calibration
improvement over persistence was 0.30%, while source-selection errors exposed
severe feature-support instability. The negative result shifts the research
question from output-head choice to velocity excitation, split balance, and
dimensionally grounded dynamical baselines.

## Round 32 research note

A validity-aware partial forecast contract resolves the distinction between
abstention and fallback accuracy. Position estimates are authoritative on a
63.6% held-out subset and substantially outperform persistence there. Velocity
and rejected positions retain shape-compatible placeholders but are explicitly
invalid, and enforced consumers refuse them. This supports partial forecast
authority, not complete state or action authority.

## Round 31 research note

Invariant-aware feature exclusion restored calibrated coverage and materially
improved held-out position prediction, while quantity-specific authority kept
velocity on persistence. The round nevertheless failed because support-based
abstention selected a worse fallback on one source-calibration case. Epistemic
support and fallback superiority must therefore be validated separately.

Quantity-specific source validation authorized learned position but rejected
learned velocity under a preregistered 10% improvement margin. The full method
failed because maximum coordinate-wise standardized distance was dominated by
a constant diagnostic feature whose numerical scale floor amplified benign
split variation. This negative result motivates explicit treatment of
invariants and source-calibration coverage as requirements for epistemic
support estimators.

## Round 52 research note

A frozen teacher-forced audit tested whether the temporal model's aggregate
accuracy concealed transition-depth or action-history failures. Across 200
calibration and unseen-friction transitions, every depth retained independent
position and velocity advantage, contact AUROC was at least 0.9962 at role
level, and joint state-envelope success was at least 96%. Because the true state
was restored before every prediction, these findings support temporal
one-transition consistency but not recursive generative stability.

## Round 53 research note

Recursive substitution of predicted object state remained materially better
than constant-velocity persistence through five steps, including under unseen
friction. However, feature support declined at later horizons and unseen
horizon-4 contact calibration failed sharply. More fundamentally, recent force
and impulse history remained recorded oracle inputs because the model lacks an
impulse-magnitude output. We therefore treat the result as a bounded diagnostic,
not an autonomous rollout claim.

## Round 54 research note

A mechanism-worst-selected conditional impulse model repairs the transfer
failure observed in Round 42. On unseen friction it reduces RMSE by 23.25%
relative to the source-positive mean, improves Gaussian likelihood, and obtains
85.71% coverage for its nominal 90% interval. This authorizes the conditional
impulse factor, but not the joint contact-impulse recurrence required for closed
world-model rollout.

## Round 55 research note

Identity-bound contact and impulse materialization closes the two-step
endogenous history recurrence. Across 200 held-out transitions, the resulting
deterministic rollout generates every post-initial object, force, and impulse
input, retains per-horizon state advantage, and improves unconditional impulse
error under unseen friction. This supports bounded five-step recursive dynamics,
while a horizon-4 event-classification weakness and the absence of uncertainty
propagation limit broader planning claims.

## Round 56 research note

Matched action-only interventions show that the model nearly perfectly orders
genuine one-step effects, including on unseen friction. However, it invents
large contact-probability differences among simulator-tied noncontact actions.
This separates predictive ranking from causal equivalence: a model may identify
the strongest action while still expose spurious gradients that an optimizer
would exploit. We therefore withhold counterfactual and planning authority.

## Round 57 research note

A source-selected global effect gate preserves ordered rankings and repairs some
state ties, but fails contact equivalence and unseen false-effect control. The
failure exposes a structural mismatch: an intervention can affect velocity yet
remain a no-effect intervention for contact. Consequently, causal effect
authority must be factorized by predicted quantity rather than represented by a
single shared binary gate.

## Round 58 research note

Independent magnitude thresholds demonstrate that quantity-specific projection
is necessary but not sufficient. Impulse effects and equivalences transfer,
whereas position, velocity, and contact retain excessive false effects. Binary
contact projection reveals the cost sharply: one false causal classification
creates maximum equivalence error. The next estimator must learn paired causal
labels independently of its own predicted magnitude.

## Round 59 research note

Supervised paired-effect heads achieve perfect calibration classification and
strong unseen probability scores, but produce one external false effect on the
idle reference itself. This is an instructive boundary between learned causal
regularity and mathematical identity: `effect(a,a)=false` should not consume
statistical capacity or remain vulnerable to covariate shift. We withhold
authority pending invariant-bound inference.

## Round 60 research note

Binding learned effect classifiers to the algebraic reference-self no-effect
identity removes their sole external false positive without changing any
nonreference output. Untouched effect classification and all matched outcome
rankings become perfect, with exact causal equivalence. This demonstrates the
intended hybrid method: mathematics handles identities, while learned heads
model contingent nonreference physics.

## Round 61 research note

A dimensioned objective layer converts authorized causal outcomes into one-step
action utility without altering the world model. Model and matched simulator
select the same optimal action in all groups with zero regret and robust cost
sensitivity. Since fast chase dominates every audited condition, the evidence
supports objective binding and selection correctness but not diverse goal-
conditioned choice or multi-step planning.

## Round 62 research note

An oracle-only audit tests whether six dimensioned preference regimes create a
sufficiently diverse decision benchmark before fitting a goal-conditioned
model. Objectives alter behavior in every matched group and avoid a dominant
action, but the oracle optimum spans only fast chase and idle across 48
decisions. This negative result prevents a misleading selector experiment: the
current substrate tests an act-versus-wait threshold, not selection among
multiple physical strategies. Richer action mechanisms and state conditions
are required before goal-conditioned training.

## Round 63 research note

Matched expansion to seven commands and varied approach geometry produces six
distinct physical outcome signatures in every context, but not diverse optimal
decisions. A linear positive-displacement objective selects maximum effort when
progress dominates and no action when costs dominate. Thus outcome diversity is
necessary but insufficient for decision identification. Robotics objectives
must represent target states and constraints—such as terminal error, overshoot,
force limits, and clearance—to make controlled intermediate actions rational.

## Round 64 research note

A preregistered target-state utility applied to frozen physical outcomes yields
six oracle-optimal actions overall, compared with two under monotone progress.
Terminal displacement error and overshoot make cautious, steady, oblique, fast,
and idle interventions rational in different contexts. This supports a clean
architectural separation between predictive dynamics and explicit task
semantics, while leaving goal-conditioned model selection untested.

## Round 65 research note

A friction-blind polynomial outcome model transfers displacement, impulse, and
contact strongly and yields low goal regret, but fails the preregistered source
top-action gate. Most correctable errors prefer retreat to idle when a positive
gap makes both commands non-interacting. This illustrates how small continuous
regression errors can reverse discrete decisions near an equivalence boundary,
and motivates binding learned contingent physics to geometric invariants.

## Round 66 research note

An identity-bound geometric no-interaction projection corrects the Round 65
idle-versus-retreat reversals without refitting or altering any approaching-
action prediction. Source and unseen top-action accuracy rise to 80.00% and
77.78%, respectively, while physical errors also improve. The result supports
hybrid world models in which exact mechanics define invariant regions and
learned components represent contingent interaction dynamics.

## Round 67 research note

An exhaustive three-transition simulator tree establishes exact matched
branching and parent-child continuity, but applying one-step target contracts
does not yield a sufficiently identifiable planning benchmark. Small targets
favor idle prefixes and equivalent action orderings reduce unique plan margins.
This separates sequential physics from sequential task definition: valid
dynamics alone do not specify what makes one plan preferable over another.

## Round 68 research note

Horizon-scale objectives applied to the frozen physical tree produce six
distinct first actions overall and identifiable plans in every context. Adding
terminal velocity and scheduled intermediate progress resolves much of the
waiting and action-order ambiguity exposed by Round 67. This demonstrates that
temporal task semantics—not merely longer rollout—are necessary for meaningful
model-based planning evaluation.

## Round 69 research note

A source-only support audit prevents the one-step model from being silently
used as a recursive simulator. Supported local predictions remain accurate, but
coverage collapses after the root and the checkpoint lacks lateral position and
velocity state. This demonstrates that one-step decision competence does not
imply recursive world-model authority; both state completeness and sequential
support must be established independently.

## Round 70 research note

Sequential source training restores complete recursive outputs and full input
coverage, including contact-overlap states, but a shared unweighted multi-output
fit misses strict source accuracy bars. Because deep branches dominate the
dataset, aggregate selection obscures weaker root and quantity-specific
behavior. This motivates factorized heads and balanced physical-regime training
while preserving metadata-free inference.

## Round 71 research note

Independent heads and equal context-depth weighting greatly improve shallow
state prediction but reduce deep-state accuracy. This reveals that balancing
alone cannot represent the mixture of separated motion, contact onset,
sustained overlap, and post-impact dynamics. The next architecture should route
by observable physical regime rather than sequence depth or dataset identity.

## Round 72 research note

A deterministic geometry-and-motion router with source-trained regime experts
improves all calibration depths and most shallow transfer results. Impulse and
contact satisfy every recursive gate, but unseen depth-2 position and velocity
fall below persistence. Observable interaction class is therefore useful but
insufficient: memoryless geometric state aliases different consequences of
prior contact. The result motivates an observable temporal contact state while
rejecting hidden depth or simulator metadata as shortcuts.

## Round 73 research note

Conditioning each observable regime on one preceding transition reduces unseen
depth-2 position and velocity RMSE by 66.86% and 38.32% relative to the
memoryless model. Zero-history ablation materially reverses the improvement,
supporting transition history as a causal state variable. Position, impulse,
and contact clear all authority thresholds, while deep unseen velocity still
misses its persistence-relative margin. This motivates a bounded residual
velocity formulation rather than broader metadata or additional modalities.

## Round 74 research note

Regime-wise convex shrinkage clears the previously failed deep velocity margin
and preserves position, impulse, and contact exactly. Yet source-depth
preservation rejects the model because aggregate calibration velocity RMSE
degrades by 23.70%. This separates external improvement from robust selection:
preservation must be a source-side feasibility constraint, not a post-selection
observation.

## Round 75 research note

Exact enumeration under an aggregate source-depth constraint leaves 32 feasible
velocity scale vectors and selects a sparse intervention: only separating
motion is shrunk. This preserves source RMSE within 0.34%, improves unseen
depth-2 velocity RMSE by 22.20% over the temporal base, and clears all physical
authority thresholds. The result supports constrained inductive-bias selection
but remains teacher-forced because parent outcomes construct temporal state.

## Round 76 research note

Closing the transition loop exposes a sharp gap between local authority and
recursive world-model competence. Although every generated input remains in
range support, depth-2 position is worse than persistence and contact, impulse,
and velocity authority also deteriorate. Plan regret stays low despite modest
first-action agreement. The result identifies training-distribution exposure
bias as the next causal bottleneck.

## Round 77 research note

A single source-only dataset-aggregation pass does not stabilize recursion.
Generated-state mixing repairs closed impulse and partially improves source
position, but no mixture preserves teacher authority, and the refitted model's
new rollout distribution diverges from its static augmentation set. The result
motivates iterative on-policy aggregation with source validation and rollback
rather than a larger fixed mixture.

## Round 78 research note

Three regenerated on-policy source updates monotonically reduce closed-source
error while preserving source teacher metrics, demonstrating that iterative
aggregation addresses stale-state training. Transfer still fails severely,
showing that validation on refit contexts is insufficient. Robust update and
stopping selection must use held-source physical contexts rather than continued
optimization of the aggregate training environments.

## Round 79 research note

Leave-one-source-context-out evaluation rejects every iteration count and
selects rollback. On-policy updates greatly damage worst-fold teacher transfer,
while teacher-only fold models already miss absolute authority. This indicates
insufficient mechanism identification rather than only exposure bias. The next
model must infer episode-level physical properties from observable histories or
expand source mechanism coverage, without injecting simulator parameters.

## Round 80 research note

An analytic 16-coordinate episode fingerprint contains more friction signal
than geometry alone and degrades under label shuffling, but fails held-context
error and monotonic ordering. Because friction, gap, and lateral offset are not
factorially crossed, episode mechanics remain underidentified. This result
motivates controlled source-data expansion before latent-conditioned dynamics.

## Round 81 research note

A fully crossed friction-gap-offset design transforms the unchanged analytic
fingerprint into a strongly identifiable physical representation. Whole-
friction held error, untouched interpolation, monotonic ordering, and three
anti-confounding ablations all pass. This demonstrates that causal dataset
factorization is constitutive of system identification. The current fingerprint
is offline; an executable calibration prefix is required for deployment.

## Round 82 research note

Exhaustive source-only selection over 399 bounded causal prefixes finds that a
single 0.2-second active push is sufficient to recover the factorial dataset's
hidden-mechanism ordering. Whole-friction held validation and untouched
interpolation both outperform the preregistered thresholds, while idle and
geometry-only ablations fail strongly. This converts offline representation
identifiability into simulated online active system identification. It does not
yet establish that conditioning dynamics on the inferred representation
improves forecasts, recursion, planning, or control.

## Round 83 research note

Adding the causal fingerprint to an otherwise identical linear transition model
improves mean whole-friction validation and untouched interpolation, with a
positive shuffle ablation. The improvement is not uniform: one held mechanism
regresses, and a regression-style shared contact output fails balanced-accuracy
authority. The result supports the representation while rejecting the head
factorization. Continuous dynamics and contact occurrence require distinct
objectives and robust mechanism-level selection.

## Round 84 research note

Factorizing continuous mechanics from contact occurrence, adding bounded
state-latent interactions, and blending halfway with the observable baseline
converts Round 83's nonuniform benefit into robust authority. Every held
mechanism and untouched quantity improves, while a shuffled-latent ablation
confirms dependence on the identified episode physics. This establishes that a
short causal intervention can condition later teacher-forced physical
prediction; recursive predictive state remains unproven.

## Round 85 research note

With one observed calibration outcome and a fixed episode latent, the frozen
factorized model constructs its own child object state for a second post-probe
transition. It retains a roughly 20% advantage over the observable fallback
and a roughly 56% advantage over persistence on both source and untouched
mechanisms. This establishes short closed predictive recursion. The two-step
horizon is insufficient to characterize long-run stability or uncertainty
growth, so planning authority remains withheld.

## Round 86 research note

On a new ten-step program substrate, the causal-latent model retains a clear
advantage over its observable recursive counterpart, and source-calibrated
residual intervals transfer with 92% marginal coverage. Yet accumulated
absolute-position drift makes untouched horizon-10 error slightly worse than
persistence. This separates representation value from integration stability:
the latent remains informative, but unconstrained state accumulation is not a
long-horizon world model. Conservative anchoring is required before planning.

## Round 87 research note

A horizon-dependent anchor selected solely on source mechanisms converts the
Round 86 long-horizon rejection into robust ten-step authority. The selected
schedule retains at least 75% of recursive deviation from the last trusted
post-probe state and substantially outperforms both persistence and the
observable fallback on untouched mechanisms. This result identifies bounded
belief anchoring as an effective stability prior; it does not yet demonstrate
that the model can choose actions whose realized utility is superior.

## Round 88 research note

Direct terminal-cost ranking from the accepted closed predictor fails despite
strong aggregate state accuracy. First-choice agreement approaches chance,
rank correlation is near zero, and uncertainty propagation yields no feasible
positive-confidence selector. The result demonstrates a separation between
forecast calibration and decision calibration: counterfactual cost differences
require dedicated supervision and near-tie treatment rather than assuming that
lower marginal state error preserves ordering.

## Round 89 research note

A goal-independent correction of terminal displacement, velocity, and impulse
substantially improves program decisions while preserving physical semantics.
It remains below regret and ranking-correlation authority. The aggregate action
descriptor is invariant to temporal permutations that generate distinct
contact histories, identifying ordered program representation and factorized
interaction outcomes as the next architectural requirement.

## Round 90 research note

Exact temporal action encoding and factorized interaction outcomes improve
agreement, regret, correlation, and causal-latent dependence, confirming the
Round 89 diagnosis. Absolute physical-outcome regression nevertheless plateaus
below decision authority. Counterfactual ranking depends on pairwise,
goal-conditioned cost margins; the next layer should optimize those comparisons
directly while leaving the accepted physical predictor unchanged.

## Round 91 research note

Antisymmetric goal-conditioned pairwise learning nearly eliminates decision
regret on the untouched interpolation split and crosses the rank-correlation
gate. Yet causal-latent ablation leaves pairwise RMSE unchanged. This separates
predictive decision success from evidence of physical reasoning: a model can
rank this candidate set through correlated observable features without using
identified dynamics. The next experiment should use interventional ranking
contexts in which latent mechanisms change the optimal action while observable
program descriptors overlap.

## Round 92 research note

Bilinear causal-latent/action features restore decision dependence that was
structurally impossible in Round 91. On matched mechanism interventions, latent
ablation nearly doubles untouched regret, while observable features are exactly
invariant. The latent explains only 6.89% additional held-source pair-margin
accuracy, however. This suggests that a high-dimensional episode fingerprint
contains useful mechanism information but is statistically inefficient for
global pair regression. A physically structured bottleneck is the next test.

## Round 93 research note

Six named probe coordinates with mechanism/goal/action interactions improve
ranking, regret, and correlation while preserving exact intervention
invariance. Pair-error ablation reaches 9.801%, narrowly below 10%, although
decision-regret ablations are much stronger. Selecting regularization by regret
can choose a model that misses an independent scientific authority gate. Future
selection should enforce all source-computable constraints first and optimize
performance only among feasible candidates.

## Round 94 research note

Feasibility-first regularization selection resolves the Round 93 conflict
without changing representation or thresholds. The uniquely feasible model
crosses causal pair-error and goal-interaction criteria and generalizes to the
sealed mechanism interpolation split, where physical-latent ablation increases
regret by 152.17%. This establishes a narrow causal decision result: identified,
dimensioned dynamics improve fixed-program selection under matched physical
interventions. It does not establish closed-loop planning or control.

## Round 95 research note

Embedding the accepted fixed-program ranker in a supervised interaction loop
does not produce meaningful receding-horizon gains. Although causal ranking
still beats observable ranking, both are close to fixed execution and support
declines after state changes. This experimentally distinguishes an open-loop
program score from a Markov state-action value: time-consistent replanning
requires current relative configuration, velocity, remaining target, mechanism
belief, and cost-to-go training on the controller-induced state distribution.

## Round 96 research note

Multi-depth return regression establishes statistically meaningful dependence
on both current physical state and the causal mechanism fingerprint. It does
not preserve counterfactual action ordering. This repeats, at the feedback
level, the earlier distinction between average prediction and decision
calibration. A factorized goal-independent physical outcome target should reduce
objective entanglement and allow exact downstream recomputation of task cost.

## Round 97 research note

Goal-independent factorization reduces physical error substantially and restores
source ranking to its authority boundary. Explicit current state remains weakly
identified because behavior trajectories correlate state with depth and future
program. This is an experimental-design failure rather than evidence that state
is unnecessary. Identifiability requires matched intervention groups containing
different candidate futures from the same replayed physical state.

## Round 98 research note

Exact sibling replay and program crossing improve analytic regret, showing the
value of counterfactual data design. State dependence remains underidentified
because anchor history length is unique and progress is observed. This is a
specific proxy-variable failure: matching siblings within anchors is necessary
but insufficient when another feature identifies the anchor between groups.
Same-depth history interventions are required.

## Round 99 research note

Holding progress constant across distinct histories raises current-state
ablation degradation from roughly 4% to 31%, confirming that prior failures were
caused by a depth proxy. The mechanism interaction block becomes harmful under
the smaller crossed design, indicating unequal statistical complexity rather
than absence of mechanism signal. Block-specific regularization is the next
falsifiable architectural correction.

## Round 100 research note

Block-specific regularization improves aggregate physical error but cannot make
state and mechanism jointly necessary. Per-coordinate diagnostics indicate
heterogeneous causal structure: state explains kinematic evolution, whereas
mechanism information is most useful for accumulated interaction impulse.
Quantity-specific heads are therefore a physical modeling requirement rather
than an optimization convenience.

## Round 101 research note

Composing a state-conditioned kinematic baseline with mechanism-conditioned
velocity and impulse outputs makes both information sources causally necessary:
their paired ablations increase error by 24.34% and 12.57%. Nevertheless,
candidate ranking deteriorates despite 0.2125 untouched aggregate physical
error. This separates two objectives that earlier rounds conflated. Absolute
outcome prediction captures the broad physical manifold, whereas control needs
accurate local intervention contrasts among sibling futures from one state.
Future training should combine an absolute physical loss with a paired
within-state effect or ordering loss; ranking must remain independently audited.

## Round 102 research note

Antisymmetric sibling-residual supervision reduces source and untouched regret
by approximately 23% and 17% relative to Round 101, respectively. The learned
per-candidate residual representation guarantees exact cycle consistency, but
the full state–mechanism expansion is counterproductive under held-friction
evaluation. This indicates that absolute dynamics and local intervention
contrasts require different inductive biases. A compact contrast basis grounded
in relative kinematics, action impulse, contact opportunity, and selected
mechanism interactions is the next falsifiable model, while the absolute
quantity-specific predictor remains the physical anchor.

## Round 103 research note

Replacing generic polynomial features with dimensioned command and contact
contrasts reduces untouched normalized decision regret to `0.09978`. This is
the strongest same-depth local-decision result so far, but mean rank correlation
remains `0.17631`. State interactions degrade held-friction pair error despite
the smaller basis. The likely limitation is effective sample diversity rather
than nominal pair count: 7,920 pairs are deterministic combinations of only 120
source anchor states, four per context. Pair counts do not substitute for
independent state interventions. The next experiment expands equal-depth anchor
coverage while holding the representation fixed.

## Round 104 research note

Tripling equal-depth histories preserves strong selected-action regret but does
not create the intended dynamic-state diversity. The identification probe is a
causal intervention itself; allowing its terminal scene to initialize the task
experiment entangles mechanism observation with state generation. This causes
many later histories to operate after contact has been lost. A modular world
model requires an explicit boundary: infer the episode mechanism from one
trajectory, reset the environment, then condition independent task-state
interventions on that inferred latent.

## Round 105 research note

Explicit episode isolation converts a nominally large but dynamically degenerate
dataset into one satisfying every state-coverage criterion. This validates the
modular identification–prediction boundary. Remaining dependence is weak under
a linear Cartesian interaction basis. Contact transitions are nonsmooth and
coordinate-relative: signed surface gap, radial approach velocity, tangential
slip, cumulative commanded closure, and time-to-contact are more appropriate
state variables than raw Cartesian outer products.

## Round 106 research note

Piecewise contact geometry raises state dependence from `0.25%` to `6.21%` and
untouched Spearman from `0.22281` to `0.34558`, while preserving low regret.
This supports the chosen physical coordinates. The remaining mechanism failure
is structurally interpretable: a mechanism parameter cannot affect a local
contrast independently of both current contact state and the prospective
action. Sparse products such as dissipation times radial velocity and closure,
or action tracking times gap-closing opportunity, are required.

## Round 107 research note

Sparse mechanism–state–action products yield only marginal dependence gains,
and the smallest closure family with the strongest three-way penalty is selected.
The failure is causal design rather than algebraic order. Current state varies
as a consequence of both prior commands and mechanism, so the learner can use
state as a proxy for mechanism or vice versa. Exact cross-mechanism interventions
must hold robot/object geometry and candidate action fixed while changing the
identified surface dynamics.

## Round 108 research note

Direct geometry crossing yields high untouched rank correlation, but the settle
step invalidates the intended intervention. At or near contact, even zero-command
simulation evolves penetration, pose, and velocity according to friction. This
illustrates that experimental “preprocessing” is part of the causal graph.
Exact controlled states must be consumed immediately after initialization, with
their canonical specification used as the pre-state contract.

## Round 109 research note

Immediate branching achieves exact cross-mechanism state identity and preserves
high untouched ordering. The apparent mechanism-independence is partly an audit
artifact: the correction head is downstream of a mechanism-conditioned absolute
model, so removing mechanism only downstream cannot measure total necessity.
Composed models require composed ablations. Both upstream baseline and downstream
residual must be refit without the variable under identical folds.

## Round 110 research note

Whole-system ablation changes the scientific conclusion: state and mechanism
removal increase final paired physical-effect error by `14.55%` and `13.36%`.
Both signals are causally necessary in the exact crossed-state slice. Ranking
still narrowly misses source regret despite strong untouched ordering. A
goal-independent world model can incorporate decision relevance during training
by weighting physical sibling equations using a fixed analytic objective suite,
without conditioning inference on any particular goal.

## Round 111 research note

Analytic relevance weighting preserves causal dependence but degrades source
ranking. Large cost-separation pairs already dominate decision consequences and
do not need additional statistical weight; doing so sacrifices broad physical
fit. The remaining narrow regret miss may instead reflect shrinkage of the
learned residual toward the absolute baseline. A scalar gain provides a direct,
goal-independent calibration test.

## Round 112 research note

Source-only scalar calibration selects gain `0.5` and changes the conclusion:
source regret falls to `0.12617`, while untouched regret and rank correlation are
`0.08606` and `0.66574`. Whole-system state and mechanism degradations remain
above ten percent. Thus the earlier miss was consistent with residual amplitude
miscalibration rather than missing goal inputs or insufficient decision
weighting. The result remains an offline, simulator-bounded finding over
stationary controlled states and is not evidence of general embodied control.

## Round 113 research note

Velocity-at-creation provides a clean dynamic intervention: initial motion is a
state variable, not a mechanism-dependent consequence of preprocessing. With
architecture and calibration frozen, the estimator passes physical and ranking
authority on held-out velocity, held-out friction, and their joint intersection.
Whole-system ablations continue to identify both state and mechanism. This
supports bounded dynamic-state transfer but remains offline; realized control
benefit under recursive observation and actuation is untested.

## Round 114 research note

Goal-external physical ranking and independent supervised dispatch operate as
designed, and observed velocity yields a small consistent benefit over forcing
stationarity. Nevertheless, local four-step model-predictive control does not
dominate a fixed ten-action program under joint transfer. The mismatch is
temporal: ranking truncates candidate consequences before their corrective tail.
A legitimate world-model controller must recursively propagate predicted pose,
velocity, and impulse through the remaining program rather than repeatedly
optimizing an isolated prefix.

## Round 115 research note

Recursive horizon completion worsens rather than repairs control. Although each
transition uses the same accepted physical model, its own outputs become later
inputs, creating a distribution not covered by the observed-state experiment.
The resulting policy overselects idle and loses even to idle on source. This
distinguishes one-branch dynamic transfer from recursive world-model authority:
the latter requires explicit evidence under model-induced state distributions.

## Round 116 research note

Matched temporal decomposition locates two distinct errors. First, later-chunk
teacher-forced prediction fails despite true intermediate state, demonstrating
that the depth-zero representation does not transfer across program phase and
chunk structure. Second, the final closed composition amplifies this mismatch
catastrophically. Consequently, scheduled self-feeding alone is not justified.
The transition model must first learn a shared phase-aware representation from
true states across all chunk depths, after which closed-distribution training can
be evaluated separately.

## Round 117 research note

Balanced phase-conditioned training improves but does not authorize later
transitions. The remaining error is consistent across regularization choices,
indicating model form rather than tuning. A depth-zero terminal predictor is not
a valid reference at intermediate states with larger velocity support. Classical
kinematics supplies a stronger inductive bias: inertial propagation should be
the reference solution, with learning reserved for contact, damping, action, and
mechanism-dependent deviations.

## Round 118 research note

Replacing a learned extrapolative anchor with constant-velocity mechanics changes
the result from rejection to all-depth transfer authority without changing data,
features, candidate count, or thresholds. Later transitions become easier than
the first contact-rich chunk, and ordering approaches perfect correlation at
depth 10. This supports hybrid world-model design: exact dimensional structure
should carry known dynamics, while learning represents residual contact and
mechanism effects.

## Round 119 research note

Closed propagation remains numerically and physically bounded, with all error
and regret authorities passing through ten actions. A single rank-correlation
miss under friction transfer prevents acceptance. This pattern is consistent
with small repeated-correction calibration error rather than catastrophic state
drift. Since inertial propagation is exact by construction, any calibration
must act only on the learned residual and be chosen without transfer feedback.

## Round 131 research note

Group averaging over the lateral-reflection group produces exact equivariance
with no learned parameters: predicting a reflected input and reflecting the
output back agrees to numerical zero. This structural guarantee preserves all
source authorities yet fails the aggregate sealed-transfer authority. The
result separates mathematical consistency from empirical validity. A symmetry
can be exact in the model and still be an inappropriate inductive bias for a
population whose substrate or sampling is asymmetric. Balanced mirrored
interventions are required before attributing the transfer loss to either the
predictor or the physical environment.

## Round 132 research note

Balanced intervention changes the interpretation of exact equivariance. The
group-averaged predictor reduces physical error, decision regret, and realized
selected cost on average across true reflected velocity pairs, confirming that
symmetry is a useful inductive bias. Yet the simulator's terminal dynamics are
only approximately symmetric, with violations concentrated in contact-rich
programs and increasing at higher friction. Consequently, a robotics world
model should distinguish invariant structure from symmetry-breaking residuals:
the former can be imposed analytically, while the latter requires measured,
balanced data and uncertainty-aware learning.

## Round 133 research note

The measured contact asymmetry is perfectly repeatable and invariant to branch
order and process isolation. It is therefore not stochastic noise or incomplete
reset contamination. Its concentration in early contact and growth with
friction make it a deterministic contact-substrate effect. Scientific caution
still forbids calling it physical law: evidence comes from one numerical engine
under one solver configuration. A solver ensemble is required to distinguish a
stable simulator-family residual from numerical epistemic uncertainty.

## Round 134 research note

The solver ensemble separates repeatability from physical validity. All six
configurations are deterministic, and iteration count barely changes the
residual, yet changing the friction formulation rotates and shrinks the
case-level residual field. Determinism alone is therefore insufficient evidence
for physical structure. The appropriate world-model decomposition is an
equivariant mechanics-informed reference mean plus uncertainty over unresolved
contact formulations. This avoids converting a simulator implementation choice
into a universal directional law.

## Round 135 research note

An exact-equivariant point prediction can coexist with calibrated uncertainty,
but exchangeability at the pooled level is insufficient under action-dependent
contact heteroskedasticity. The global conformal envelope meets its source
guarantee yet under-covers specific transfer solvers and programs. Passive cases
are fully covered while several contact-rich programs fail sharply. This result
motivates symmetry-compatible conditional conformal prediction: condition on
known intervention structure, pool reflection-equivalent actions, and preserve
the mechanics-informed mean.

## Round 136 research note

Conditioning conformal widths on exact intervention orbits improves efficiency
but does not resolve the dominant solver/friction transfer shift. This negative
result distinguishes categorical action heteroskedasticity from continuous
environmental risk. A scientifically valid next step must learn scale from
observable invariant state, latent, and planned-action quantities on one source
role, then calibrate normalized residuals on a disjoint source role. Reusing the
same outcomes for scale fitting and conformal calibration would weaken the
coverage interpretation and is therefore disallowed.

## Round 137 research note

Disjoint fit and calibration roles preserve the source conformal interpretation
and exact invariant features preserve reflection equivariance, but neither
guarantees transfer calibration. The linear log-scale improves worst-solver
coverage while simultaneously under-covering low-friction interpolation and
producing very large high-risk radii. Thus heteroskedastic scale learning must
be evaluated for both risk ordering and tail efficiency. The next hypothesis
is a bounded nonlinear conditional quantile, selected entirely within source
fit data and corrected on an untouched calibration role.

## Round 138 research note

Bounded nonlinear quantiles solve efficiency pathologies without solving
distribution shift. Exact equivariance and source calibration coexist with
severe transfer failure when observable features lie far from fitted radial
support. This establishes support distance as an authority variable rather than
another radius multiplier: beyond support, a robotics world model should
abstain instead of emitting a numerically finite but empirically uncalibrated
interval. Selective validity must be evaluated jointly with retained coverage
so abstention cannot make the claim vacuously true.

## Round 139 research note

Nearest-support abstention creates a meaningful selective predictor: it retains
most cases, raises pooled marginal coverage above target, and concentrates
errors among refusals. Its solver-conditioned failure shows why selective
validity cannot be inferred from pooled performance alone. More fundamentally,
authorized no-contact impulse misses reveal a distinction between epistemic
support and analytic physical constraints. A deployable world model needs both:
learned support authority for unfamiliar interactions and hard noninteraction
invariants where geometry rules contact out.

## Round 140 research note

The low-friction source intervention separates an analytic invariant from a
statistical coverage problem. When maximum planned forward reach cannot close
the initial gap, cumulative contact impulse is exactly zero across solver
formulations and reflected cases. The learned mean violates this condition even
well inside feature support. This is a case where adding data alone is inferior
to compositional physics: enforce zero impulse on the certified domain, while
using expanded data only for the unresolved contact regime. Such hybridization
preserves falsifiability because the certificate and learned authority have
disjoint, explicit scopes.

## Round 141 research note

Analytic composition removes the noninteraction impulse contradiction exactly,
but denser scalar-friction data does not guarantee local transfer. Two nearby
held-out frictions behave qualitatively differently under cone-off contact, and
the failure aligns with a jump in observable feature support. This motivates a
causal audit of system identification itself. A latent is useful for physical
reasoning only when its geometry reflects intervention-outcome continuity; an
arbitrary fingerprint discontinuity can make nearby mechanisms appear distant
and defeat conditional uncertainty even when the nominal parameter varies
smoothly.

## Round 142 research note

Dense intervention tracing shows that the low-friction discrepancy is a
deterministic hybrid-dynamics effect, not random simulator noise. Local changes
in nominal friction can switch contact modes, producing non-monotonic movement
in both an identified latent and the dimensioned probe response. A physically
meaningful support geometry should therefore be defined by observable
intervention-response regimes and explicit solver formulation, not scalar
parameter distance alone. This motivates experiment design that covers causal
response space before fitting another predictive or uncertainty model.

## Round 143 research note

Source-only experimental design in the joint mechanism-and-probe geometry
produces distinct acquisition supports for alternative contact formulations.
At equal sample counts, deterministic farthest-first anchors reduce the maximum
nearest-source radius substantially relative to uniform nominal-parameter
spacing. This supplies an operational bridge from hybrid-dynamics diagnosis to
data acquisition: sample observable causal regimes, retain solver formulation
as a mechanism variable, and postpone model claims until independently
materialized rollouts and sealed off-grid evaluations exist.

## Round 144 research note

The probe-space design yields a reproducible transition-level learning corpus,
not merely endpoint labels. Exact reflected interventions expose rather than
remove solver-dependent asymmetry: paired traces can diverge in contact mode,
state, and impulse despite exact initial/action reflection. This distinction is
central to physical reasoning. Symmetry remains a structural representation
and audit tool, while empirical deviations require explicit modeling or
calibrated uncertainty. Dataset reproducibility alone does not authorize either.

## Round 145 research note

Anchor-level role assignment prevents transition leakage that row-wise random
splits would conceal. Opposite-role distances quantify the real regime gap a
learned transition must cross, particularly for cone-on contact. Conformal
calibration is therefore scientifically meaningful: its examples are disjoint
physical anchors rather than near-duplicate steps already seen during fitting.
The next model couples architectural equivariance and analytic invariants with
explicitly bounded empirical error.

## Round 146 research note

The transition-level model is the first learned component in this sequence that
operates directly on causal physical traces. Reflection is enforced by the
coordinate architecture, noninteraction is composed analytically, and hybrid
contact behavior is represented by separate occurrence and conditional-impulse
heads. Disjoint anchor calibration yields nonvacuous marginal coverage while
improving state-change prediction over constant motion. This establishes source-
regime one-step authority, not general physical intelligence; reserved off-grid
evaluation remains the necessary falsification step.

## Round 147 research note

The frozen transition and uncertainty model generalizes to three previously
uninstantiated mechanism values across solver formulations, with no recalibration
or target-dependent selection. This supports interpolation in observable
mechanism-response space rather than nominal friction alone. However, the test
remains teacher forced: true state precedes every prediction. Physical world-
model authority additionally requires stability when predicted state and
contact history determine subsequent transitions, motivating a separate
recursive audit rather than extrapolating from one-step coverage.

## Round 148 research note

Teacher-forced accuracy and calibrated one-step transfer do not imply recursive
world-model stability. When predictions determine later state and contact
history, contact classification error changes the interaction regime, which in
turn shifts velocity and position inputs and amplifies later error. Exact
equivariance cannot prevent this causal distribution shift. The scientifically
appropriate repair is source-only on-policy state intervention: query physics
at model-visited states, retain a sealed calibration boundary, and require new
unseen mechanisms for the repaired model's eventual transfer test.

## Round 149 research note

Source-only on-policy acquisition turns the recursive failure into a reusable
training substrate without yet claiming a repair. Two independently generated
copies of 87,480 one-step interventions at model-visited states agree byte for
byte. Structural reflected pairs remain exact to numerical precision while the
simulator exhibits a small, repeatable realized asymmetry, including nine
contact-occurrence mismatches. This supports a general infrastructure
principle: mathematical constraints, data generation, leakage control,
calibration roles, and evaluation recipes can be implemented and audited before
any downstream organization trains weights. Model fitting remains necessary to
learn unresolved dynamics, but it can be delegated to users through a frozen
configuration-driven workflow.

## Round 150 research note

A training system can be scientifically useful before it fits weights. The
resolve-only recipe turns accepted data, role assignments, model lineage,
objectives, constraints, candidate weighting, seeds, and eligibility limits into
a path-independent run identity and integrity-checked package. Adversarial tests
show that artifact hashes alone are insufficient: semantically altered evidence
with a valid new hash must still be rejected when it violates isolation. This
supports a layered reproducibility contract consisting of cryptographic
identity, semantic validation, causal-role isolation, and explicit status. No
result from this round bears on whether on-policy training repairs recursive
dynamics.

## Round 151 research note

Training readiness requires semantic compatibility between data and embodiment,
not merely matching tensor dimensions. The dry-run contract checks physical
units, frames, timing, state and action meanings, causal coverage, embodiment
limits, adapter separation, and safety ownership before optimization. This
prevents a technically executable run from silently learning across incompatible
coordinate systems or commands. The current evidence remains manifest-level;
future work must recompute coverage from canonical records so compatibility does
not depend on an unverified declaration.

## Round 152 research note

Record-derived coverage reverses the manifest-level compatibility conclusion.
The combined dataset contains object speeds above five metres per second, while
the reference embodiment declares a 1.5-metre-per-second limit. This distinction
is scientifically important: an observed next-state velocity is not identical
to a commanded action limit, yet both affect deployment support and model
authority. A training-data policy must preserve extreme physical outcomes for
dynamics learning while preventing unsupported deployment claims. Bounded-memory
streaming makes this audit practical without loading or training on the corpus.

## Round 153 research note

The envelope discrepancy is localized to realized outcomes, not commands or
model inputs. Valid in-envelope interventions sometimes produce fast contact
responses, so excluding or clipping them would erase precisely the nonlinear
dynamics a world model must learn. Conversely, retaining them does not authorize
inference from similarly extreme future inputs. The resulting asymmetry is
intentional: broad outcome support for learning, bounded input support for
runtime authority, and abstention when the latter is violated.

## Round 154 research note

The integrated readiness object makes scope machine-readable. Training support,
runtime authority, training launch, scientific evaluation, simulation
eligibility, and hardware approval are independent status dimensions rather than
one progress flag. This prevents a resolved recipe from being presented as a
trained or deployable model. Path-independent identity and semantic tamper
refusals provide reproducibility evidence, but independent-user usability
remains untested.

## Round 155 research note

Self-service readiness has two distinct reproducibility layers: scientific
compatibility and operator isolation. Round 155 tests the latter by moving the
entire user lifecycle outside the implementation repository and requiring
automatic input ingestion, path-independent identity, byte-identical packages,
structured semantic refusals, and unchanged source. Passing these checks shows
that an operator need not understand the internal mathematics or edit code to
prepare a compatible project. It does not show that the current representation
can describe arbitrary robots or datasets. That external expressivity claim
requires independently authored state, action, timing, contact, limit, and
safety manifests rather than relocated reference fixtures.

## Round 156 research note

General readiness should be invariant to historical dataset size and identity
while remaining sensitive to physical semantics. Replacing the fixed Round 150
run ID and fixed extreme-outcome count with role conservation, lineage,
category accounting, envelope equality, and outcome-consistency constraints
allows a new analytical fixture to pass without relaxing safety or evidence
boundaries. The result also illustrates embodiment projection: a body may have
more degrees of freedom than the canonical action slice exposed to the core.
Such projection is useful for shared reasoning, but it is not evidence that the
core models excluded degrees of freedom. Full portability further requires the
manifest's record dependencies—not only the manifest itself—to be ingested and
verified by the public lifecycle.

## Round 157 research note

Portable scientific lineage is a graph, not a checksum on one root manifest.
Round 157 recursively ingests the dataset leaves, preserves their bytes, and
recomputes hashes only for manifests whose packaging paths or lineage change.
This distinguishes semantic evidence identity from location-dependent container
identity. Revalidation of every leaf after relocation prevents a valid root
manifest from concealing missing or modified records. It still leaves a second
trust problem: hashes prove record identity, but only generic semantic
re-derivation can prove that declared counts, coverage, maxima, and envelope
classes describe those records accurately.

## Round 158 research note

Cryptographic integrity and semantic integrity answer different questions.
Round 158 adds an explicit transition variable boundary and reconstructs both
coverage and deployment-envelope statistics directly from the immutable record
leaves. Streaming twice—before creation and after ingestion—prevents both a
dishonest source declaration and later project corruption from inheriting
readiness. Explicit pre/post state is essential because an extreme realized
outcome may be valid learning evidence while the same value as a later input
requires abstention. The remaining sequence-level problem is causal recurrence:
unordered depth-labelled transitions do not yet prove that one transition's
outcome is the next transition's input.

## Round 159 research note

Recursive learning data require a compositional identity that row-level
validity cannot provide. Exact serialization equality between one transition's
post-state and the next transition's pre-state makes causal recurrence directly
auditable and prevents hidden resets or oracle restoration between depths. The
streaming state machine establishes this without loading whole trajectories.
Continuity still does not imply independent evidence: renamed copies or related
initial conditions can cross role boundaries. Causal group provenance and
trajectory-level leakage analysis are therefore prerequisites to interpreting
future fit/calibration differences scientifically.

## Round 160 research note

Split leakage is a causal provenance property, not a filename property. The
three-level isolation contract combines declared relatedness with two derived
content identities. Initial-state hashes detect reuse of physical starts, while
program hashes remove every administrative identity before comparing complete
transition content. Their role-wise disjointness prevents exact renamed copies
from creating artificial calibration independence. Cryptographic inequality is
still too brittle for measured systems: resolution-scale perturbations can hide
near duplicates. A scientifically defensible approximate audit must therefore
derive tolerances from declared sensor resolution and physical units.

## Round 161 research note

Approximate leakage becomes interpretable only after every physical dimension
has a declared resolution. Normalized maximum-component distance prevents a
large error in one safety-relevant quantity from being hidden by averaging over
many coordinates. The exact boundary experiment confirms an inclusive one-unit
rule without consulting model performance. This converts near-duplicate
exclusion from a tuned heuristic into a measurement contract, though the
resolution declaration itself still requires future hardware or calibration
provenance. A sealed evaluation role is the next prerequisite for measuring a
trained model without contaminating its learning lifecycle.

## Round 162 research note

Evaluation validity depends on information flow, not merely a `test` label.
Round 162 treats the future test as a separately custodied artifact whose
content participates in a trusted split audit but is absent from the learning
project. Readiness binds only its cryptographic identity and count. Explicit
opening creates a new evaluation-only lineage without retroactively modifying
the training object. This prevents status conflation, though software custody
does not provide the guarantees of encryption or independent escrow. The next
scientific step is a prediction-only evaluator that cannot fit or select a model.

## Round 163 research note

Evaluation is scientifically interpretable only when candidate identity,
checkpoint identity, target identity, and prediction coverage share immutable
lineage. Joining by record identity rather than file order prevents accidental
permutation errors, while explicit SI-derived units keep heterogeneous physical
errors distinguishable. A perfect oracle supplies algebraic identity checks for
the evaluator; it does not estimate generalization. Because aggregate averages
can conceal contact-regime and mechanism failures, the next evaluation layer
must stratify reports under preregistered support rules without allowing test
scores to select or refit candidates.

## Round 164 research note

Aggregate risk is not interchangeable with uniform physical competence. The
controlled mechanism intervention shows an exact 0.1 m subgroup error diluted
to 0.0707 m overall. Predeclared strata make this heterogeneity observable,
while a frozen support rule prevents the evaluator from publishing unstable
depth cells after seeing outcomes. Separating blind metrics from private
candidate lineage reduces identity-driven interpretation and preserves
reproducibility. The remaining statistical problem is dependence: repeated
depth records from one causal program are not independent samples, so future
intervals must resample or model causal groups rather than rows.

## Round 165 research note

Sequential transitions share latent initial conditions, actions, mechanism, and
history, so their effective sampling unit is the causal program. Whole-program
resampling respects that dependence and remains invariant when rows inside a
program are duplicated. Expanding initial conditions and actions until each
depth clears a preregistered support rule is preferable to weakening the rule
after observing suppression. Bootstrap construction alone does not establish
coverage: repeated populations with known targets are required to measure
undercoverage under skewness, heteroscedasticity, and small cluster counts.

## Round 166 research note

Nominal confidence is an empirical claim about repeated samples, not a label
created by choosing bootstrap quantiles. At 18 clusters, percentile and BCa
intervals both substantially undercover RMSE, especially for skewed effects.
Freezing the minimum acceptable coverage before simulation prevents the audit
from converting failure into success by moving a threshold. A valid replacement
should exploit explicit physical bounds or stronger justified assumptions and
must report the accompanying width or abstention cost.

## Round 167 research note

Finite-sample concentration trades assumptions and width for coverage. Bounding
coordinate error bounds each program's mean squared loss, allowing Hoeffding's
inequality to control the equal-cluster mean without distributional shape
assumptions. The square-root transformation preserves interval order for RMSE.
Coverage succeeds across bounded skewed and heteroscedastic laws, but intervals
are wide and invalid if the physical bound or cluster independence fails.
Accordingly, bound violations abstain and physical independence remains a
separate provenance requirement rather than a software boolean inferred from IDs.

## Round 168 research note

Statistical independence begins as an experimental-design and provenance claim,
not a property recoverable from row values alone. Binding causal programs to
unique reset events, raw logs, temporal intervals, environment snapshots, and
calibration context exposes the evidence needed to audit that claim. Hashes
provide integrity and lineage, but not truth: self-attestation lacks an external
trust root. Cryptographic signatures are useful only when signer identity,
authorization role, expiry, and revocation are independently governed.

## Round 169 research note

Cryptographic provenance requires both integrity and authorization. A detached
signature proves possession of a key; a pinned root and signed policy establish
which keys may speak for which roles. Requiring distinct auditor and facility
entities reduces unilateral self-approval, while expiry and revocation make
authority time-dependent. These controls still authenticate statements rather
than physical truth. Source kind and unresolved independence premises must flow
unchanged into any downstream evaluation certificate.

## Round 170 research note

Authority composition should follow logical conjunction, not evidence scoring.
A strong statistical method cannot compensate for absent physical provenance,
and valid signatures cannot convert an analytical source into robot trials.
Encoding every prerequisite as a named Boolean with explicit blockers preserves
this non-substitutability. Recursive re-derivation makes the certificate a view
of evidence rather than an editable declaration. Hardware and safety approval
remain separate governance domains even if evaluation authority is later earned.

## Round 171 research note

Evidence onboarding should reduce ambiguity without collapsing verification
into form completion. A document can have the expected fields and still be
synthetic, self-issued, or controlled by the evaluated producer. Separating
preflight acceptability from external verification prevents schema conformance
from becoming authority. With real-world blockers now explicit, internal work
can proceed on the model runtime without implying that missing physical evidence
has been resolved.

## Round 174 research note

Future compression must distinguish numerical inequality from operationally
meaningful causal divergence. Round 174 defines branch equivalence as equality
under a fixed map conditioned on task, temporal horizons, physical resolution,
causal persistence, expected constraint cost, and irreversibility. This produces
a true equivalence relation; pairwise epsilon-neighborhood merging alone would
not guarantee transitivity. In an analytical five-branch system, two distinct
micro-interventions reconverge with the baseline, while persistent progress and
a kinematically identical rare irreversible hazard remain separate. All
trajectories obey checked SI-dimensional impulse-momentum balance and
trapezoidal position integration. These results establish formal mechanics, not
empirical threshold validity or real-world planning benefit.

## Round 175 research note

Abstraction thresholds are selected by constrained optimization rather than
compression alone: maximize calibration branch reduction while bounding maximum
decision regret at 0.01 and requiring zero safety-critical merges. A frozen
policy compresses 75% of branches on ten held-out analytical tasks with complete
action agreement across two oracle-action regimes and zero hazard misses. A
risk-threshold ablation merges all ten hazards and violates the regret bound.
Separate calibration and held-out artifacts prevent direct selection leakage,
but precomputed analytical summaries still limit the claim.

## Round 176 research note

The abstraction pipeline now derives terminal state, discounted causal
persistence, and maximum expected constraint cost from complete structured
trajectories rather than accepting prepared branch summaries. Across 144
calibration and 120 held-out trajectories, the downstream frozen selector
retains complete action agreement and zero hazard merges at 70.83% compression.
Exact raw/derived hashes preserve split lineage. Reference choice and physical
resolution scales are still declared, and all trajectories remain analytical.

## Round 177 research note

Physical scales are estimated from 24 calibration-only repeat groups using a
radial median-absolute-deviation rule, while same-action trajectory medoids
replace manually named causal references. Held-out action agreement remains
complete with zero hazard merges and 58.33% compression. Robustness to one
outlier and invariance to supplied reference names are verified. Analytical
repeats do not establish real sensor resolution.

## Round 178 research note

Per-session robust scale estimates are compared across two devices and three
environments. Both max/min ratios are 1.625 under a frozen 2x limit; large drift
and inadequate coverage falsify stability. Exact raw-session hashes bind each
estimate. Because all six sessions are production-shaped analytical fixtures,
the result validates audit mechanics but grants no physical-scale authority.

## Round 179 research note

Six acquisition sessions are bound to two device-specific calibration
certificates and SI position/velocity reference artifacts. Certificate validity,
device identity, artifact hashes, and uncertainty budgets are conjunctive with
numerical stability. Six adversarial traceability failures are refused. The
certificates are analytical-production-shaped, so neither independent metrology
nor physical-scale authority is claimed.

## Round 180 research note

Position and velocity calibration bounds propagate through the normalized
causal-persistence functional by a triangle-inequality bound. Compression is
allowed only when the entire persistence interval occupies one frozen bin and
the branch carries no retained risk. Of 120 held-out analytical branches, 100
remain merge-eligible, ten cross bin boundaries, and ten hazardous branches are
retained independently. Wider uncertainty monotonically reduces or preserves,
but never increases, merge eligibility.

## Round 181 research note

A four-dimensional position/velocity covariance and lag-one temporal inflation
replace independent coordinate errors in persistence propagation. On 80
analytical held-out cases, the full covariance bound covers 100%, whereas the
diagonal ablation covers 0% because it discards strong aligned dependence. The
result establishes covariance mechanics and an ablation, not physical or
conditional coverage.

## Round 182 research note

Separate covariance models enforce support and marginal coverage in five
declared regimes. All analytical conditional coverages are 100%, while a pooled
global model covers 0% of high-speed cases. Unknown, under-supported, and
undercovered regimes abstain. This establishes conditional dispatch mechanics,
not learned regime discovery or physical coverage.

## Round 183 research note

A calibration-only classifier dispatches all five covariance regimes using
contact probability, object speed, workspace margin, and current uncertainty.
It attains complete analytical held-out accuracy; uncertainty crossing any of
four learned thresholds causes abstention. Outcome errors and future states are
invalid inference inputs. The classifier remains an exclusive threshold rule,
not a nonlinear or overlapping learned representation.

## Round 184 research note

Contact, speed, and workspace conditions now receive independent observable
membership scores, allowing simultaneous contact, high-speed, and near-boundary
states. Uncertainty is the maximum bound across plausible regimes. In the
overlap fixture this is 0.8, whereas weighted averaging yields 0.51496 and
therefore dilutes the governing severe regime. Scores remain uncalibrated
analytical plausibilities rather than probabilities.

## Round 185 research note

Independent five-bin Laplace-smoothed calibrators improve analytical held-out
multi-label Brier score from 0.17 to 0.13723 and expected calibration error from
0.17 to 0.00980. Every positive regime and complete label set remains retained.
Calibration affects plausibility selection but cannot replace maximum-bound
uncertainty composition. Labels remain analytical and discretized.
## Round 186 research note

Per-regime isotonic calibration supports continuous scores. A benign analytical
covariate shift remains reportable at maximum ECE 0.0051 with complete joint
label retention, whereas a concept shift reaches ECE 0.6103 across regimes and
abstains. This labeled audit does not yet provide decision-time label-free shift
detection or finite-sample guarantees.
## Round 187 research note

A five-stream Bonferroni-controlled KS monitor detects an analytical harmful
covariate shift in every regime while leaving a benign shift reportable. A pure
concept shift with identical score distributions is invisible label-free; the
delayed-label audit then reaches ECE 0.6108 and abstains. This is an explicit
identifiability boundary, not a monitoring failure to conceal.
## Round 188 research note

A telescoping schedule spends family-wise alpha 0.05 across repeated monitoring
windows. Twenty analytical null windows produce zero false regime rejections and
spend 0.047619. Online observable shift and delayed-label concept shift both
suspend calibration state. Suspension cannot auto-resume, separating detection
from authorization to update the model.

## Round 189 research note

We separate recalibration into immutable proposal, independent validation, and
shadow promotion. Candidate and dataset identities are content-bound; maximum
ECE at most 0.05, complete joint-label retention, non-worsening Brier score, and
unchanged maximum-bound safety are conjunctive. Three distinct entities are
required. The analytical Gauntlet passes 10/10 gates, including tamper,
self-approval, identity-misbinding, and invalid-numeric attacks. Promotion does
not activate the candidate or confer command, simulation, hardware, or physical
authority. Shadow evaluation and rollback qualification remain future work.

## Round 190 research note

For each physical regime we evaluate paired bounded differences
`d_i = L_candidate,i - L_incumbent,i` on identical trajectories. With five
regimes and family-wise `alpha = 0.05`, the one-sided simultaneous Hoeffding
bound is `mean(d) + sqrt(2 log(5 / alpha) / n)`. All five regimes have 150
pairs; the largest upper bound is `-0.102205`, satisfying non-inferiority.
Deliberately degrading only the near-boundary regime causes rejection, so pooled
improvement cannot mask that failure. Conservative safety bounds must also be
preserved. A separate authority qualifies an exact-digest incumbent restoration
within a preregistered recovery objective. These are analytical shadow and
recoverability results, not evidence of physical validity or authorization to
activate, command, deploy, or execute rollback.

## Round 191 research note

For matched state and intervention pairs, we estimate
`tau = y(do(a + delta)) - y(do(a))`. Each model's effect error is normalized by
an empirical physical resolution and clipped to `[0,1]`; the paired candidate
minus incumbent error therefore lies in `[-1,1]`. Simultaneous one-sided
Hoeffding tests cover contact impulse, friction, inertia, and boundary
constraints with 150 pairs per mechanism and family-wise `alpha = 0.05`. The
largest upper bound is `-0.758283`, and all candidate effect directions match
the observed analytical direction. Reversing only the boundary effect causes
conditional rejection. SI-unit mismatches, multi-field pair changes, invalid
constraint probabilities, and execution-bearing records are refused. The
causal isolation and observations are analytical declarations, so this does not
establish real-world unconfoundedness, realizability, transport, or authority.

## Round 192 research note

We represent target contexts by dimensionless mass ratio, friction coefficient,
geometry ratio, and actuator-load ratio, and freeze their source support before
evaluation. For each of eight mechanism-domain strata, transport error is the
candidate intervention-effect error divided by outcome resolution and clipped
to `[0,1]`. A one-sided simultaneous Hoeffding bound with family-wise
`alpha = 0.05`, 150 held-out contexts per stratum, and threshold `0.20` reaches
a maximum of `0.150066`. Both robot and virtual domains contain three embodiment
families and retain effect direction. A virtual boundary-only reversal rejects
qualification; a mass ratio outside the source envelope abstains. The envelope
is axis-aligned and analytical, so this result does not cover joint-support
holes, hidden context, real hardware equivalence, or physical deployment.

## Round 193 research note

We form an epsilon-neighborhood graph over 120 source contexts in normalized
mass-ratio, friction, geometry-ratio, and actuator-load space. Every anchor must
have at least four neighbors inside the support radius. The graph recovers two
connected components. Queries centered in either component are supported; a
joint-support hole and inter-component bridge abstain even though all four
coordinates fall within their marginal source ranges. A marginally outside
query also abstains. Content identities freeze scales and radii, and an
independent topology evaluator is required. Because these hyperparameters and
anchors are analytical, the result demonstrates graph mechanics rather than the
true physical support manifold or deployment authority.

## Round 194 research note

Normalization and graph radii are now selected from 240 records in four source
sessions, with zero target-query or target-label reads. Each coordinate scale is
the median session IQR. A preregistered radius grid is evaluated on the full
source set and every leave-one-session-out fold; the interior grid point nearest
the log-midpoint of the widest stable nontrivial component-count plateau is
selected. This yields two components and connectivity radius `0.2`. The support
radius, `0.00893177`, is 1.05 times the worst fourth-neighbor distance. Targets
on both observed manifolds are supported while a central marginally valid hole
abstains. The small analytical session population does not yet quantify
finite-sample selector uncertainty or real physical stability.

## Round 195 research note

We resample complete source sessions rather than individual contexts and rerun
the full Round 194 selector for 32 deterministic bootstrap replicates. All 32
select successfully and recover the two-component topology. The 95% percentile
interval is `[0.2, 0.2]` for connectivity radius and
`[0.00892070, 0.01174680]` for support radius; every baseline coordinate scale
also lies within its interval. No query or target label is read. These narrow
conditional intervals arise from four deliberately similar analytical sessions
and cannot establish external population diversity, robustness to contamination,
or asymptotic bootstrap validity for a discrete topology selector.

## Round 196 research note

We perturb each source session in turn using deterministic location shifts and
bridge injections at fractions from 0 to 1, rerunning the complete selector 48
times. Breakdown is selection failure, component-count change, or a relative
parameter shift above 25%. Both mechanisms reach at least 50% breakdown
frequency at contamination fraction `0.05`; neither is robust through 25%.
Failures are counted, not removed. This falsifies the interpretation that the
100% nominal bootstrap recovery in Round 195 implies contamination robustness.
It does not characterize arbitrary faults, but it establishes that a
session-consensus or quarantine mechanism is needed before broader support
claims.

## Round 197 research note

The corrective selector compares full-source and all one-session-excluded
selections with the clean Round 194 reference. Agreement requires identical
topology and at most 25% relative parameter movement. Because k-neighbor radius
changes with retained sample size, support radius is compared using the
four-dimensional correction
`r_eq = r_retained (n_retained / n_reference)^(1/4)` while the uncorrected radius
remains operational. Across 24 placements spanning both Round 196 mechanisms at
5%, 10%, and 25%, selection and correct quarantine frequencies are 1.0 and
breakdown is zero. Two-session corruption fails closed. The result is conditional
on an uncorrupted representative reference and does not distinguish arbitrary
legitimate novelty from corruption.

## Round 198 research note

Novelty is now a three-hypothesis adjudication: new regime, known support, or
anomaly. Exactly two distinct session artifacts with at least 40 records each
must be locally dense and mutually reproducible within twice the frozen source
support radius. Every candidate record must remain beyond the known connectivity
radius and satisfy normalized momentum, integration, and energy residuals at
most one plus causal-direction retention. A 120-record repeated new component
becomes `novel_regime_candidate`; a repeated known component remains known;
cross-session disagreement or a physics violation becomes an anomaly. This is
analytical review evidence only: no support expansion or authority follows.

## Round 199 research note

Known, novelty, and future evaluation identities are frozen before a sealed
integration experiment. The candidate adds exactly one disconnected component,
changing topology from two to three components without merging old support. Two
old regions use paired loss differences and simultaneous one-sided Hoeffding
non-regression bounds; their maximum upper bound is `-0.116352`. The novel
region's absolute loss upper bound is `0.136824`, below the frozen `0.20`
threshold. All 450 records retain causal direction and non-weakened safety
bounds. Regional regression, safety weakening, reversed direction, identity
misbinding, and self-review fail. This accepts an analytical experiment only;
no model was trained or integrated and support remains unchanged.

## Round 200 research note

We evaluate catastrophic-forgetting mechanics over 24 old-support strata: two
components, four physical mechanisms, and horizons 1, 5, and 10. Each contains
120 paired records and uses a family-wise `alpha = 0.05` simultaneous one-sided
Hoeffding bound. The maximum upper loss difference is `-0.0792253`; all causal
directions and safety bounds are retained. Two hundred probes farther than the
support radius from both old and novel anchors all abstain. A localized
long-horizon boundary regression is not pooled away, and single-record safety,
direction, or interface-output failures reject the audit. Because integration
was never trained or applied, this demonstrates audit structure rather than
actual optimization-induced forgetting or empirical interface behavior.

## Round 201 research note

Eleven real code, dataset, and evidence artifacts are content-bound with a
frozen training recipe. The recipe specifies three deterministic seeds, AdamW,
50 epochs, batch size 256, a 75/25 old/novel replay ratio, zero unsupported
interface training, a 24-hour/24-GB single-GPU ceiling, offline operation, and
mandatory sealed integration, forgetting/interface, and rollback audits. A
builder, independent authorizer, and external operator are distinct. The dry run
rehashes all artifacts and accepts a compatible environment while rejecting
resource, network, path, role, and content failures. Training remains disabled
by default; no command, checkpoint, or training result exists.

## Round 202 research note

An external-result protocol verifies one Ed25519 signature over the canonical
complete manifest and three independent Ed25519 signatures over exact sealed
integration, forgetting/interface, and rollback report bytes. Three safe-JSON
checkpoints, three seed metrics files, and three audit reports are rehashed and
bound to the Round 201 package, authorization, dry run, operator, and content
derived run ID. Tampering, missing seeds, wrong audit roles, and replay fail.
Accepted output remains `quarantined_verified_result` and no checkpoint is
loaded. Deterministically derived fixture keys and synthetic result payloads
prove verifier behavior only, not production custody, real training, signed
measurement truth, or physical authority.
## Round 203 research note

We resolve the Round 202 operator and three auditor identities from four
root-signed Ed25519 role certificates under one exactly pinned public root.
Certificate validity uses the half-open interval `[valid_from, valid_until)`. A
root-signed certificate revocation list must bind the same root, have sequence
at least the verifier's stored minimum, and remain fresh at evaluation time.
All 10 protocol gates pass; revoked, expired, not-yet-valid, forged,
wrong-issuer, stale-list, and list-rollback attacks are rejected before signed
result ingestion. The resolved registry still yields only a quarantined result
and no checkpoint load. Deterministically generated fixture keys do not model
production custody, real identity enrollment, trusted time, or revocation
delivery, and cryptographic authenticity does not validate physical claims.

## Round 204 research note

We model root rotation as a hash-linked state transition rather than mutable
configuration. For current epoch `e`, acceptance requires `e' = e + 1`, an exact
canonical predecessor hash, and evaluation time no earlier than activation.
Normal rotation uses the conjunctive authorization rule `old_root AND 2-of-3`;
emergency recovery uses `3-of-3` and forbids the old-root signature. The former
tolerates one unavailable recovery controller while resisting one-controller
capture, whereas the latter prioritizes split-control safety over availability
when the root is declared compromised. Ten adversarial gates pass and four role
certificates resolve under the new root. This quorum proof assumes controller
key independence and durable epoch knowledge; neither assumption is established
by deterministic fixtures, and no physical or runtime authority follows.

## Round 205 research note

A local hash chain does not by itself prevent rollback to an older internally
valid prefix. We therefore bind each canonical trust state to its sequence,
epoch, state hash, and predecessor entry hash, pin the genesis state hash, and
require a 2-of-3 Ed25519 witness checkpoint over the exact head. Recovery accepts
two entries spanning epochs 1 and 2, reconstructs the exact epoch-2 state, and
uses it in a valid subsequent rotation to epoch 3. Eleven gates reject
truncation relative to the checkpoint, corruption, broken links, forks,
uncheckpointed extensions, insufficient or unknown witnesses, forgery, and a
wrong genesis pin. The safety argument is conditional on obtaining a correct
checkpoint: fixture files do not establish remote availability, witness
independence, write-once durability, trusted time, or any physical authority.

## Round 206 research note

For witness population `n = 3` and quorum size `q = 2`, two quorums satisfy the
lower bound `|Q1 intersection Q2| >= 2q - n = 1`. We use this intersection as
accountability rather than assuming it is honest. Each client first verifies its
Round 205 journal and checkpoint; histories are compatible only when the shorter
entry-hash sequence is an exact prefix of the longer. Compatible epoch-2 and
epoch-3 observations select epoch 3. Same-epoch and longer forks suspend the
result, and the common signer is reported as equivocation evidence. Eleven gates
also establish order invariance and reject isolated consistency claims. These
results assume observations are exchanged; they do not prove network delivery,
bounded detection latency, witness independence, or physical authority.

## Round 207 research note

We make publication freshness falsifiable with the inequality
`t_request <= t_publish <= t_receive <= t_request + 120 s`, additionally
requiring receipt validity at receive time. Ed25519 receipts bind the full
canonical snapshot hash, tree size, epoch, head, requested entry and index, and
the predecessor receipt hash. Observed delays are 80 and 70 seconds; snapshots
advance exactly from sizes 2 to 3, and the epoch-3 head equals the Round 206
selection. Eleven gates reject timing violations, omission, misindexing,
truncation, fork, skipped or unlinked history, forgery, and tampering. Because
timestamps and messages are fixtures and verification uses full snapshots, this
does not establish trusted time, transport availability, logarithmic proof size,
or physical authority.

## Round 208 research note

We replace linear full-snapshot verification with a versioned Merkle Mountain
Range. Leaves and internal nodes use separate SHA-256 domains; the binary
expansion of tree size determines perfect left-to-right peaks, which are bagged
to one root. Inclusion supplies a path within the target peak plus other peak
roots. One-entry consistency supplies the old frontier plus the appended leaf.
Both require `O(log n)` hashes. Twelve gates pass, including 8,384 exhaustive
properties over every leaf and next append for sizes 1–128. Inclusion uses 16
hashes at size 1,023 and 10 at size 1,024; the 1,023 append frontier has 10.
Signed heads bind exact Round 207 receipts. This custom structure lacks RFC 6962
interoperability and general range consistency, and conveys no physical authority.

## Round 209 research note

For an old tree of size `n` and ordered appended range of length `k`, the
consistency proof supplies `popcount(n)` old frontier roots and the `k` unseen
entry hashes. Incremental binary carries reconstruct the new root, yielding the
honest bound `popcount(n) + k <= floor(log2(n)) + 1 + k`. A separate recursive
oracle, sharing only the written hash specification, agrees with production over
1,024 combinations of old sizes 1–64 and range lengths 1–16. Eight literal
versioned roots cover representative carry boundaries. Ten adversarial gates
pass. These repository-local vectors are not external standardization, and the
result addresses integrity mechanics rather than physical reasoning or authority.

## Round 210 research note

We represent planar impact through learned scalar impulse factors followed by an
exact mechanics projection. Normal and tangential impulses generate equal and
opposite momentum changes; the latter is clipped to `|J_t| <= mu J_n`, while
Newton restitution fixes normal relative velocity and geometric reachability
sets contact complementarity. On 1,600 joint-mechanism-held-out analytical cases,
constrained velocity RMSE is `6.96e-13`, direct regression is `0.3105`, and
persistence is `0.4324`. Momentum residual is `4.97e-16`; passivity and cone
violations are zero. The first run failed energy passivity and revealed a
tangential-sign error, which was corrected without changing the test. Because
targets share the projection's analytical law, multi-contact and simulator
transfer remain necessary falsification tests.

## Round 211 research note

For a four-body chain we form `A = J M^-1 J^T` and solve
`j >= 0`, `w = A j - b >= 0`, `j^T w = 0`, where source-trained demand
`b_i` represents restitution-adjusted closing velocity. Off-diagonal terms encode
contacts sharing the middle bodies. On 2,200 held-out mechanisms, joint velocity
RMSE is `7.82e-16`, independent-pair RMSE is `0.1599`, and persistence is
`0.7286`. The pairwise ablation reaches LCP failure `2.724`; the joint solution
has zero primal, dual, complementarity, and energy violations. The result is
limited to small frictionless instantaneous chains and does not establish a
scalable or sensor-grounded multi-contact world model.

## Round 212 research note

For vertical gap `q`, free velocity `v_f`, and step `h`, we use
`v' = max(v_f,-q/h)`, support impulse `lambda=m(v'-v_f)`, and
`q'=q+h v'`. This construction enforces `lambda>=0`, `q'>=0`, and
`lambda q'=0` while preserving discrete momentum under external force. A
source-fitted acceleration law evaluates recursively on 360 parameter-disjoint
episodes with RMSE `4.38e-15`; removing projection gives `3.878` and persistence
gives `0.1324`. Static loaded contact is invariant across three step sizes, and
a paired force intervention yields monotone lift-off. The same analytical law
generates targets, so coupled stacks and simulator transfer remain open.

## Round 213 research note

We combine sustained integration with shared-contact geometry using
`g'=g+hGv_f+hGM^-1G^T lambda` and solve
`0<=lambda perpendicular to g'>=0`. Learned acceleration remains separate from
the exact constraint layer. Across 300 held-out stack episodes, coupled state
RMSE is `3.60e-15`, independent projection is `0.3602`, and free dynamics is
`3.1894`. Static impulses equal the weight above each contact across three step
sizes; complementarity and momentum residuals remain below `3.00e-15`. A paired
top-force intervention opens the upper gap. The exponential small active-set
solver and analytical chain do not establish scalable embodied contact reasoning.

## Round 214 research note

For tridiagonal contact matrices, projected SOR updates each impulse using only
its two neighbors. A sweep therefore evaluates `3n-2` matrix terms with `O(n)`
storage. Nine hundred small systems agree with exact active-set solutions within
`7.07e-10`. Chains through 128 contacts converge deterministically; the largest
case uses 382 terms per sweep, 208 dynamic sweeps, and 7,705 static sweeps.
Dynamic constraint residual is `3.54e-12` and static support error `7.54e-8`.
This demonstrates sparse per-iteration scaling, not bounded real-time latency or
general sparse-graph convergence.

## Round 215 research note

Generic CSR projected SOR replaces the tridiagonal assumption while retaining
diagonal preconditioning and nonzero-only sweeps. Across 750 small graphs it
agrees with exact active sets within `6.96e-10`. Bounded-degree tree and cyclic
grid families converge through 128 contacts. The largest cycle has 792 nonzeros
and takes 21,692 iterations; explicit `1e-5` compliance makes redundant contact
rows positive definite. Permutation error is `2.46e-10`, and warm start reduces
1,093 iterations to 768. The high cyclic iteration count motivates deadline-
aware acceleration rather than a real-time deployment claim.

## Round 216 research note

We translate compute availability into a deterministic sparse-term budget:
maximum sweeps equal `floor(B/nnz(A))`. Relaxation `omega=1.6` is selected only
on calibration graphs. An easy held-out solve uses 84,196 of 200,000 terms. A
hard graph reaches residual `0.07196` after 99,858 of 100,000 terms and returns
no contact state; under 20 million terms it converges after 5,405,796. Accepted
constraint residuals remain below `4.65e-10`, and warm start lowers a perturbed
solve from 15,637 to 13,728 sweeps. This proves deterministic budget abstention,
not wall-clock latency or hardware scheduling.

## Round 217 research note

Let `r_p` be the projected residual after a fixed `p=20` sweep pilot and estimate
the late-pilot contraction `q` from its second half. When `0<q<1`, extrapolate
the sweep count required for `r<=1e-10`; otherwise forecast infinite work. Four
source graphs set a conservative remaining-work multiplier of `1.24644`. On an
easy held-out graph the solve uses 10,440 of 100,000 sparse terms. A hard held-out
cycle forecasts 87,870 terms against a 20,000-term limit, so it returns no state
after 3,480 pilot terms; with two million terms, that same system converges after
76,038. Maximum accepted constraint residual is `2.60e-10`. The forecast is an
empirical compute-governance heuristic, not a universal contraction proof,
success probability, wall-clock bound, or hardware result.

## Round 218 research note

We test whether observable normalized row coupling, diagonal spread, and graph
degree can bound the residual forecast under conditioning shift. The frozen
support envelope refuses a degree-15 shared-contact graph and diagonal spread
`2549.0` before pilot work. Yet one low-compliance 32-contact source cycle takes
8,919 sweeps after a raw prediction of 244, forcing a global safety factor of
`43.70045`. This safely covers source traces but rejects both the easy supported
held-out solve and the intended larger-budget recovery. Thus support detection
and convergence prediction are distinct: a coarse support box can recognize
novel matrices without making one global contraction model useful inside it.

## Round 219 research note

We replace the rejected global multiplier with runtime-label-free regimes derived
from gaps in source CSR degree and normalized coupling. Thresholds `5.0` and
`2.992863` separate low-degree, compliant-cycle, and near-rigid-cycle records;
their remaining-work multipliers are `1.29643`, `1.0`, and `8.70388`. An easy
held-out graph converges in 10,560 of 100,000 terms. A near-rigid held-out graph
refuses after 3,480 terms under a 20,000-term deadline, then converges after
38,976 terms with a ten-million-term ceiling. Accepted constraint residuals stay
below `1.18e-10`. This demonstrates conditional compute governance on small
analytical families, not universal regimes or calibrated deadline probability.

## Round 220 research note

We expand to 36 structural-source and 120 disjoint calibration graphs, reserving
180 evaluation cases unopened. Observable dispatch yields 40 low-degree, 21
compliant-cycle, and 59 near-rigid calibration records. Four near-rigid records
remain noncontracting after the fixed 40-sweep pilot although their reference
solves converge later. Their required forecast ratios are infinite, so the 95%
upper order statistic is also infinite. This rejects population calibration of
the fixed pilot and motivates a cumulative adaptive observation horizon; no
evaluation coverage claim is made.

## Round 221 research note

A cumulative pilot checks residual progress after 40, 80, 160, and 320 metered
sweeps. This makes all calibration ratios finite and opens the preserved 180-case
evaluation role. Low-degree, compliant-cycle, and near-rigid coverage is 95.0%,
93.02%, and 97.40%, with exact one-sided 95% lower bounds 87.58%, 82.94%, and
92.05%. Median forecast inflation remains between 1.26x and 1.55x. Four cases
need 80 sweeps; none need longer checkpoints. Eight optimistic forecasts are
caught by term-budget exhaustion without exposing contact state. These are
generator-conditional population statistics, not real-environment reliability.

## Round 222 research note

For planar contacts we solve
`min_(lambda in product K_mu) 0.5 lambda^T A lambda-d^T lambda`, where each
`K_mu={(lambda_n,lambda_t):lambda_n>=0, |lambda_t|<=mu lambda_n}` and
`A=J M^-1 J^T+epsilon I`. Exact wedge projection and sparse projected gradient
agree with 180 independent constrained solutions within `7.32e-7`; the `mu=0`
limit matches scalar complementarity within `2.22e-10`. Coupled systems converge
through 32 contacts with zero cone violation, projected residual `9.99e-10`, and
rotation/permutation errors near machine precision. Compliance makes this a
unique convex maximum-dissipation layer, not the full rigid set-valued Coulomb law.

## Round 223 research note

We separate contact reasoning from operator acquisition. One backend assembles
`J M^-1 J^T+epsilon I`; another applies unit normal/tangential impulses through a
velocity transition and measures all contact-relative responses. Across 168
scenes the independently recovered matrices differ by at most `1.78e-15`, and
their cone-solver impulses differ by `9.33e-14`. Rotation and relabeling commute
with extraction, while sign, gain, and compliance corruption withhold the operator.
This validates a simulator-style interface, not integration with an external
physics engine or equivalence to its native contact solver.

## Round 224 research note

PyBullet DIRECT mode becomes the first external dynamics backend. Collisionless
point masses receive center-of-mass force `F=I/dt` for one step, and measured
relative-velocity response reconstructs the declared contact operator. Across 27
scenes, matrix error is `8.89e-16`, frictional-solver impulse error `3.34e-16`,
and extraction is identical at 120, 240, and 480 Hz. Five unit/lifecycle
corruptions fail closed. Native PyBullet collision solving is disabled, so the
result establishes external free-transition semantics, not contact-solver parity.

## Round 225 research note

Native sphere-plane comparison passes fixed mild separation, normal impact, stick,
slip, and oblique cases but fails population parity: maximum impulse error is
`0.37235`, classification accuracy 94.44%, and timestep variation `0.00264 N s`.
The experiment reveals a model contradiction: optimizing over a Coulomb cone can
create normal impulse to service tangential demand during normal separation. Thus
cone feasibility and maximum dissipation must be composed with exact unilateral
activation. PyBullet also couples high-friction slip into normal response, so
native engine parity is conditional rather than implied by operator agreement.

## Round 226 research note

Solving normal impulse first and then clipping the unconstrained tangential
maximum-dissipation impulse to `[-mu lambda_n,mu lambda_n]` repairs the structural
error. One thousand separating states now yield exactly zero impulse; the old
cone QP reaches false normal impulse `17.3967 N s`. Model and PyBullet classify
all 180 reused regimes identically, and passivity/reflection hold. The strict
0.5% native parity gate still fails at 1.1588% because PyBullet's approximately
fixed residual closing speed dominates low-speed relative error. The physical law
is accepted; unconditional engine numerical parity is not.

## Round 227 research note

A source-derived minimum-speed rule bounds all 133 supported evaluation impacts
below 0.5% error and withholds 47 unsupported parity records. Yet the preregistered
timestep law fails: residual speeds double as timestep halves. Their product with
`dt` is invariant at `1e-5 m`, identifying a per-step displacement resolution.
The support mechanism is useful, but its correct dimensioned variable is residual
displacement rather than residual speed alone.

## Round 228 research note

Calibrating `delta=|v_n after|dt` yields a source-invariant `1e-5 m` PyBullet
resolution and a frozen upper bound `1.05e-5 m`. The resulting support threshold
`delta_upper/(eta dt)` has exact inverse-timestep scaling. On 180 new impacts,
133 supported cases remain below 0.4643% error and 47 unsupported comparisons
abstain. This corrects the dimensional hypothesis without modifying the normal-
first physical law.

## Round 229 research note

Projected contact-wise updates solve `0<=lambda_n perpendicular to w_n>=0` and
the bounded tangential fixed point
`lambda_t=clip(lambda_t-w_t/A_tt,-mu lambda_n,mu lambda_n)`. Five hundred single
contacts match the normal-first law exactly; 400 separating systems remain zero;
240 small coupled systems match exhaustive mode enumeration within `1.79e-10`.
Systems through 16 contacts converge with maximum constraint residual `7.95e-10`,
passivity, reflection, and permutation invariance. This is instantaneous compliant
frictional contact, not persistent manipulation dynamics.

## Round 230 research note

Semi-implicit recursion composes free acceleration, gap-level complementarity,
and contact-wise Coulomb impulses. Static support, transmitted stick, saturated
slip, zero-friction acceleration, causal lift-off, exact momentum, and 200-step
stability behave correctly. Yet weight-above impulse error `1.925e-9` and static
state error `3.224e-10` exceed `2e-10` authority gates under a `1e-10` fixed-point
tolerance. Persistent mechanics therefore require adaptive numerical convergence
certification before strict state authority.

## Round 231 research note

A frozen `1e-8` to `1e-14` tolerance ladder compares complete consecutive
impulses and next states. Static support/state error becomes `2.07e-12/8.83e-13`
without changing the `2e-10` gates. All 200 transitions certify with maximum
certificate `6.78e-12`; cumulative work is exactly 4,992,000 matrix terms. This
establishes numerical convergence for persistent analytical frictional dynamics,
not wall-clock real time or observation-grounded embodied state.

## Round 232 research note

OLS slopes over bounded timestamped positions provide deterministic velocity
intervals, while free-force and bidirectional-slide probes identify mass and
friction with propagated analytical bounds. Across 300 mechanisms, maximum mass
and friction errors are `0.05075%` and `1.052e-4`, with full interval coverage.
On 120 downstream transitions, RMSE falls from `0.29149` to `0.001850`. This
establishes synthetic observation-grounded inputs, not real perception or
uncertainty-aware recursive control.
## Round 233 research note

For grounded scalar Coulomb dynamics, monotonicity of the soft-threshold map makes
endpoint propagation an exact one-step interval enclosure. The construction
contains 10,000 interior samples and recursively encloses sampled 50-step paths
through stick/slip changes. A worst-case candidate-force rule agrees with corner
enumeration and abstains under unsafe or nondominant choices while withholding
execution authority. The preregistered midpoint ablation finds `0/100` unsafe
corner outcomes, so the experiment supports uncertainty propagation and robust
proposal semantics, not a claim that midpoint planning is unsafe in this domain.
## Round 234 research note

Because an interval set contains its midpoint, universal robust safety implies
midpoint safety, but not conversely. The frozen scalar friction counterexample has
an exact zero-friction corner: `v_10=0.5+10(0.02)(-20)/0.3=-12.833333 m/s` despite
the midpoint planner selecting that force under a `2 m/s` limit. The robust rule
instead proposes `0 N`. Round 233 failed to record this because its predicate also
required robust abstention. A 1,000-case audit finds 570 such quantifier
divergences; this motivates coupled reachable-set reasoning without claiming
hardware-safe control.
## Round 235 research note

The coupled Coulomb solution map is piecewise mode-dependent and lacks the scalar
endpoint monotonicity used in Round 233. A frozen interior exceeds its full
64-corner hull by `0.00229375 N s`; a disjoint population finds 259 violations
across 20 of 80 mechanisms, reaching `0.0806632 N s`. One interior solver
exhaustion and a `7.71e-11` finite-hull error against a `2e-12` gate keep the round
at 8/10. Continuous corner hulls are consequently labeled uncertified; certified
coupled reachability remains open.
## Round 236 research note

A tolerance/budget ladder accepts coupled impulses only after consecutive states
agree within `2e-10` and complementarity residuals meet the same scale. It
certifies 179/180 independent-mode cases with maximum certified error `1.78e-11`.
A `2e-10`-padded hull contains all 120 stricter finite-hypothesis references, but
only 60/80 one-iteration failures recover. The 8/10 result supports finite
numerical certification while rejecting population-complete projected refinement.
## Round 237 research note

Exhaustive mode solving through three contacts repairs the projected solver's one
unsupported Round 236 case. Across 480 comparisons, maximum disagreement is
`2.94e-12`, with feasibility residual `8.88e-16`. All 80 weak-policy cases accept,
but 20 certify on the primary route and 60 use fallback; a route-specific 80/80
fallback gate therefore fails. The 9/10 result supports bounded small-system
dispatch, not scalable or continuous-uncertainty authority.
## Round 238 research note

Fixing `A`, `mu`, and a whole-box feasible contact mode yields
`lambda=M_q^-1 R_q d` and `w=(A M_q^-1 R_q-I)d`. Linear coefficient signs give
exact component extrema over continuous demand boxes. Two hundred certified boxes
through three contacts match 5,564 explicit corners within `3.33e-16` and contain
20,000 interiors; scaling and symmetry errors are at machine precision. Boxes
touching mode boundaries abstain, and friction uncertainty remains uncertified.
## Round 239 research note

For fixed mode, `M(mu)=M0+DeltaM` and `rho=||M0^-1 DeltaM||_infinity<1` provide a
Neumann inverse certificate. A structured bound combines demand forcing and slip-
row friction perturbations, then verifies mode inequalities over the resulting
hulls. All 23,360 corners and 20,040 interiors across 120 boxes are contained;
maximum `rho` is `2.60e-4`. The bounds are conservative and do not cover uncertain
contact operators or mode transitions.
## Round 240 research note

Weyl's inequality certifies all symmetric operators in an elementwise box as SPD;
their active-row perturbations then enter a Neumann inverse bound with demand and
friction. Ninety boxes contain 1,920 exhaustive one-contact corners and 20,070
sampled interiors. All physical gates pass, but a zero operator returns fail-closed
`abstained_spd_margin` rather than the preregistered malformed-input exception, so
the result remains 9/10.
## Round 241 research note

Interval products over `J_ik J_jk/H_k` derive a symmetric enclosure of
`A=J diag(H^-1)J^T+C I` from physical inputs. Ninety boxes through three contacts
contain 20,480 exhaustive physical corners and 20,070 sampled mechanisms, with
point error `3.55e-15`. This connects reachability to bounded Jacobians and
diagonal generalized inertia; full articulated inertia and pose-derived Jacobian
uncertainty remain open.
## Round 242 research note

For `H=H0+DeltaH`, the nonnegative majorant `Q=|H0^-1|R_H` yields
`|H^-1-H0^-1| <= (I-Q)^-1 Q |H0^-1|` when `||Q||_infinity<1`. Propagating this
through `JH^-1J^T+C I` contains all inverses, operators, and impulses for 20,480
explicit corners and 20,070 samples. Full articulated inertia is supported;
pose-derived Jacobian correlations remain open.
## Round 243 research note

Exact scalar trigonometric ranges over cumulative joint-angle intervals enclose
the planar serial-chain endpoint Jacobian. Composing these bounds with full SPD
inertia and contact reachability contains 20,480 exhaustive physical corners and
20,070 sampled poses across 90 boxes. Point and symmetry errors are zero. Spatial
SE(3) kinematics and uncertain contact frames remain outside the certificate.
## Round 244 research note

Interval forward transforms produce spatial geometric Jacobians with revolute
columns `[z cross (p-o);z]` and prismatic columns `[z;0]`. Across 100 mixed-joint
boxes, 20,100 samples and 800 corners are contained with `4.44e-16` point error.
This certifies principal-axis serial kinematics, not spatial contact dynamics.
## Round 245 research note

For block-orthogonal 3D point contact, normal-first complementarity followed by a
two-dimensional disk-constrained quadratic solve yields exact separation and
maximum-dissipation stick/slip. Slip radius error is `1.33e-15` across 456 cases.
An aggregate KKT gate incorrectly includes inactive/singleton regimes and fails,
leaving the result at 9/10 without broadening spatial authority.
## Round 246 research note

Regime-conditional optimality replaces the invalid universal KKT aggregation.
Separation and zero-radius disks receive feasibility certificates; stick and slip
receive applicable KKT conditions. Across 1,000 cases, maximum conditional
residual is `3.58e-15`, and 416 slips match a dense boundary objective oracle.

## Round 248 research note

For coupled velocity `w=A lambda-d`, each contact holds all other impulses fixed
and applies the regime-correct single-contact Coulomb-disk best response to its
effective demand. Sequential Gauss-Seidel and an independent under-relaxed
simultaneous Jacobi iteration agree within `8.54e-11` across 140 weakly coupled
systems, with maximum physical residual `9.37e-11`. This establishes the tested
fixed points, not a global theorem for arbitrary coupling or uniqueness.

## Round 249 research note

Normalize coupling by writing `A=L(I+rho K)L^T`, where local contact blocks form
`LL^T`, `K` has zero diagonal contact blocks, and `||K||2=1`. This preserves SPD
for `rho<1`. Across 400 systems through `rho=0.90`, Gauss-Seidel converges from
multiple starts and agrees with reversed ordering and an independent Jacobi map
within `5.17e-9`. The experiment supports the method but does not replace a
computable contraction or monotonicity proof.

## Round 250 research note

For contact `i`, metric-projection sensitivity yields a local demand Lipschitz
bound `L_i`. The comparison matrix `G_ij=L_i||A_ij||2` bounds the simultaneous
best-response map in the maximum block Euclidean norm. If
`max_i sum_j G_ij<1`, Banach contraction gives uniqueness and global convergence;
the sequential contact iteration reaches the same fixed point. Two hundred
accepted operators and 10,000 local response pairs corroborate the analytic
bound. Failure of this sufficient test is explicitly not evidence of divergence.

## Round 251 research note

An instantaneous complementarity mode is not a persistent physical relation.
We therefore add a hybrid memory with entry and release guards over signed gap,
normal velocity, and instantaneous regime. A wider release threshold creates
hysteresis; an intermediate `retained` phase preserves relation identity without
prescribing force. Exact transition, no-chatter, temporal composition, replay,
and contact-permutation tests pass, while all impulse and control fields remain
absent.

## Round 252 research note

Let `p=dt tau+J^T lambda`. A semi-implicit transition applies
`v+=H^-1p` and then `q+=dt v`. Its kinetic increment obeys exactly
`Delta T=v^T p+0.5 p^T H^-1p`, giving a per-transition accounting certificate.
Across 500 full-SPD systems, momentum and energy residuals remain below
`2.80e-14` and `2.42e-13`. The position chart is Euclidean; Lie-group pose
integration remains outside this result.

## Round 253 research note

Body angular velocity advances orientation by
`R_(k+1)=R_k Exp(dt [omega]_x)`, with series-stable Rodrigues coefficients.
Five hundred quaternion-oracle cases and both frame equivariances pass. Over
10,000 steps, the SO(3) residual is `6.71e-13`, but naive Cartesian translation
accumulates `4.81e-13` error and fails its `2e-13` gate. The result remains 9/10
pending a separately evaluated compensated-position state.

## Round 254 research note

Kahan translation stores a correction `c` and updates with
`y=d-c`, `p'=p+y`, `c'=(p'-p)-y`. It repairs the Round 253 sequence from
`4.81e-13` to `4.44e-16`. On a 100,000-step mixed-scale sequence it reduces naive
error from `6.30e-10` to `2.76e-13`, still above the fixed `2e-13` threshold.
The result remains 9/10 and motivates a multi-component floating expansion.

## Round 255 research note

Each Cartesian coordinate now retains a non-overlapping expansion built by
error-free `TwoSum` residuals. The exposed position is `math.fsum(partials)` and
the partials remain causal state. Both earlier regressions pass unchanged; the
100,000-step mixed-scale error is zero, and a separate 50,000-step sequence over
roughly 400 binary exponent levels matches `math.fsum` exactly with at most 11
partials. Combined with exponential-map SO(3), pose kinematics is accepted.

## Round 256 research note

For body angular midpoint `omega_m`, solve
`I(omega_1-omega_0)+dt omega_m x I omega_m=u`. Dotting with `omega_m`
eliminates the gyroscopic term and gives the exact discrete rotational work;
midpoint translation provides the matching linear identity. Across 500 random
SPD inertias, the maximum combined energy-work residual is `3.71e-13`, while
1,000 torque-free steps preserve energy to `2.34e-13`.

## Round 257 research note

For a world impulse `P` at point `c`, bodies receive `P,-P` and body moments
`R_i^T((c-p_i) x (+/-P))`. Summing orbital and spin contributions reduces both
internal linear impulse and world torque to zero. Across 200 populations through
six bodies, total torque residual is `4.00e-15` and momentum drift `3.55e-15`.
The composition is atomic, but interaction impulses are supplied rather than
solved from constraints or collisions.

## Round 258 research note

At a supplied point contact, project both bodies' translational and rotational
mobility onto the normal to obtain `k_n`. An approaching relative velocity uses
`j=-(1+e)v_n/k_n`; separation uses `j=0`. This yields
`v_n^+=-e v_n` and energy change
`j v_n+0.5 j^2 k_n<=0`. Across 1,000 cases, maximum restitution residual is
`2.66e-15`, with exact Newton-third-law impulses and no positive energy change.

## Round 259 research note

For constant relative sphere motion, solve the earliest root of
`||r+t v||^2=R^2` with a cancellation-resistant quadratic form. The root yields
the event normal and point, which feed the full-inertia restitution law. Across
1,000 constructed impacts, time, surface, and restitution residuals are
`1.80e-15`, `3.66e-15`, and `1.33e-15`. Initial overlap refuses because its
causal impact lies before the query interval.

## Round 260 research note

Eliminating normal impulse through restitution turns full normal/tangent mobility
into an SPD tangent quadratic over `||t||+c^Tt<=r`. One thousand supported
impacts satisfy restitution, Coulomb, passivity, and dense-oracle tests. The round
remains 9/10 because golden refinement moves `7.07e-9` away from an exact
symmetric angular-grid minimizer when objective differences are below floating
resolution. The physical reduction is correct; candidate selection needs repair.

## Round 261 research note

A versioned selector compares the exact angular-grid candidate with golden
refinement and requires improvement beyond `64 eps` at objective scale. This
reduces the symmetric error to `2.22e-16` and preserves 1,000 full-coupling cases.
The round remains 9/10 because branch coverage was accumulated only from random
cases: all random slips refine, while the separately tested symmetric tie selects
the grid but was omitted from that coverage set.

## Round 262 research note

Without changing the tie-aware solver, construct 64 exact angular-grid minima,
64 off-grid minima, and 32 interior sticks. All take their intended selection
paths under recorded source hash `563af4...2229`. The same 1,000 full-coupling
impacts and 100 dense oracles preserve `2.22e-16` symmetric error, zero positive
energy, and all restitution/Coulomb bounds. The single-pair result is accepted.

## Round 263 research note

Stacking normal contact Jacobians gives `A=JM^-1J^T`; exact active-set solution of
`0<=lambda perpendicular to A lambda-d>=0` satisfies simultaneous local Newton
targets. Across 500 graphs, complementarity is zero and independent QP objectives
agree, yet kinetic energy increases by up to `118906.32`. Thus local Newton
restitution is energetically inconsistent under coupling. A global passive impact
law is required before simultaneous impact can be accepted.

## Round 264 research note

A proposed compression solve with demand `-min(u,0)` followed by capped expansion
fails 2/10 gates. The claimed energy identity differs from direct work by
`139249.79`; 209/500 graphs gain energy. Coupling can activate a contact with
`u_i>0`, for which clamping removes the term needed to prove
`u^T lambda=-lambda^T A lambda`. The correct inelastic LCP must use demand `-u`
for all contacts before applying any restitution scaling.

## Round 265 research note

The corrected compression LCP uses the full velocity vector:
`0<=lambda_c perpendicular to A lambda_c+u>=0`. Its complementarity identity
gives `u^T lambda_c=-lambda_c^T A lambda_c`. For the scaled impulse
`lambda=alpha lambda_c`, kinetic-energy change is therefore
`0.5 alpha(alpha-2)lambda_c^T A lambda_c`, nonpositive for `alpha in [1,2]`.
The requested `alpha=1+e` is capped only as needed to retain graph-wide
nonpenetration. Across 500 graphs through eight contacts, 186 caps are exercised,
energy gain is zero, and the identity residual is `1.72e-13`; the earlier local
Newton construction gains up to `118906.32` on the same population.

## Round 266 research note

Projected Gauss-Seidel now solves the same full-velocity compression LCP with
work recorded per stored CSR matrix term. A transition is exposed only after
complementarity, nonpenetration, and graph-wide energy-work certificates pass.
Across 300 small graphs the post-velocity difference from exact enumeration is
at most `9.84e-10`. Active 16-, 32-, and 64-contact chains require `39,560`,
`307,474`, and `2,505,530` matrix terms, versus an infeasible `2^64` exact search
at the largest size. A local `1e-10` stopping tolerance initially produced a
`3.54e-6` global work error and was correctly refused; `1e-13` optimization
tolerance passes the unchanged physical certificate.

## Round 267 research note

After passive normal impact, define tangent slip `g_i=P_iG_iq_n` and restrict
friction to the graph-wide ray `tau_i=-beta g_i`. Its exact energy change is
`-beta sum ||g_i||^2+0.5 beta^2K`. The unconstrained ray minimizer is capped by
all Coulomb radii and by any coupled normal velocity that decreases under the
tangent impulse. Across 500 graphs, cone, normal, and free limits activate 474,
155, and 11 times; no energy gain occurs and maximum remaining normal penetration
is `1.74e-13`. This is globally passive ray optimization, not yet maximum
dissipation over the complete product of friction cones.

## Round 268 research note

Independent tangent coordinates define a convex quadratic over per-contact
Coulomb disks intersected with coupled normal half-spaces. Of 500 graphs, 497
return feasible KKT-certified solutions; 432 strictly improve the Round 267 ray,
and none of 5,000 random feasible points improves the reported objective. The
round remains 9/10 because three SLSQP terminations are unsuccessful and safely
abstain, despite feasibility errors no larger than `1.16e-8`. A new round must
restore feasibility and termination without weakening this gate.

## Round 269 research note

Replacing optimizer metadata with complete convex certificates recovers exactly
the three Round 268 abstentions and preserves 497 prior outputs bitwise. The round
still remains 9/10: one recovered candidate lies `1.39e-7` outside its Coulomb
disk, beyond the independent `2e-8` physics gate even though it is inside the
broader `2e-6` KKT tolerance. Convex optimality proximity and physical
admissibility must be certified separately; radial feasibility polishing is next.

## Round 270 research note

Uniformly contracting only optimizer-unsuccessful tangent vectors toward the
feasible zero impulse restores their Coulomb disks, after which every KKT and
physics quantity is recomputed. Cases `212,438,463` are polished; all 497 prior
successes remain bitwise unchanged. Across the identical 500 graphs, maximum
polishing cost is `1.17e-6`, KKT stationarity is `1.58e-6`, no energy is added,
and none of 5,000 feasible samples improves the solution. Staged product-cone
maximum dissipation is accepted.

## Round 271 research note

A stable contact identity now carries regime, age, event, tangent displacement,
and cumulative slip distance across observations. The displacement is parallel-
transported by the minimum rotation between normals; 100 rotations preserve its
norm to `1.69e-21` and tangency to `1.06e-22`. Entry/exit speed hysteresis yields
one transition through 102 noisy observations. Three hundred product-cone outputs
compose into 674 separation, 49 stick, and 599 slip states. Memory is observational
and nongranting; compliance and persistent force feedback remain unmodeled.

## Round 272 research note

Transported elastic displacement now enters a radial return map with yield radius
`mu N/k`; traction is `-k e` and overflow accumulates as plastic slip. The
implicit constitutive step satisfies absorbed work minus stored-energy increase
greater than or equal to zero. Across 500 populations, all separation, zero-
friction, stick, and slip regimes occur; energy balance is exact, cone residual is
`3.55e-15`, and internal torque residual is `6.39e-14`. Normal load remains a
supplied input and body state is not yet integrated.

## Round 273 research note

A frozen-configuration Moreau step solves persistent normal loads, fixed-world
support reactions, gap complementarity, and semi-implicit spatial body updates.
Substantive mechanics pass across 500 populations, but the round remains 9/10:
the reduction harness compares contact-after-free evolution with impact applied
to the initial velocity, producing `0.0464941` error from omitted torque-free
gyroscopic evolution. The unchanged contact stage must be evaluated at `q_free`.

## Round 274 research note

Under unchanged solver hash `79e1d15e...75b3705`, initialize the accepted
inelastic projection at each Moreau step's recorded `q_free`. Across 500
full-inertia populations, post velocity, impulse, mobility, and contact energy
agree exactly; the independently reconstructed external/gyroscopic update agrees
to `4.44e-16`. Round 273 remains 9/10 historical evidence, while the correctly
staged persistent normal transition is accepted.

## Round 275 research note

Directly applying the passive radial-return traction after the passive normal
Moreau projection fails compositionally: 634/1,000 graphs penetrate and 179 gain
kinetic-plus-stored energy, despite every child certificate passing. Tangential
force changes normal velocity through cross mobility, while explicit force
application adds a finite kinetic quadratic. The next system must jointly solve
endpoint normal complementarity and radial return with `Delta s=dt Bv_1`; the
backward-Euler endpoint work then supplies a combined passivity identity.

## Round 276 research note

Exact normal-mode enumeration plus nonlinear endpoint radial return jointly solve
the coupling rejected in Round 275. Of 500 graphs, 498 certify and two safely
abstain; all 228 matched penetration and 65 energy failures are repaired. Maximum
penetration is `2.08e-17`, positive combined energy is zero, and the energy
identity residual is `2.80e-14`. The round remains 9/10 only because its harness
requires exact-zero negative dissipation and observes `8.80e-32`, inconsistent
with the declared `2e-7` numerical tolerance.

## Round 277 research note

Applying the declared dissipation tolerance repairs the Round 276 evidence rule,
and all recorded/fresh mechanics bounds pass. The round nevertheless remains
9/10 because 99/100 fresh graphs certify. The sole abstention is a highly
off-center single contact that remains uncertified even at `1e-3` residual
tolerance; only a `5.77e-3`-residual state appears under a physically unacceptable
`0.1` threshold. This motivates explicit paradox-aware conditional semantics.

## Round 278 research note

For one contact, the classical regimes admit an independent complete decision
procedure: inactive feasibility is direct, stick is a 3-by-3 linear solve, and
slip alignment reduces under `t=tan(theta/2)` to a quartic whose real roots can
all be checked. Across 500 fresh problems every production acceptance has an
algebraic witness, while four production abstentions also have witnesses. The
historical Round 277 case has a stick witness at `5.87e-17` residual, correcting
the earlier inconsistency hypothesis to numerical search failure.

## Round 279 research note

Complete one-contact regime witnesses are now injected as deterministic starts
into the joint nonlinear solve, while final acceptance remains governed by the
original complementarity, radial-return, gap, passivity, and identity checks.
This repairs all four abstentions in the frozen 500-case population and certifies
1,000/1,000 fresh cases. Maximum joint residual is `2.89e-15`, positive combined
energy and negative dissipation are zero, and 150 multicontact comparisons are
bitwise unchanged. Analytic reasoning therefore improves numerical reliability
without bypassing the safety certificate boundary.

## Round 280 research note

For a fixed active mask, cross-contact mobility terms become affine offsets when
all but one contact are held fixed. This permits exact conditional inactive,
stick, or slip updates followed by deterministic block sweeps. Used only as
global nonlinear starts, forward/reverse sweeps improve a two/three-contact
population from 294/300 to 300/300 certified, with zero positive combined energy
and `3.02e-14` contact-reversal error. This is a useful structured iteration,
not a proof of globally complete multicontact convergence.

## Round 281 research note

A stratified promotion audit covers 25 systems at each contact count from two
through five. Assistance certifies 100/100 versus baseline 98/100, loses no
baseline state, preserves passivity, and agrees across six/twelve sweep budgets
and nontrivial contact permutations. Median and p95 paired overhead are `2.47x`
and `4.21x`. The policy is therefore default within the bounded active-mode
contract, while exponential scaling and real-time hardware use remain outside
the demonstrated boundary.

## Round 282 research note

Normal complementarity can be embedded through the Fischer-Burmeister function
while tangential elastoplasticity remains a radial projection equation. Solving
the resulting `3n` residual avoids explicit normal active masks. Thirty-two
independently feasible mixed-regime SPD operators certify through 64 contacts;
maximum certificate residual is `7.36e-11` and median 64-contact runtime is
`1.78 s`. This establishes non-enumerative operator feasibility, not polynomial
iteration complexity or rigid-body execution.

## Round 283 research note

Spatial assembly of the non-enumerative operator matches the bounded solver on
98/100 cases and certifies 39/40 systems from 8 through 24 contacts. Momentum,
gap, cone, dissipation, pose, and frame gates pass. The round remains 9/10 because
its passivity gate demands exact zero and observes `5.16e-10` positive combined
energy, despite the declared `2e-7` certificate tolerance and `1.17e-7` identity
residual. Spatial promotion is withheld pending an unchanged-solver replay.

## Round 284 research note

Hash-frozen unchanged mechanics pass a tolerance-consistent replay. Fifty fresh
small systems agree with the bounded reference, and 19/20 fresh 8–24-contact
systems certify. Maximum positive combined energy is `3.45e-10`, negative
dissipation is zero, and the identity residual is `6.88e-8`, all inside `2e-7`.
Certified non-enumerative spatial advancement is therefore accepted
conditionally; routing and hardware remain separate boundaries.


## Round 285 research note

A deterministic solver router cross-checks both formulations through three
contacts, uses bounded active modes primarily through five with scalable
fallback, and routes larger systems non-enumeratively. All 140 ordinary branch
cases certify, maximum cross-check error is `4.75e-7`, and every one of 20 forced
disagreement/failure cases returns no state. This composes exact bounded and
scalable reasoning without hiding solver provenance or weakening certificates.

## Round 286 research note

A temporal wrapper reconciles contact identity across birth, retention,
reordering, release, complete separation, and re-entry. A 50-step rollout has
zero replay error, `5.55e-16` frame/reorder error, and explicit dissipation of
released stored energy. The round remains 9/10 because its attempted failure
injection still certified; atomic failure semantics therefore require a
guaranteed resource-refusal replay.

## Round 287 research note

Hash-frozen temporal mechanics replay the complete 50-step lifecycle and pass a
guaranteed resource-refusal test. The causal statuses propagate from bounded
mode-budget refusal through cross-check unavailability to temporal abstention;
no next state is returned and the prior world is unchanged. This accepts atomic
temporal physical state updates from structured contact observations while
leaving perceptual discovery and uncertainty unresolved.

## Round 288 research note

Contact identity inference is formulated as covariance-normalized global
assignment in body-local geometry, with bounded missed-frame persistence and
near-tie refusal. A 50-frame noisy moving-body sequence has zero swaps, exact
order invariance, `4.44e-16` frame error, successful occlusion reacquisition, and
100% declared three-sigma position coverage. This closes structured association,
not raw sensor perception or empirical noise calibration.

## Round 289 research note

The structured tracker and temporal physics are composed atomically under
explicit uncertainty and material policies. Forty noisy frames advance with
zero swaps, zero positive temporal energy, exact order invariance, and
`4.44e-16` frame error. Ambiguity, excessive uncertainty, and physics failure
each return no next state. This completes a sensor-agnostic structured
observation-to-physical-world transition, not raw multimodal perception.

## Round 290 research note

Calibrated tactile, force-contact, and proximity measurements are transformed
through supplied extrinsics, time-gated, consistency-tested, and fused by inverse
variance into the structured contact schema. One hundred frames fuse with 100%
declared three-sigma coverage, reduced uncertainty, exact order invariance, and
`4.44e-16` frame error; conflicting modalities emit no detection. Device-level
calibration and raw-signal interpretation remain external.

## Round 291 research note

Calibrated multimodal fusion is composed atomically with tracking and certified
temporal physics. Twenty-eight fused frames and two explicitly empty frames
advance with one stable identity, zero positive temporal energy, exact order
invariance, and `5.55e-16` frame error. Clock mismatch, unavailable evidence,
sensor conflict, and physics refusal remain causally distinct and state-free.
This accepts the semantic sensor-to-world architecture, not device deployment.

## Round 292 research note

The certified physical state supports counterfactual one-step wrench ranking.
Each bounded candidate is simulated from the identical prior state and scored by
target error, effort, and contact impulse. The analytic target fixture ranks
`plus, zero, minus`; replay is exact and frame-score error is `3.33e-16`.
Invalid, excessive, or uncertified candidates are rejected. The output remains a
nongranting proposal, separating physical reasoning from actuation authority.

## Round 293 research note

A deterministic beam propagates temporal bodies, gaps, and constitutive memory.
It matches all 27 exhaustive leaves at horizon three and uses 102 edges at
horizon eight versus 6561 full leaves. The round remains 8/10 because evaluation
incorrectly requires an overshooting eighth positive action and equality with a
108-edge upper bound. Source-frozen terminal-cost and complexity evaluation is
required before acceptance.

## Round 294 research note

Source-frozen evaluation shows that seven positive actions followed by coasting
has lower score (`1.51804`) and final tracking error (`0.000139`) than an eighth
push (`1.59249`, `0.035365`). Exact beam-fill work is 102 edges, below the 108
bound and 6,561 full leaves. Exhaustive-small equivalence and opposite-target
sensitivity pass, accepting bounded multi-step planning as nongranting physical
reasoning.

## Round 295 research note

Common actions are propagated across low/high-mass physical scenarios, pruning a
branch if either fails. Full horizon-four enumeration selects
`strong,moderate,zero,zero` and reduces worst-case cost from `0.21672` for the
nominal sequence to `0.14140`. The round remains 9/10 only because the gate
hard-codes a narrower-probe sequence; source-frozen semantic evidence is needed.

## Round 296 research note

With the robust planner source frozen, semantic evaluation replaces the invalid
exact-sequence expectation. Complete enumeration over the declared low/high-mass
scenarios selects `strong,moderate,zero,zero`, distinct from the nominal
`strong,moderate,moderate,zero`, and reduces worst-case cost from
`0.2167203439` to `0.1413956364`. All 10 gates pass, accepting bounded
finite-scenario robustness as proposal-only physical reasoning while leaving
distributional generalization and closed-loop stability unclaimed.

## Rounds 297-298 research note

A one-step common-action certificate uses `V_next <= rho V + epsilon` across
low/high mass scenarios. Although every admitted action satisfies the inequality,
recursive feasibility fails: the first rollout loses the low-mass branch, and a
frozen-source slack correction retains only 43/200 broader lattice decisions.
The counterexample exposes a task-definition error: the controller actuates x,
but the Euclidean Lyapunov norm also penalizes unregulated gravity/contact motion.
A positive-semidefinite controlled-subspace metric is required before stability
can be reconsidered.

## Round 299 research note

The corrected certificate uses a positive-semidefinite task metric supported by
the wrench-action span. With `P=diag(1,0,0)`, all 200 decisions over five
x-errors, two masses, and 20 feedback steps remain recursively feasible and obey
`V_next <= 0.8 V + 0.005`; all trajectories enter and preserve `V<=0.025`.
Unsupported y-axis metrics reject. The result establishes finite-lattice
practical stability for the declared x task without claiming regulation of the
remaining physical state.

## Round 300 research note

A discrete control-barrier constraint `h_next >= (1-alpha)h` is imposed jointly
with the task-space Lyapunov inequality for every mass scenario. In a near-wall
fixture it replaces the unconstrained `force_+20` preference with `force_+10`.
All 120 closed-loop decisions preserve the declared wall, with minimum realized
margin `0.0159134759`. The result concerns a supplied linear barrier; deriving
safe sets from uncertain environment geometry remains future work.

## Round 301 research note

Persistent nonvisual tracks yield deterministic, frame-covariant conservative
relations, but directly converting a compliant support gap into a rigid
body-center half-space makes the joint controller infeasible. This negative
result separates free-space geometric barriers from contact complementarity
coordinates. The latter must be certified using scenario-specific predicted
gaps from the physical solver.

## Round 302 research note

Scenario-specific terminal gap coordinates enable direct nonpenetration
filtering for compliant tracked contacts. Forty feedback decisions satisfy both
CLF and gap barriers. Exact numerical gap covariance fails at an active-set
boundary (`2.249e-5 m` discrepancy), despite identical action and safety truth
values. The negative result motivates a source-frozen semantic covariance audit.

## Round 303 research note

Source-frozen semantic evaluation confirms frame-invariant action and
nonpenetration truth across all declared scenarios, with 40 jointly certified
feedback decisions. The active-contact gap discrepancy (`2.2490159e-5 m`) is
bounded and disclosed rather than treated as exact covariance. This accepts
tracked-contact safety while leaving unseen free-space geometry unresolved.

## Round 304 research note

Exact relative-segment minimization filters uncertain spherical obstacle beliefs
and detects collisions missed by endpoint tests. All 120 rollout decisions remain
safe. The sole negative gate compares names for identical zero wrenches across
libraries, requiring source-frozen physical-action covariance evaluation.

## Round 305 research note

Source-frozen evaluation compares physical wrench tensors and finds zero frame
error despite differing action labels. Mid-segment detection, conservative
uncertainty inflation, and all 120 safe decisions replay. This accepts spherical
swept-volume reasoning for declared beliefs without claiming their perceptual
generation or general shape safety.

## Round 306 research note

A constant-velocity Gaussian estimator maintains persistent noncontact sphere
beliefs with deterministic association, covariance propagation, extent updates,
bounded occlusion, and explicit retirement. Two sealed trajectories achieve
millimeter-scale center/radius error and directly drive swept-volume intervention.
The evidence concerns spherical detections and does not establish general shape
or crowded-scene perception.

## Round 307 research note

For fixed-orientation ellipsoid beliefs, the minimum Mahalanobis quadratic along
the relative segment is analytic. Conservative axis inflation incorporates
robot radius and belief uncertainty. The method preserves 120 safe decisions and
admits a safe action rejected by a circumscribed sphere for a long-thin object,
showing reduced conservatism from directional physical geometry.

## Round 308 research note

Ellipsoid extent is represented by the SPD tensor `E=R diag(a^2)R^T` and fused
in log-Euclidean coordinates, avoiding nonphysical eigenvector sign comparisons.
Sealed point observations recover axes within `0.153 mm`; tensor covariance under
frame rotation holds to `2.78e-17`. The estimated tensor reconstructs the safety
belief and directly drives oriented swept-volume intervention.

## Round 309 research note

Midpoint ellipsoids inflated by a rotational Hausdorff bound enclose continuous
constant-angular-velocity motion within each time slice. The construction detects
a 90-degree long-axis sweep missed by frozen geometry; certified margins converge
under refinement and 120 feedback decisions remain safe. Angular acceleration
and rotation estimation are not yet covered.

## Rounds 310-311 research note

Distinct eigenvalues label ellipsoid axes, so only four proper sign flips—not 24
axis permutations—preserve the ordered physical representation. Correcting this
removes orientation jumps. A second failure remains: one pose cannot identify
angular velocity, yet the estimator contracts angular covariance at
initialization, biasing a two-sample fast estimate and missing a sweep collision.

## Round 312 research note

Angular velocity is now treated as unobservable from one orientation. The first
pose retains prior covariance; the second performs the `SO(3)` finite difference.
This yields continuous frame-covariant ordinary estimates and a fast estimate
within `1.54 rad/s`, sufficient to reject the next rotation-only sweep missed by
frozen geometry.

## Round 313 research note

Three orientations accurately identify ordinary constant angular acceleration,
but acceleration becomes temporarily unobservable after occlusion until two
consecutive velocity estimates return. The initial accelerated collision fixture
also remains outside the thin ellipsoid at 51°, motivating a corrected near-90°
quadratic-geometry test.

## Round 314 research note

Angular-acceleration observability now follows the derivative hierarchy: after
occlusion, one velocity observation establishes a baseline and a second identifies
acceleration. The corrected estimator recovers `13995.84 rad/s^2` from a
`14000 rad/s^2` trajectory. In the matched quadratic-motion fixture, the
acceleration-aware near-90-degree ellipsoid sweep abstains while the
constant-velocity approximation permits a proposal. The claim is limited to the
declared constant-acceleration family; innovation-based model-mismatch detection
is required before extending it to time-varying dynamics.

## Round 315 research note

Normalized `SO(3)` prediction innovations support deterministic selection among
constant orientation, velocity, and acceleration, plus explicit mismatch and
dwell-based recovery. An unseen jerk produces normalized innovation `6737.21`
and a `0.5800 rad` reachable-angle inflation. The safety-contrast gate fails:
innovation is necessarily post-observation and cannot anticipate an arbitrary
unseen disturbance. Causal pre-observation protection requires a declared jerk
bound whose `J_max t^3/6` remainder enters the swept reachable geometry.

## Round 316 research note

A finite angular-jerk norm bound supplies the causal remainder missing from
innovation monitoring. At horizon `t`, `J_max t^3/6` is added to propagated
angular uncertainty and converted to a Hausdorff enclosure of the ellipsoid.
The zero-bound case exactly reduces to the prior certificate. In the decisive
fixture, nominal constant acceleration proposes, while the reachable set abstains
before an admissible `1.58333 rad` rotation penetrates nominal geometry at
quadratic `0.252475`. The theorem remains conditional on correct calibration of
`J_max`; finite-sample coverage is the next boundary.

## Round 317 research note

Episode-maximum jerk residuals are calibrated separately by embodiment and motion
regime using finite-sample conformal rank `ceil((n+1)(1-alpha))`. Held-out group
coverage is `0.92` and `0.91`, with exact Clopper–Pearson intervals, and unknown
groups abstain. The bound drives Round 316 safety unchanged. Acceptance is
withheld because decimal fixture construction yields `9500000.000000002` rather
than the preregistered exact `9500000`; integer-unit calibration is required for
canonical cross-platform reproduction.

## Round 318 research note

Representing episode maxima as integer jerk quanta removes binary-decimal drift
from conformal order statistics. Rank 45 selects exactly `9,500,000` quanta;
canonical round trips and record permutations preserve the complete artifact, and
dispatch produces exact `9500000.0 rad/s^3`. The resulting bound reaches the
bounded-jerk certificate unchanged. The remaining measurement problem is to
derive conservative episode maxima from noisy, irregular, and occluded
orientation observations on `SO(3)`.

## Round 319 research note

For each contiguous observation segment, relative orientations are mapped to an
`SO(3)` logarithm chart and regressed on actual `[t,t^2/2,t^3/6]` coordinates.
The cubic coefficient is jerk; a bounded geodesic observation error is propagated
through the pseudoinverse operator norm before upward integer quantization.
Analytic cubic error is `1.71e-15 rad/s^3`, frame covariance holds, and injected
noise is conservatively covered. No derivative window crosses an occlusion gap.
The result remains conditional on calibrating the orientation-error premise.

## Round 320 research note

Orientation uncertainty is calibrated from the invariant geodesic residual
`||Log(R_obs R_ref^T)||`, upward-quantized in microradians and grouped by device,
estimator version, and regime. The arm group selects rank 45 and bound
`0.00054 rad`; held-out group coverage is `0.92 / 0.91`. Every group names its
reference provenance, and unknown groups abstain. Since conformal validity still
depends on exchangeability, deployment exceedances require sequential monitoring.

## Round 321 research note

A groupwise Bernoulli likelihood-ratio e-process monitors labeled bound
exceedances with anytime validity. Under `alpha=0.1`, alternative `q=0.3`, and
`delta=0.05`, sustained drift alarms on the third exceedance and permanently
withdraws the affected bound. Optional stopping is replay-invariant; repeated
null populations alarm at frequency `0.039`. This evidence applies only when
labels arrive and motivates an auditable delayed-label commitment layer.

## Round 322 research note

Hash-chained commitments bind predictions and bounds before delayed reference
labels arrive. Outcomes drain into the e-process in event order, independent of
arrival order; unresolved prefixes block and censored events are skipped rather
than treated as covered. Completion `0.6` explicitly withdraws monitoring, while
delayed exceedances preserve the sticky drift alarm. These components now require
a schema-driven no-code artifact compiler for external robotics teams.

## Round 323 research note

A strict JSON policy compiles paired orientation data and timestamped episodes
into one canonical artifact containing uncertainty calibration, derived jerk
scores, bounded-safety parameters, sequential monitoring, and delayed-label
semantics. The 298-episode bundle is `229,971 bytes`, invariant to record order,
and rejects unit, frame, role, provenance, or integrity failures before use. Its
`11,145,000 rad/s^3` arm bound reaches swept safety unchanged. A portable runtime
ABI is required to separate deployment consumption from research implementation.

## Round 324 research note

A minimal runtime verifies canonical bundle bytes and selects an exact deployment
group without importing calibration or training code. The selected 1,650-byte
configuration names all state fields, units, provenance, monitoring policies, and
non-authority flags; cross-process hashes match and startup takes `6.85 ms` in the
sealed fixture. Language-neutral golden vectors are required before claiming
equivalence outside Python.

## Round 325 research note

An independent JavaScript parser verifies Python-canonical bundle hashes and
rejects all declared integrity and JSON edge vectors. Public conformance is
withheld at 7/10 because numeric lexeme wrappers required for canonical hashing
leak into returned configuration values. The correction must preserve the wrapper
AST for identity calculation while recursively unwrapping a distinct public JSON
view; public re-encoding must not be mistaken for canonical evidence.

## Round 326 research note

Canonical numeric lexemes now remain private to a symbol-marked JavaScript AST;
identity is computed before a recursive finite-number public conversion. The
public view contains no wrappers and exactly matches Python configuration identity,
`11,145,000 rad/s^3`, `0.00054 rad`, and monitoring policy values. All prior
negative vectors remain passing. Native C++ conformance is the next robotics
integration boundary.

## Round 327 research note

An independent C++17 parser, SHA-256 verifier, group selector, and standard-layout
adapter reproduces Python/JavaScript identity and all declared error vectors under
a warning-clean build. The `401,920`-byte binary starts in `90.70 ms` with sampled
peak RSS `13.82 MB`. Native integration is still configuration-only; the bounded-
jerk ellipsoid geometry must be ported and compared numerically before robotics
middleware integration.

## Round 328 research note

A fixed-capacity, allocation-free C++17 evaluation region now reproduces the
Python bounded-angular-jerk rotating-ellipsoid certificate for six declared
fixture families. Safe/unsafe decisions agree exactly; the maximum quadratic-
margin discrepancy is `7.11e-15`, and global-frame covariance differs by
`1.42e-14`. Invalid and non-finite inputs fail closed. Sampled 32-slice kernel
latency is `2.824 us` median and `3.177 us` p99 on the evaluation workstation;
this is not a hard-real-time bound. The next boundary is deterministic conjunction
across all obstacle beliefs for each candidate action.

## Round 329 research note

A fixed-capacity native filter now composes the bounded-jerk certificate over all
declared candidate-action and obstacle-belief pairs. Independent Python and C++
compositions agree in decision, stable witness, and margin to `1.11e-16`; invalid
batches expose no partially admissible action. The maximum declared 16-by-32
batch evaluates all 512 pairs in a sampled `1.280 ms` median and `2.084 ms` p99.
These measurements do not establish WCET. A versioned C ABI with caller-owned
buffers is required before robotics middleware adapters can consume the filter.

## Round 330 research note

The native filter now exposes a fixed-layout C ABI with explicit structure sizes,
version, units, frames, capacities, caller ownership, and stable fail-closed status
codes. A separately compiled C17 consumer preserves Round 329 decisions and
witnesses; 13 invalid-call vectors leave outputs unchanged. The observed x64
layouts are `80 / 64 / 224 / 48 / 40 bytes`. This evidence is toolchain- and
architecture-specific; an offline, relocatable CMake SDK must test build and
installation portability before middleware integration.

## Round 331 research note

An offline CMake SDK now preserves the fixed C ABI through build-tree and relocated
install-tree C17 consumption. Release and Debug semantics agree; two installations
have byte-identical eight-file manifests, including a `30,720`-byte DLL. The
installed metadata makes compiler, architecture, units, frames, capacities, and
non-authority machine-readable. Only MSVC x64 was locally available; GCC, Clang,
and other architectures remain untested. The next physical abstraction groups
multiple swept robot bodies under one candidate action.

## Round 332 research note

The native model now represents one robot action as grouped swept body segments
and applies a conjunction over every body-obstacle pair. Stable witnesses identify
the minimum-margin body and obstacle; independent Python/native error is at most
`1.11e-16`. The declared maximum evaluates all 2,048 pairs. The upstream gap is
deriving these world-frame bodies from the robot's joint model and state.

## Round 333 research note

A native SE(3) product-of-exponentials tree now derives link transforms, capsule
centerlines, and spatial/body Jacobians from revolute, prismatic, and fixed joint
coordinates. Transform and capsule reference errors are zero; finite-difference
Jacobian discrepancies remain below `1.11e-10`. Storage permutation and global-
frame covariance hold. The unresolved geometric problem is continuous curved
motion between joint states, which endpoint capsules alone do not cover.

## Round 334 research note

A nested analytic sphere hierarchy now covers capsule motion under declared
linear joint interpolation. Each midpoint sphere includes spatial-cell extent and
a telescoping joint-displacement bound; dense containment slack is numerical zero.
The cover catches a half-circle collision missed by endpoint chords and preserves
unsafe witnesses under refinement. A five-link level-3 cover contains 425 spheres,
requiring direct obstacle certification beyond the 64-body batch interface.

## Round 335 research note

A single native transaction now generates the full nested joint-motion cover and
checks every sphere against every bounded rotating obstacle. It preserves the
half-circle collision counterexample and agrees exactly with independent Python
all-pairs margins. The five-link, 32-obstacle fixture evaluates 13,600 pairs in a
sampled `35.613 ms` median. This closes the external-obstacle path for declared
linear joint interpolation; articulated self-collision remains unmodeled.

## Round 336 research note

The nested joint-motion cover now supports pairwise self-collision rejection for
temporally overlapping cells under an explicit stable-ID collision matrix. Native
and independent Python separation values agree exactly, and the maximum fixture
enumerates 18,390 pairs. Retained coarse cells can reject a physically separated
fixture, so the method is conservative but incomplete. External and self evidence
must next be composed into one atomic geometric proposal certificate.

## Round 337 research note

External-obstacle and self-collision evidence now compose atomically without
short-circuiting. The unified certificate preserves both subcertificates and
encodes all four blocking-domain outcomes. A level-3 fixture evaluates 255
external and 9,195 self pairs in a sampled `862 us` median. This closes the
declared geometric feasibility chain but does not constrain joint rates,
accelerations, torques, or dynamics.

## Round 338 research note

Linear joint paths now carry an analytic time-parameterization certificate. For
constant progress and cubic smoothstep, closed-form derivative extrema yield
exact per-joint velocity and acceleration ratios and minimum durations. Native
and independent formulas agree with zero observed error, and all four independent
rate-feasibility outcomes pass. The rate certificate composes with the geometric
certificate but remains a kinematic proposal: inverse dynamics and actuator
feasibility are not inferred.

## Round 339 research note

A fixed-capacity recursive Newton-Euler kernel now evaluates required generalized
effort for declared fixed-base rigid trees with revolute, prismatic, and fixed
joints. Closed-form pendulum/prismatic cases and an independently implemented
spatial-algebra reference show zero observed effort error. A finite-difference
kinetic-energy check supports the power identity, while frame covariance and
linearity tests constrain sign and transform conventions. These results establish
model-required effort only; actuator supply and hardware authority are separate.

## Round 340 research note

Required joint effort now maps through a signed motor/joint speed ratio and a
direction-aware efficiency convention that preserves a nonnegative modeled loss
for motoring and regeneration. Piecewise-linear signed effort-speed envelopes,
quadrant permissions, and bounded peak exposure produce stable feasibility
witnesses. Independent analytic mappings and envelope boundaries show zero
observed error. This constrains declared actuator capability but does not model
the electrical bus or temperature-dependent continuous capability.

## Round 341 research note

Actuator effort and speed now induce current, back-EMF, terminal voltage, copper
loss, and passive lumped temperature state under declared electromechanical and
thermal parameters. Exact single-node and 2x2 matrix-exponential two-node updates
are checked against analytic and tight-step references. Independently integrated
ambient flow closes the thermal energy balance without a tautological residual.
This adds stateful electrical/thermal reasoning but does not establish parameter,
bus, battery, sensor, or hardware truth.

## Round 342 research note

The previously identity-linked physical stages now execute as one fixed-capacity
transaction. Required effort and motor inputs are derived internally rather than
accepted as disconnected claims. Eight independent physical blocker domains and
their simultaneous bitset retain complete subcertificates without short-circuit.
Mutable peak/thermal state commits only for an all-clear proposal, while invalid
models publish nothing. This closes atomic composition for declared fixed-base,
per-actuator/per-bus inputs but not shared-source coupling or parameter truth.

## Round 343 research note

Signed actuator terminal powers now aggregate by bus and couple through a lumped
source with internal resistance, charge/discharge limits, regenerative acceptance,
SOC, and bus capacitance. The static source uses an analytic low-current root; the
capacitive transient uses an implicit-midpoint identity that exactly accounts for
source, load, resistance loss, and capacitor energy. This establishes declared
shared-source feasibility, not battery chemistry, BMS behavior, or source truth.

## Round 344 research note

The dynamics boundary now includes a floating rigid base and declared stable
contacts. Newton-Euler balance forms the required base-origin wrench, including
COM offset, rotated inertia, gravity, acceleration, gyroscopic torque, external
load, and articulated reaction. Each contact occupies an exact convex set with a
circular Coulomb cone and normal-scaled COP/torsion bounds. Exact contact-set
projection and deterministic projected-gradient optimization return a balance
residual plus a separate convergence certificate. Twelve two-contact fixtures
match an independent constrained optimizer within `2.3286e-7` objective error.
This establishes feasibility conditional on declared contacts; it neither detects
contact nor models compliance, impact, persistence, terrain truth, or control.

## Round 345 research note

Floating support feasibility now composes atomically with the articulated tree,
actuator transmission/envelopes, electrothermal state, and shared electrical
source. The root spatial reaction is derived and transformed internally rather
than accepted as an unrelated claim. Every valid domain completes on physical
infeasibility, while exposure, temperature, and source state commit only for an
all-clear proposal. All five embedded records are byte-exact with standalone
replays, and cross-domain power/energy residuals remain near machine precision.
This closes declared-model whole-body composition, but stable contact is still an
input assumption rather than an inferred hybrid physical mode.

## Round 346 research note

Declared gap and contact-frame velocity intervals now induce conservative hybrid
modes, and only repeated determinate sustained modes become stable support. Impact
uses a closed-form restitution impulse and Euclidean projection of the unconstrained
tangential stopping impulse onto the Coulomb disk, which is maximum dissipative for
an isotropic block-diagonal contact-space mass. Randomized independent parity is
exact and sampled energy change is nonpositive. This result must not be generalized
to simultaneous rigid-body impact with off-diagonal contact mobility; that coupled
operator and product-cone KKT certificate remain the next research boundary.

## Round 347 research note

The independent-block restriction is removed for instantaneous impact. Contact
Jacobians and inverse body mass/inertia form a dense spatial mobility matrix, and
a product-Coulomb-cone quadratic program solves all impulses jointly. Off-diagonal
mobility is nonzero in the chain fixture; native impulses match an independent
convex optimizer within `1.29e-8`, preserve total momentum, dissipate energy, and
remain covariant. Singular redundant contacts and solver exhaustion abstain rather
than select unsupported impulses. This closes rigid instantaneous coupling, not
finite-duration deformation or force-memory dynamics.

## Round 348 research note: passive persistent contact

The instantaneous rigid-impact layer is extended by a finite-step lumped compliant
model. Its state comprises unilateral normal deformation, tangential elastic
displacement, plastic slip history, stored energy, and dissipation. Backward-Euler
contact evolution is coupled through the body-derived dense mobility operator. The
certificate accounts for contact work, stored-energy change, viscous and plastic
dissipation, elastic discretization loss, and mobility-update loss.

Sealed evaluation passes all 12 preregistered gates. The independent scalar energy
identity closes within `4.3845e-11 J`, and dense two-contact output agrees with an
independent fixed-point reconstruction within `3.8262e-11`. Timestep refinements are
Cauchy, the high-stiffness sequence approaches ABI-v17's `0.5 N s` rigid impulse,
and frame/contact reorderings preserve local physics. Transactional adapters connect
converged impact initialization, persistence observations, and finite support
wrenches without granting stable support or authority themselves.

The finding is limited to declared lumped parameters and deterministic numerical
execution. It is not evidence for material identification, continuum contact,
environment perception, feedback stability, or deployment safety. Round 349 will
test atomic multi-step propagation of these forces through whole-body feasibility.

## Round 354 research note: conservative contact-sensor evidence

We introduce a fixed-capacity evidence adapter over typed signed-gap and relative-
velocity intervals. Multi-sensor evidence is combined by intersection, then the full
four-dimensional box is enumerated at its 16 vertices. Publication requires a single
instantaneous hybrid mode across the box; impact stick/slip retains the effective-mass,
restitution, and Coulomb-friction semantics of the downstream contact model.

The adapter's deterministic midpoint is only a transaction value, not a statistical
estimate. Its accepted fixture composes through the complete physical pipeline with a
maximum residual of approximately $9.20\times10^{-10}$, while downstream solver,
support, actuator, thermal, and source failures still roll back atomically. These
results support conservative finite-interval adaptation, not perception accuracy,
calibration validity, probabilistic confidence, or hardware safety.

## Round 355 research note: bounded asynchronous transport

We extend the evidence boundary to asynchronous capture times by propagating interval
gap and contact-frame velocity through a bounded constant-acceleration differential
inclusion. Clock error becomes an elapsed-time interval rather than a timestamp
relabel. Arrival, calibration-validity, maximum-age, and per-identity accepted-time
watermark constraints reject temporally unsupported records.

Independent endpoint arithmetic and sampled trajectories confirm enclosure, and
wider uncertainty sets never shrink transported intervals. A nominal-age shortcut
fails an admissible clock-endpoint control. Accepted asynchronous evidence composes
through the existing contact and whole-body physical transactions without weakening
rollback. The result supports conservative finite-set transport under declared bounds,
not clock synchronization, motion-model identification, stochastic filtering, or
hardware safety.

## Round 356 research note: uncertain rotating coordinate frames

We add a conservative coordinate-change layer for contact velocity intervals. A
nominal relative $SO(3)$ transform maps the capture box, while a geodesic angular-error
bound contributes a norm-derived component remainder. Independent sampled rotations
enclose every capture-box corner, exact identity and quarter-turn controls hold, and a
shared world-basis change cancels from the relative local transform.

Angular uncertainty that crosses a hybrid contact threshold causes abstention. The
accepted zero-angle fixture composes through the prior asynchronous and physical
transactions without weakening rollback. Signed gap is preserved only under an
explicit same-physical-normal contract, so this result does not cover changing contact
geometry or angular point-velocity effects.

## Round 357 research note: moving-frame contact-point kinematics

We separate physical contact-point motion from coordinate rotation. After transforming
the capture record into the horizon frame, the adapter adds a bounded translational
origin velocity and the bilinear rigid-body term $\omega\times r$, then invokes the
existing temporal and contact-evidence pipeline. Exhaustive box corners verify the
cross-product enclosure, including right-hand-rule and operand-reversal controls.

For changing normals, the adapter separately certifies
$\dot g=n^Tv_p+\dot n^Td$. This quantity is not integrated or published: it remains a
certificate until a geometry-aware temporal model is validated. This prevents a rate
bound from being mislabeled as gap truth while preserving a composable same-normal path.

## Round 358 research note: residual changing-normal integration

Because the asynchronous baseline already integrates $V_{p,z}$, the changing-normal
adapter adds only $Q=\dot g-V_{p,z}$. Under a declared complete-interval constant
residual enclosure, $Q\Delta t$ conservatively corrects gap before hybrid-mode fusion.
Exact reduction at $n=e_z,\dot n=0$, sampled endpoints, and a double-counting negative
control distinguish the intended factorization from adding the full geometric rate.

## Round 359 research note: varying residual dynamics

For a residual rate that changes over the transport interval, we introduce a separate
derivative enclosure $J$ and add $\frac12J\Delta t^2$. This derivative is geometric;
it is not ABI-v25 point acceleration. ABI v29 replays the ABI-v27 certificate and uses
ABI-v25's baseline directly, avoiding the contradictory act of passing nonconstant
residual evidence through ABI v28's constant-residual contract. Zero derivative gives
an exact ABI-v28 reduction, while an affine negative control requires the new term.

## Round 360 research note: cubic geometry remainder

We refine the changing-geometry expansion by separating the capture derivative
$J_0$ from a full-interval residual curvature enclosure $K$. The resulting
$\frac16K\Delta t^3$ term encloses quadratic residual-rate trajectories. A zero-
curvature reduction recovers ABI v29, while omission of the cubic term fails an
admissible curved trajectory. Subdivision improves the tested local remainder width,
but we make no general convergence or event-localization claim.

## Round 361 research note: uncertain-horizon Taylor cells

We compose local Taylor models using clamped duration intervals for each relative-age
cell. This handles elapsed-time uncertainty that crosses cell boundaries without
choosing a nominal terminal cell. A one-cell partition recovers the global Taylor
model, while analytically shifted local data reproduce a quadratic residual trajectory.
The resulting interval sum is dependency-conservative, and local cells remain caller
declarations rather than a proved single global trajectory.

## Round 362 research note: conservative cell transitions

At every boundary we propagate both residual rate and its derivative through the cell's
curvature enclosure. The successor declaration must contain the full propagated boxes;
overlap alone can discard admissible states. This establishes componentwise continuity
of declared uncertainty across cells while retaining ABI-v31 publication. It does not
preserve the shared uncertainty correlation between $Q$ and $J$.

## Round 363 research note: correlated residual-derivative sets

We lift the separate $Q,J$ intervals to a two-dimensional affine set with shared
generator coefficients. Linear cell transitions preserve named generators, and a
dedicated curvature generator records newly introduced uncertainty. This excludes
impossible Cartesian box corners while remaining fixed-capacity. The containment test
is constructive and sufficient, not a complete general zonotope-containment solver.

## Round 533 research note: structured observation fusion

For each typed physical channel, current source intervals are combined by exact
intersection rather than averaging. Empty intersection is a witnessed contradiction.
When evidence is absent, an exact-lineage prior interval may expand by a declared
per-tick drift bound for a bounded age. The construction produces ABI-compatible
joint, quaternion-orientation, object, and contact state, but does not infer objects
or validate the upstream perception process.

## Round 534 research note: typed physical state to model coordinates

A portable provider cannot safely interpret sparse state by incidental array order.
We therefore define each dense feature by the tuple of entity kind, entity identity,
physical quantity, component, unit, interval statistic, tensor index, offset, and
scale. The transformation $x_i=a_i(s_i-b_i)$ is deterministic and content-bound.
Nominal, lower, upper, and width statistics allow uncertainty to be represented
explicitly, but selecting sufficient statistics remains a learning and evaluation
problem rather than a property of the mapper.

## Round 535 research note: novel inference versus transcript reproduction

Reproducing a sealed input-output transcript tests determinism but cannot define live
inference, because a novel observation has no preregistered correct output. We separate
those epistemic roles. The evaluation protocol retains expected results; the live
protocol authenticates the worker and input lineage, then checks only structural and
declared semantic invariants of the unknown result: coordinate identity, dimension,
unit schema, numerical finiteness, bounds, content digest, request sequence, and
lifecycle closure. This proves which provider produced a well-formed proposal, not
that the proposal is physically correct or safe.

## Round 536 research note: conformance-qualified embodiment morphism

Let the canonical proposal be $a\in\mathbb{R}^n$. A declared embodiment adapter defines
a permutation $\pi$, signs $s_i\in\{-1,+1\}$, and positive scales $\alpha_i>0$:

$$u_{\pi(i)}=s_i\alpha_i a_i.$$

ABI v199 materializes only this fixed coordinate morphism; it does not learn, infer,
saturate, or reinterpret the adapter at runtime. A bijection prevents two canonical
coordinates from silently driving the same target channel. Each resulting $u_j$ must
lie in its declared target interval or the complete action vector is withheld. The join
binds both a stable registered schema identifier and the content identity of the full
live schema because registration equivalence and byte-exact coordinate semantics are
different claims. Conformance of this map does not imply that the proposal is safe,
timely, dynamically feasible, or authorized to execute.

## Round 537 research note: interval-state applicability

A proposal computed at state interval $X^0$ need not remain applicable at a later
interval $X^1$. For each declared critical scalar channel, ABI v200 evaluates the
endpoint metric

$$d_i(X^0,X^1)=\max(|l_i^1-l_i^0|,|u_i^1-u_i^0|).$$

The proposal remains current only when $d_i\le\delta_i$ for every critical channel and
the elapsed tick count is within a declared horizon. This is a conservative rectangular
validity region in typed state coordinates. It retains interval-width changes that a
nominal-only distance would hide, but it does not model correlated state geometry or
prove that the selected tolerances preserve safety. Tolerances therefore remain an
empirical and physics-informed calibration responsibility.

The live action path additionally applies an identity-bound first-order temporal
envelope. For clock increment $\Delta k$, scale $\tau$, previous command reference
$p_i$, proposal $q_i$, and declared channel slew $r_i$, feasibility requires
$|q_i-p_i|\le r_i\Delta k\tau$ for every typed body channel. This is deliberately a
necessary local constraint rather than a sufficient dynamics or safety theorem: the
reference does not prove achieved actuator state, and acceleration, jerk, coupling,
contact, stability, and collision constraints remain separate model obligations.

A semantic join is required before applying those constraints after embodiment
mapping. For canonical state interval $X_i=[l_i,u_i]$ and adapter sign $s_i$ with
scale $a_i>0$, the corresponding body interval is
$X'_j=[\min(s_i a_i l_i,s_i a_i u_i),\max(s_i a_i l_i,s_i a_i u_i)]$.
This construction is used only for position and velocity commands with exact typed
state analogues. Effort, gripper, and virtual-control semantics require distinct
physical models and are not collapsed into this kinematic relation.

For a position target $q$, uncertain initial body state
$P=[p_l,p_u]$, $V=[v_l,v_u]$, and future horizon $T>0$, the exact interval hull of
$a=2(q-p-vT)/T^2$ is used. Terminal velocity has hull
$[2(q-p_u)/T-v_u,2(q-p_l)/T-v_l]$. Bounding the absolute endpoints yields a
pointwise-robust $\forall(p,v)\exists a(p,v)$ reachability certificate. This is not a
common open-loop input, an actuator proof, or a multibody dynamics certificate.

## Dimension-safe action semantics

An action kind and an integer unit identifier are insufficient to establish a
physical quantity. In particular, a linear effort must not be routed as torque or
confused with linear velocity merely because independently defined numeric codes
coincide. ABI v204 therefore binds each source coordinate $i$ and body channel $j$ to

$$D_{ij}=(k_i,d_i,u_i^{c},u_j^{t},\mathrm{id}_i,\mathrm{id}_j),$$

where $k_i$ is action kind, $d_i$ is physical dimension, and $u_i^{c},u_j^{t}$ are
canonical and target unit identifiers. Exact content lineage and the action-kind/
dimension table must agree before the binding is published. This proves semantic
compatibility, not a conversion factor, calibrated hardware correspondence, available
actuator wrench, or dynamically feasible motion.

## Same-joint effort-speed binding

An actuator effort-speed envelope is a function of two independently dimensioned
variables. For joint $b$, ABI v205 constructs

$$Z_b=(e_b,V_b),\qquad V_b=[v_b^-,v_b^+],$$

where $e_b$ is the exact canonical torque or linear-force proposal and $V_b$ is the
current same-joint velocity interval. Torque pairs only with angular velocity and
linear force only with linear velocity. The body effort mapping is not applied to
$V_b$; doing so would conflate unrelated dimensions. Retaining the full interval is
necessary for a later robust claim $\forall v\in V_b$, whereas evaluating only the
nominal speed could miss an effort-speed envelope violation at an endpoint.

## Exact robust actuator-envelope extrema

For fixed joint effort, signed transmission $r$, and efficiency $\eta$, motor speed is
$rv$ while motor effort is constant on each of the regions $ev\ge0$ and $ev<0$.
Because validated signed envelope limits are nonincreasing piecewise-linear functions
of $|rv|$, effort/envelope and speed ratios attain their maxima at velocity-interval
endpoints within each region. Included zero is added as a separate witness because the
quadrant map is discontinuous there. Consequently ABI v206 replaces nominal sampling
with a finite exact robust test. Dense numerical comparison across 200 generated
intervals supports the implementation, while the analytical monotonicity argument—not
the sampling density—is the basis of the claim.

## Dimensionally scaled polyhedral force closure

For contact point $p_i$, object center of mass $c$, inward unit normal $n_i$, oriented
tangent frame $(t_i,b_i)$, friction coefficient $\mu_i$, and characteristic length
$\ell>0$, Round 589 approximates the circular Coulomb cone by the inscribed rays

$$
f_{ik}=n_i+\mu_i\left(\cos\theta_k\,t_i+\sin\theta_k\,b_i\right),
\qquad \theta_k=\frac{2\pi k}{K}.
$$

Each ray induces the dimensionless spatial wrench

$$
g_{ik}=\begin{bmatrix}f_{ik}\\((p_i-c)\times f_{ik})/\ell\end{bmatrix}.
$$

Writing these columns as $G$, polyhedral force closure requires
$\operatorname{rank}(G)=6$ and a strictly positive solution of the max-min program

$$
\max_{\alpha,\epsilon}\ \epsilon
\quad\text{s.t.}\quad
G\alpha=0,\quad \mathbf{1}^{\mathsf T}\alpha=1,\quad
\alpha_j\ge\epsilon\ge0.
$$

Resistance to external wrench $w$ is evaluated separately by minimizing maximum
contact-cap utilization $u$ subject to $G\alpha=-[f_w;\tau_w/\ell]$, nonnegative ray
weights, and $\sum_{k\in i}\alpha_{ik}\le u\bar f_i$. Thus geometric closure does
not conceal insufficient actuator/contact force. The certificate is invariant under
common rigid transformations and uniform geometry/length scaling, but it applies to
the finite inscribed cone only; it is not an exact circular-Coulomb claim.

## Force-aware attachment as an observed causal transition

Force closure is evidence for an admissible close, not evidence that attachment has
already occurred. Let $o_t$ be an accepted observation, $a_t$ a close action, and
$e_t$ aligned contact evidence. Round 590 permits an attachment proposal only if

$$
d(o_t)\le d_{\mathrm{grasp}},\qquad
C(e_t)=1,\qquad R(e_t,W_{\mathrm{ext}})=1,\qquad
\bar f_i(e_t)\le \bar f(a_t)\ \forall i,
$$

where $C$ is the polyhedral force-closure predicate and $R$ certifies resistance to
every declared external wrench under the evidence caps. This implication remains a
proposal, not a state update. Attachment enters accepted state only through a newer
observation $o_{t+1}$ whose action, actor, object, and relation lineage matches the
proposal. If attachment is absent, source support persists and the controller may
retry; if attachment appears after an inadmissible proposal, it is quarantined.
This separates physical admissibility, causal prediction, and observed belief update.

## Atomic observed-relation belief update

Let memory revision $r$ contain relation $q_r$ at observed tick $t_r$. A reconciled
observation $z$ is admitted only under optimistic concurrency and exact lineage:

$$
r_{\mathrm{base}}=r,\qquad t(z)>t_r,\qquad
\mathcal{R}(p,z)=\hat r,\qquad H(\hat r)=H(r_{\mathrm{supplied}}),
$$

where $\mathcal{R}$ independently re-derives reconciliation from proposal $p$ and
observation $z$. An admissible observed relation produces the atomic transition
$(r,q_r)\mapsto(r+1,q_{r+1})$ and a hash-chained event. A quarantined observation
produces a receipt but applies the identity transition to memory: state, revision,
history, and chain head are unchanged. Thus a prediction cannot acquire factual
status merely by reaching the storage boundary, and a concurrent stale writer cannot
overwrite a newer observation.

## Portable stateless transaction realization

ABI v237 realizes the update as a pure caller-owned transformation

$$
(M_r,p,z,\hat r,r_{\mathrm{base}})\longmapsto(C,M'),
$$

where every structured input is bound by a content identity and the library
independently reconstructs $\hat r$. For an admitted observation, $M'=M_{r+1}$ and
the receipt links the prior chain head to the new event. For quarantine, $M'=M_r$
byte-for-byte. For malformed, stale, duplicate, inconsistent, or aliased calls, no
certificate or summary bytes are written. Statelessness makes the atomic boundary
portable across C callers, but deliberately leaves crash durability and distributed
consensus to an external storage system.

## Native bounded linear-program realization

ABI v238 implements both force-closure programs with a bounded two-phase simplex and
pivoted elimination over at most 128 primitive wrench variables. On the tetrahedral
reference, the native margin and cap utilizations agree with the Python/SciPy
reference to at most $1.67\times10^{-16}$ absolute error. This is an independent
numerical realization of the same finite polyhedral programs, not a new physical
model and not evidence for the exact circular Coulomb cone. The resulting certificate
materializes directly into the ABI v237 proposal schema, joining physical evidence to
portable observed-only memory semantics without granting attachment or execution.

## Composed observed grasp cycle

ABI v239 realizes the causal chain without collapsing its epistemic boundaries:

$$
(e_t,a_t,o_t)\overset{238}{\longrightarrow}p_t,
\qquad(p_t,o_{t+1})\longrightarrow r_{t+1},
\qquad(M_t,r_{t+1})\overset{237}{\longrightarrow}M_{t+1}.
$$

The full output retains the force certificate, proposal, derived reconciliation,
memory receipt, and resulting snapshot. An inadmissible proposal followed by an
attachment observation maps to quarantine with $M_{t+1}=M_t$ byte-for-byte; absence
after an admissible close maps to observed support plus retry. Composition therefore
reduces integration burden without treating physical admissibility as observation or
observation as execution authority.

## Acceleration-aware instantaneous grasp resistance

Static force closure does not establish that the same contacts can sustain a demanded
object motion. ABI v240 therefore expresses mass $m$, gravity $g$, demanded center-of-
mass acceleration $a$, world-frame inertia $I$, angular velocity $\omega$, and angular
acceleration $\alpha$ at the object center of mass. For each other applied wrench
$(f_e,\tau_e)$, the contact program must resist the d'Alembert effective wrench

$$
f_{\mathrm{eff}}=f_e+mg-ma,
\qquad
\tau_{\mathrm{eff}}=\tau_e-I\alpha-\omega\times(I\omega).
$$

The inertia must be symmetric positive definite and every nested frame and content
identity must agree before evaluation. Free fall cancels gravity, while high upward
or angular acceleration increases the required bounded contact wrench; non-spherical
inertia makes the gyroscopic term observable. A common rigid rotation preserves the
certificate. This is an instantaneous rigid-body balance test, not a trajectory-wide
stability, compliance, evolving-friction, controller, or execution theorem.

## Revisioned compliant stick–slip contact state

An instantaneous force-cone certificate does not determine whether a contact remains
stuck on the next step. ABI v241 introduces local state
$z=(\delta_n,v_n,\xi_t,m,r)$: normal compression and rate, a two-dimensional
tangential spring displacement, discrete mode, and revision. For supplied next-step
relative velocities and $h>0$, the unilateral Kelvin–Voigt update is

$$
\delta_n^+=\max(0,\delta_n+h v_n^+),\qquad
N=\max(0,k_n\delta_n^+ + c_n v_n^+).
$$

When contact remains active, $\xi^*=\xi_t+h v_t^+$ is the elastic predictor. If
$k_t\|\xi^*\|\le\mu N$, the step sticks with $\xi_t^+=\xi^*$. Otherwise the radial
return

$$
\xi_t^+=\frac{\mu N}{k_t}\frac{\xi^*}{\|\xi^*\|},\qquad
t^+=-k_t\xi_t^+
$$

places tangential force on the Coulomb boundary and records plastic slip
$\|\xi^*-\xi_t^+\|$. Normal damping loss $c_n(v_n^+)^2h$ and frictional loss
$\mu N\|\xi^*-\xi_t^+\|$ are nonnegative and exposed with stored elastic energy and
the discrete accounting residual. Prior states must be mode-, frame-, revision-,
energy-, and identity-consistent. This local prescribed-velocity approximation does
not solve coupled multi-contact dynamics or establish whole-trajectory passivity.

## Bounded multi-contact grasp trajectory analysis

ABI v242 composes local contact memory with instantaneous grasp resistance over a
finite supplied horizon. For contact $i$ and step $j$, it first computes

$$
z_{i,j+1}=\mathcal C_{241}(z_{i,j},v_{i,j+1},h_j),
$$

then uses the resulting normal force $N_{i,j+1}$ as that contact's force cap in

$$
D_j=\mathcal G_{240}
\left(a_j,\omega_j,\alpha_j,g_j,
\{N_{i,j+1},\mu_i,p_i,n_i,t_i\}_{i=1}^{C}\right).
$$

A trajectory is viable only if no required contact separates, every contact declared
stick-required remains sticking, and every evaluated dynamic grasp certificate is
stable. The output records the earliest failing step, contact, and reason; subsequent
recovery cannot rewrite that historical counterexample. Initial and emitted states,
geometry mappings, frames, revisions, and nested certificate identities are bound and
rechecked at the composition boundary.

This is a causal analysis of one supplied candidate, not candidate generation or
decision selection. Relative contact velocities are inputs rather than the result of
a coupled implicit multi-body solve. Consequently the certificate supports bounded
comparison in a later decision layer but does not itself establish closed-loop or
real-world trajectory stability.

## Physical alternative comparison and bounded recommendation

ABI v243 evaluates two to four supplied candidates through the complete ABI v242
analysis. A physically nonviable trajectory is excluded before utility comparison.
For each survivor $k$, the declared dimensionless decision functional is

$$
J_k=w_g g_k+w_u u_k+w_d\frac{D_k}{E_0},
\qquad w_g,w_u,w_d\ge0,\quad E_0>0,
$$

where $g_k$ is normalized task cost, $u_k$ is worst contact-demand utilization, and
$D_k$ is accumulated dissipative work. If no survivor exists, the accepted output is
an abstention rather than a fabricated choice.

To make tolerance semantics independent of candidate order, the implementation first
finds the global minimum finite cost. It then forms the set whose costs lie within the
declared tolerance of that minimum and resolves only that set by lower utilization,
lower dissipation, and finally explicit unique priority. A chained-near-tie
counterexample verifies that pairwise incremental comparison is not used.

The result is a physically grounded recommendation, not an execution authorization.
Candidates and costs are caller supplied; trajectory generation, utility learning,
current-state revalidation, collision checking, closed-loop control, and independent
safety supervision remain separate obligations.

## Goal-conditioned analytic trajectory synthesis

ABI v244 closes the narrow gap between a declared object-motion goal and the supplied
candidate interface. For normalized time $\tau=t/T$, it constructs

$$s(\tau)=10\tau^3-15\tau^4+6\tau^5,$$

whose first two time derivatives vanish at both endpoints. Translation follows
$\Delta x\,s$ and fixed-axis rotation follows $\theta\hat u\,s$. Candidate durations
are logarithmically spaced within caller-declared bounds; consequently matched-phase
angular velocity scales as $T^{-1}$ and acceleration as $T^{-2}$. Each analytic
candidate is discretized only for loading evaluation and passed without privileged
access through the v242/v243 physical-analysis and decision composition.

This produces counterfactual alternatives from a goal and can abstain when every
alternative violates the declared grasp model. It remains an object-reference
generator, not inverse kinematics, collision checking, coupled robot-object feedback,
perception, learned dynamics, or execution authority.

## Embodiment-conditioned sampled velocity feasibility

ABI v245 prevents an object-level reference from becoming a robot recommendation
without an embodiment gate. At each generated sample, rigid-grasp kinematics require

$$v_g=v_o+\omega_o\times r,\qquad J(q)\dot q=[v_g;\omega_o].$$

The implementation searches the declared joint-velocity box by deterministic active-
set enumeration and independently reconstructs the achieved twist. Only candidates
that are both contact/dynamics viable and velocity feasible at every sample enter the
same global-cost/tolerance decision semantics. In the registered counterexample, the
object model prefers the middle duration while the robot bounds admit only the slow
duration, demonstrating that physical object plausibility and embodiment feasibility
are distinct causal constraints.

Because Jacobians are supplied independently at discrete samples, this certificate
does not establish a position-consistent continuous inverse-kinematic path or any
acceleration, effort, collision, feedback, calibration, or execution property.

## Position-consistent embodiment path witness

ABI v246 adds joint configurations and a declared product-of-exponentials robot chain.
At every base or refined path node, the native forward-kinematics implementation
recomputes $T_g(q)$ and compares it with the quintic rigid-grasp target in $SE(3)$.
Joint limits are enforced by the same kinematics engine. For each base interval,

$$
\bar{\dot q}_j=\frac{q_{j+1}-q_j}{T/8}
$$

must agree with the independently certified ABI v245 midpoint velocity within a
declared tolerance. Seventeen-node refinement checks inserted poses while retaining
the same eight base-interval velocity comparisons. Disconnected $2\pi$ branches,
ambiguous wrap transitions, singular midpoint evidence, or pose/velocity mismatch
exclude the candidate before final order-independent ranking.

This establishes a sampled kinematic path witness, not collision-free continuous
interpolation, dynamic trackability, robustness, or execution authority.

## Conservative continuous swept collision reasoning

ABI v247 covers every piecewise-linear joint-path interval with motion-inflated
spheres derived from native link capsules. Only the terminal requested refinement
level is used for proof. For cover sphere $B(c,r)$ and obstacle set $O$ with clearance
$\gamma$, safety requires

$$d(c,O)-r-\gamma>0.$$

The same construction applies to non-exempt robot-link pairs. Exact capsule/sphere,
capsule/AABB, and capsule/capsule distances at cover-cell midpoints provide collision
witnesses. Consequently outcomes are explicitly trivalent: proven separation,
witnessed collision, or unresolved cover overlap. The third outcome abstains.

A registered counterexample is safe at both interval endpoints but intersects an
obstacle inside the interval. The continuous cover and exact midpoint witness detect
it, whereas node-only checking would not. The certificate remains conditional on the
declared static environment and geometry; it does not imply perception completeness,
moving-agent prediction, system safety certification, or execution authority.
# Collision-cleared dynamic trackability

The current grasp reference does not equate a geometrically valid path with an
executable one. After continuous declared-geometry collision filtering, ABI v248
derives joint acceleration from the minimum-jerk time law and evaluates declared
rigid-body inverse dynamics. For displacement $\Delta q$ and duration $T$, the exact
peak acceleration is

$$
\max_t |\ddot q(t)|=\frac{10}{\sqrt{3}}\frac{|\Delta q|}{T^2}.
$$

Effort samples become a continuous claim only when paired with a declared remainder
bound enclosing effort variation between witnesses. Signed positive and negative
limits are applied to the resulting interval. Missing bounds cause abstention. This
establishes model-relative dynamic feasibility, not real-robot identification,
closed-loop stability, thermal endurance, or execution authority.
# Time-indexed environment uncertainty

The physical decision chain now distinguishes static geometry from predicted moving
entities. For a robot link $L_i(t)$, nominal obstacle $O_m(t)$, and uncertainty radius
$\rho_m(t)$, ABI v249 requires positive separation from the entire uncertainty tube,

$$
\inf_t d(L_i(t),O_m(t))-\rho_m(t)-c_{im}>0.
$$

Robot and obstacle displacement are covered on synchronized temporal cells. Exact
nominal intersection is collision; tube overlap without an exact witness is
unresolved. The hypotheses remain declared model inputs, so this result does not
claim perception completeness, calibrated prediction, or human-intent understanding.
# Causal temporal action alternatives

Moving-world prediction becomes decision-relevant by evaluating the same physical
path at counterfactual start delays $\delta_k$. Each delay propagates both nominal
obstacle state and uncertainty under the same lineage before recomputing collision
admissibility. Safe schedules minimize

$$
J_k=J_{\mathrm{path}}+w_{\mathrm{wait}}\delta_k+
\frac{w_{\mathrm{risk}}}{d_k+d_0}.
$$

The bounded output distinguishes execute now, wait then execute, and replan. It is a
schedule proposal, not an execution command or replacement for observation feedback.
# Fresh-evidence proposal revision

A physical proposal must be reconsidered when the estimated world changes. ABI v251
retains the old evidence-bound proposal, recomputes the full decision under a strictly
newer environment epoch, and compares semantic candidate, delay, and decision. The
result is unchanged, revised, or cancel/replan. This is discrete receding-horizon
analysis; it does not subscribe to sensors, cancel commands, or form a continuous
controller.

# Structured tracked-state ingress

The non-visual reasoning core can consume object state estimated by cameras, LiDAR,
tactile systems, simulators, or another upstream provider without embedding those
modalities in the core. For observation time $t_o$ and reasoning time $t_r$,

$$
p(t_r)=p(t_o)+v(t_r-t_o).
$$

Uncertainty is bounded using the largest covariance eigenvalues,

$$
\rho_0=k\sqrt{\lambda_{\max}(P_p)}+r_p+
(t_r-t_o)\left(k\sqrt{\lambda_{\max}(P_v)}+r_v\right).
$$

This connects estimated state to causal motion and action analysis while preserving
an epistemic boundary: association, calibration, and covariance validity are upstream
claims, not properties manufactured by the reasoning model.

# Conservative multi-source state fusion

When observation errors may be correlated but cross-correlation is unknown, an
ordinary independence-based Kalman update can become overconfident. For source
covariances $P_i$ and means $x_i$, ABI v253 uses equal-weight covariance intersection,

$$
P_{CI}^{-1}=\sum_i w_iP_i^{-1},\qquad
x_{CI}=P_{CI}\sum_i w_iP_i^{-1}x_i,\qquad \sum_iw_i=1,
$$

then adds weighted disagreement scatter
$\sum_iw_i(x_i-x_{CI})(x_i-x_{CI})^T$. Identical reports do not manufacture extra
certainty, while contradictory reports explicitly widen the state estimate. The
estimate persists only through declared predicted and stale intervals before
retirement. This is not proof that upstream identity or calibration is correct.

# Ambiguity-aware physical identity association

For predicted track $i$ and structured detection $j$, ABI v254 forms a gated cost
from position and velocity innovations with combined covariance. It minimizes the
total cost over bounded one-to-one assignments rather than greedily accepting local
matches. If the gap between the best and runner-up global assignments is below the
declared margin, both mappings remain explicit and fusion is withheld. This prevents
symmetric crossings from silently swapping identity while allowing uniquely supported
associations to enter the existing fusion and physical-decision chain.
