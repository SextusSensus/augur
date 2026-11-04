# Post-Audit Implementation Roadmap

This roadmap begins where Round 06 found the project actually is: a validated
symbolic and mathematical scaffold that must now become a learned, deployable
world-action model.

## Target Model

The target remains one reasoning core operating on canonical belief state and
action representations:

\[
b_t = E(o_{\le t}), \qquad
p(b_{t+1:t+H}, r, c \mid b_t, a_{t:t+H-1}), \qquad
a_t = \Pi(b_t, g, c).
\]

Here, `E` constructs uncertain task state from observations, the learned
dynamics model predicts possible future belief states, rewards/costs and
constraint events, and `Pi` selects actions toward goal `g`. Perception and
embodiment-specific control remain adapters. Pixel or video generation is not
required.

## Build Sequence

### Round 07: Dataset, Benchmark, And Replay Substrate

Status: **accepted** on 2026-08-08 with 8/8 harness checks.

Build canonical trajectory schemas, validators, deterministic splits, replay,
normalization, dataset cards, and small synthetic physical/virtual benchmark
families. Include reach, push, and contact-aware variants with noise, missing
state, interventions, and negative cases.

Gate: the same frozen splits can train/evaluate two baselines without code
changes; leakage and unit/frame errors fail validation.

### Round 08: Learned One-Step Dynamics

Status: **accepted** on 2026-08-08 with 8/8 harness checks.

Train the first compact state-action model against persistence and analytical
baselines. Start small enough to iterate locally; parameter count is selected
by measured scaling, not prestige. Predict state deltas, constraint events,
task status, and uncertainty-relevant statistics.

Gate: held-out action-conditioned prediction beats persistence, generalizes to
unseen initial states, and fails honestly outside the supported domain.

### Round 09: Multi-Step Dynamics And Calibrated Belief

Status: **accepted** on 2026-08-08 with 7/7 harness checks.

Add history encoding, partial-observation state estimation, autoregressive or
latent multi-step rollouts, ensembles/distributions, calibration metrics, and
out-of-distribution tests.

Gate: useful multi-step horizon with reported error growth; uncertainty is
calibrated and changes behavior under missing/noisy/conflicting inputs.

### Round 10: Model-Based Planning And Action Proposal

Status: **accepted** on 2026-08-08 with 6/6 harness checks.

Connect learned dynamics to sampling/search or trajectory optimization. Add
goal conditioning, receding-horizon replanning, candidate generation, and a
policy/value component only where benchmarks justify it.

Gate: the learned-model planner beats reactive, random, and heuristic baselines
on held-out tasks while rejecting unsafe trajectories.

### Round 11: Cross-Task, Cross-Embodiment, And Sim-To-Real

Status: **accepted narrowly** on 2026-08-08 with 8/8 harness checks.

Train with embodiment metadata and explicit action semantics. Test transfer
across kinematics, payloads, dynamics parameters, simulators, and at least one
real or hardware-in-the-loop path.

Gate result: synthetic descriptor-conditioned transfer is measured, degradation
and a non-monotonic adaptation curve are reported, and the reasoning-core
contract is unchanged. Real or hardware-in-the-loop transfer remains deferred
to Round 13; the external boundary here is a process-isolated reference
simulator, not a third-party simulator.

### Round 12: Self-Service Training Platform

Status: **accepted narrowly** on 2026-08-08 with 7/7 Stage-A harness checks.

Implement configuration schemas, dataset converters, validated recipes,
checkpoint/version management, evaluation gates, export bundles, model cards,
and a guided interface. Users may supply data and configuration without editing
the internal mathematics or trainer.

Gate result: a clean local invocation completes canonical data loading and
validation, training, evaluation, and export from configuration alone.
“Training completed,” “accepted,” “simulation eligible,” and “hardware
eligible” are distinct. External dataset conversion and a guided UI remain
future platform stages.

### Round 13: Live Robot And Virtual Deployment

Status: **in progress**. Round 13A virtual deployment passed 9/9 on 2026-08-09;
hardware/HIL remains untested.

Add real simulator and robot middleware adapters, latency budgets, safe-stop
ownership, shadow mode, observability, rollback, and hardware safety review.

Gate: identical core interfaces operate in virtual and physical paths, with
independent safety controls and recorded closed-loop trials.

Current gate result: the exported core operates through the same isolated
runtime in both the designed reference process and third-party PyBullet, with
shadow mode, hash-chained telemetry, latency/resource budgets, safe stops, and
rollback. No physical or hardware-in-the-loop path exists, so the gate is not
fully satisfied.

### Round 14: Broad Evaluation And Paper Results

Status: **accepted as an evaluation round** on 2026-08-09 with 5/5 checks;
its completion gate correctly remains false.

Freeze models and protocols, run broad seeds/tasks/embodiments, ablations,
failure analysis, calibration and safety suites, external integration tests,
and refreshed frontier comparison. Populate the research paper with results
that can be independently reproduced.

Gate: every requirement and evaluation row has direct evidence, critical risks
are closed, and claims do not exceed the supported comparison tier.

Gate result: claims remain within the measured structured-prototype tier, but
seven critical requirements are incomplete. Continue with Round 15 learned
observation-to-belief inference, Round 16 external integration/collaboration,
and Round 13B physical deployment when hardware is available.

### Round 15: Learned Observation-To-Belief Inference

Status: **accepted narrowly** on 2026-08-09 with 9/9 harness checks.

Train state estimation from noisy, missing, delayed, and conflicting structured
observations instead of relying on engineered fusion. Compare filtering and
learned temporal baselines, calibrate state uncertainty, and make belief quality
affect closed-loop decisions.

Gate: learned belief inference beats declared filters across unseen corruption
patterns without accessing privileged state.

Gate result: the 476-parameter calibrated ensemble uses no privileged test
state and reduces aggregate RMSE to 57.15% of last-observation and 64.37% of
analytical-filter RMSE over five unseen schedules. It improves action-direction
error, and uncertainty changes estimator and speed decisions. It matches 4/4
closed-loop success but takes 10.25 more steps; raw perception, real sensors,
and better control efficiency are not claimed.

### Round 16: External AI And Multi-Actor Integration

Status: **accepted narrowly** on 2026-08-09 with 6/6 harness checks.

Expose consequence queries and plan evaluation through a stable service
contract. Test an external AI client and multiple actor/robot roles against the
same shared belief, dependency, safety, and handoff state.

Gate: external clients improve measurable execution or coordination over
isolated/private-state baselines, with complete audit traces.

Gate result: a process-external advisory client reduces actual one-step goal
distance to 37.69% of an analytical heuristic across 24 tasks with zero unsafe
selections. Revisioned shared state completes 24/24 episodes with zero
conflicts or rework versus 36 conflicts and 4.6 rework for stale private views;
all 12 failure handoffs and audit replays pass. The graph family and
coordinator remain narrow and engineered, so learned broad collaboration is
still open.

### Round 17: Learned Collaboration Ranking

Status: **accepted narrowly** on 2026-08-09 with 7/7 harness checks; the broad
learned-collaboration gap remains open.

Train compact actor-work ranking over chain, fork-join, exclusive-resource, and
capability-substitution graphs, then hold out safety interruption. Preserve
independent feasibility and safety masks.

Gate result: the selected 20-parameter ranker attains 99.94% source-test
assignment accuracy and near-oracle held-out performance across three seeds,
with zero unsafe assignments. Context ablation adds 150.55 regret units and
drops assignment accuracy to 78.83%. The synthetic oracle is feature-aligned
and the learning curve saturates at the smallest measured data size, so this is
rule-recovery evidence rather than broad emergent collaboration.

### Round 18: Declarative External-Style Dataset Onboarding

Status: **accepted narrowly** on 2026-08-09 with 4/4 harness checks; independent
data and independent-user evidence remain open.

Add a strict versioned CSV mapping, provenance and checksum validation, exact
unit conversion, canonical contract construction, conversion reporting, CLI,
and integration with the Stage-A trainer.

Gate result: all 108 episodes and 1,289 transitions convert with zero semantic
or training-metric difference, deterministic relocated output, accepted package
training, and ten pre-training refusals. The fixture is mechanically derived
from Round 11, so the mechanism—not external scientific validity—is accepted.

### Round 19: Independent Structured Robotics Data

Status: **accepted narrowly** on 2026-08-09 with 8/8 gates; independent-user,
physical-unit, real-robot, and closed-loop evidence remain open.

Pin and verify one public LeRobot Push-T keypoint dataset, validate its vector
schema and 10 Hz episode continuity, form episode-isolated splits, and train
matched action-conditioned and action-ablated one-step dynamics models without
reading images or video.

Gate result: all 206 episodes and 25,650 frames validate; the selected model
beats persistence and action ablation on 4,077 held-out transitions and 1,819
dynamic transitions, repeats byte-identically, and refuses all seven malformed
provenance/schema/continuity/split cases. The data are simulated and in native
coordinates, so the result is not real-world or hardware evidence.

### Round 23: External Long-Horizon Structured Reasoning

Status: **accepted narrowly** on 2026-08-09 with 10/10 gates.

Autoregressive structured rollouts consume only initial agent/environment state
and recorded future actions. Conditioned models beat matched ablation and
persistence through eight steps, but dynamic error grows 6.17x and teacher
forcing exposes severe rollout drift.

### Round 24: Direct Multi-Horizon Prediction and Uncertainty

Status: **accepted narrowly** on 2026-08-09 with 10/10 gates; discriminative
uncertainty remains open.

Horizon-specific direct endpoint training improves horizon-8 all-window RMSE
from 15.083 to 14.589 and dynamic RMSE from 17.826 to 16.654. Split-conformal
test marginal coverage is 89.70%-89.71% at nominal 90%, but complete endpoint
coverage is 66%-69%, width/error association is weakly negative, and action
stress barely changes leverage. The next learning slice must use target-valid
shifts and demonstrate sample-wise risk ranking rather than only global
coverage.

### Round 25: Discriminative Uncertainty and Generic Input Tails

Status: **failed** on 2026-08-09 with 9/10 gates; no new capability claim.

The selected local-16 residual scale reaches 0.658 test Spearman association,
0.890 worst-error-quintile AUROC, and reduces retained-lowest-50% RMSE to 60.9%
of overall while preserving 91.27% marginal coverage. The preregistered shift
gate fails because high action path length and roughness are easier rather than
riskier subsets. This falsifies the assumption that generic covariate tails are
physical difficulty shifts. Preserve the local method as a comparator and move
to controlled mechanism changes with genuine targets.

### Round 26: Latent Mechanism Reasoning

Status: **failed** on 2026-08-09 with 4/10 gates; no new capability claim.

The PyBullet bridge now validates mass, friction, damping, geometry, latency,
and gain while retaining previous defaults. Paired targets reveal that zero
gravity and per-substep velocity clearing erase mass and friction effects.
Four-step context has 0.04656 m combined shifted RMSE versus 0.04612 m ablated,
and local uncertainty transfers worse than leverage. Stop model iteration on
this substrate. Redesign and independently audit the physical mechanism
contract before preregistering another system-identification round.

### Round 27: Mechanism-Valid Physics Substrate Audit

Status: **failed partially** on 2026-08-09 with 8/10 gates; no learned-model
claim. Five mechanisms are admitted to a future preregistered experiment.

A separate gravity/support/contact bridge produces 450 deterministic matched
trials with structured velocity, force, impulse, penetration, and energy.
Friction, compliance, geometry, latency, and gain pass effect and direction
checks. Mass changes force/energy but not kinematically imposed pulse speed;
damping changes coast displacement but not the friction-dominated terminal-speed
direction. Exclude those two until new substrate protocols pass.

### Round 28: Context-Conditioned Mechanism Identification

Status: **failed** on 2026-08-09 with 5/10 gates; no new capability claim.

The 630-episode external dataset preserves strict diagnostic/future boundaries,
but the selected linear context model catastrophically extrapolates under low
friction and high gain. Persistence is orders of magnitude safer. Leverage
detects source-support departure; local-16 does not transfer. The next model
must impose reachable/velocity envelopes and abstain to a verified fallback
before dispatch. Plausibility is a gate before average prediction accuracy.

### Round 29: Bounded Prediction and Abstention

Status: **failed partially** on 2026-08-09 with 8/10 gates; no complete runtime
claim.

Physical envelopes abstain all 60 catastrophic forecasts and reduce position
RMSE to 0.0439 m versus 0.0810 m persistence. Velocity remains 0.037% worse
overall and 2.55% worse on retained episodes. Raw leverage is ill-conditioned
and misses half the catastrophes. Split authority by quantity and preserve the
zero-implausible-dispatch invariant.

## First Immediate Slice

Round 07 starts with three artifacts:

- a versioned canonical trajectory record built on the existing contracts;
- a deterministic generator/loader for small reach and push datasets;
- baseline evaluation for persistence and analytical kinematics.

No neural architecture should be selected before the dataset fields, splits,
metrics, and leakage tests are executable. This keeps learning tied to the
physical claim we intend to prove.

## Collaboration Rule

Each round is a learning session, not a hidden implementation dump. Before a
major choice, we will state the concept, derive the relevant mathematics,
compare options, implement the smallest falsifiable experiment together, and
inspect both successes and failures before accepting it.
# Next step after Round 30

## Next step after Round 42

Promote the frozen occurrence model alone into an identity-bound probabilistic
contact contract. Keep impulse invalid. Then develop a physics-grounded impulse
model with mechanism-shift validation before attempting contact integration into
the unified state contract.

## Next step after Round 43

Construct a joint forecast envelope containing the accepted Round 39 learned
position, analytic velocity, and Round 43 occurrence probability. Bind each
quantity to its own authority identity and require consumers to name the
quantities they need. Keep impulse absent and test exact fallback/refusal before
any planner consumes the joint forecast.

## Next step after Round 44

Train an action-conditioned velocity transition using source-fit Round 40
episodes. Include future command explicitly, retain the passive analytic formula
as a candidate fallback, select without interpolation access, and require
unseen-friction improvement over both persistence and the passive formula. Only
then retry the joint position-velocity-contact envelope.

## Next step after Round 45

Replay the Round 44 same-episode audit with the frozen Round 45 checkpoint in
place of passive velocity. Require simultaneous position, velocity, and contact
authority on source calibration and unseen friction. If it passes, implement a
consumer-enforced joint forecast whose three quantity identities remain
independent and whose schema excludes impulse.

## Next step after Round 46

Build a preregistered short closed-loop rollout protocol around the joint
forecast. At each step, observe structured state, evaluate a declared action,
predict the next joint state, execute that action in simulation, and re-observe.
Measure horizon-wise position/velocity error, contact calibration drift, validity
coverage, and identity continuity before introducing policy optimization.

## Next step after Round 47

First implement fail-closed rollout support using source-only one-step feature
ranges and show that unsupported later transitions are invalidated before their
outputs reach consumers. In parallel, define a time-consistent transition state:
current robot-object relative pose/velocity, previous action, actual elapsed
duration, and recent-window contact history. Collect multi-transition source,
selection, calibration, and unseen-friction roles before training a rollout
model. Do not optimize actions while temporal validity is unresolved.

## Next step after Round 48

Replace the shared box with quantity-specific support artifacts. Select
observable features on source fit without targets; calibrate coverage thresholds
on source calibration; then audit per-quantity catastrophic containment on the
new rollout sequences. Compose validity only after position, velocity, and
contact each meet coverage and containment independently. Retain the exact
reference-duration invariant as an unconditional temporal rejection.

## Next step after Round 49

Collect a balanced multi-transition dataset before attempting temporal model
training. Represent current robot-object relative pose and velocity, previous and
future actions, actual elapsed duration, and recent-window contact history.
Create disjoint fit, selection, calibration, and unseen-friction sequence roles;
verify causal feature timing and target diversity; then compare a time-consistent
hybrid transition against the accepted one-step dispatcher and persistence.

## Next step after Round 50

Train separate temporal heads for next position/velocity and force-contact
occurrence using fit only. Select hyperparameters on selection, grant each
quantity authority independently on calibration, and audit unseen friction.
Compare state against persistence and analytic physics and contact against a
prevalence baseline. Keep impulse magnitude excluded. If one-step temporal
authority passes, test teacher-forced sequence consistency before any open-loop
rollout.

## Next step after Round 51

Run a frozen teacher-forced sequence audit on complete calibration and unseen
sequences. Report every transition index and action-history stratum; require
stable state advantage, contact calibration, joint physical envelopes, and
identity continuity. Only after that passes should a separate experiment replace
observed object state with predictions and measure open-loop compounding error.

## Next step after Round 52

Preregister a predicted-state rollout experiment that replaces only endogenous
object position and velocity with the prior model prediction while retaining
observed exogenous robot, action, and context inputs. Measure per-horizon error,
support departure, contact calibration, and catastrophe rates against persistence
and analytic baselines before granting any recursive or planning authority.

## Next step after Round 53

Train a source-only conditional impulse-magnitude distribution tied to accepted
contact occurrence. Require proper conditional scoring, calibrated intervals,
unseen-friction transfer, dimensional and sign constraints, and checkpoint-
bound integration. Then regenerate force and impulse history recursively and
repeat the horizon/contact/support audit without oracle endogenous inputs.

## Next step after Round 54

Freeze an identity-bound joint contact-impulse history adapter. Select no new
model weights: preregister probability-to-event semantics, conditional impulse
materialization, and exact two-step history recurrence. Then rerun the five-step
rollout with predicted object state, force history, and impulse history, refusing
all recorded endogenous substitutions.

## Next step after Round 55

Audit counterfactual action ranking on paired Round 50 preambles. From each
identical initial state, intervene only on the future-action coordinates,
predict every action candidate, and compare model rankings and pairwise effects
with matched simulator outcomes. Require causal consistency before connecting
the rollout to an objective or planner.

## Next step after Round 56

Build a source-only, paired-intervention effect factorization. First predict
whether an action changes each physical quantity relative to a declared
reference/no-effect class; predict effect magnitude only when supported. Grant
authority only if untouched paired calibration and unseen groups preserve both
ordered effects and equivalence among true ties.

## Next step after Round 57

Implement quantity-specific effect gates and reference projections for position,
velocity, contact, and impulse. Select each gate independently on source paired
groups, retain independent refusal/identity semantics, and require every
quantity to pass both ordered-effect and tie-equivalence transfer before exposing
any counterfactual score to a planner.

## Next step after Round 58

Construct quantity-specific paired-effect datasets from source fit groups. Fit
causal classifiers using only pre-intervention state and action differences,
select and calibrate on source selection groups, and audit untouched paired
calibration/unseen groups. Do not use magnitude-head deviation as the effect
label or inference score.

## Next step after Round 59

Bind the frozen paired-effect heads to a reference-identity contract:
`effect(reference,reference)=false` with probability and event exactly zero.
Apply learned classification only to non-reference actions, add no other action-
specific overrides, and repeat the untouched paired calibration/unseen ranking
and equivalence audit.

## Next step after Round 60

Preregister a dimensioned one-step task-objective contract. Define object-
progress benefit and contact/impulse/action costs with explicit units and frozen
weights, then compare model-selected actions against matched simulator-optimal
actions. Keep causal prediction authority separate from preference semantics and
refuse planning when required outcome authority is absent.

## Next step after Round 61

Create a matched decision-diversity substrate with multiple declared goals and
cost regimes where at least three actions are simulator-optimal. Keep objectives
explicit and dimensioned, preserve causal outcome authority, and require
goal-conditioned top-action/regret transfer before implementing multi-step
search.

## Next step after Round 68

Before recursive search, bind the accepted Round 66 checkpoint to a source-only
support contract over its nine deployable inputs. Measure accepted-node coverage
at depths 0, 1, and 2 on calibration and untouched friction, require explicit
abstention outside support, and only score learned plans whose complete required
branches possess outcome authority.

## Next step after Round 69

Train a complete action-conditioned transition model on calibration tree
branches across depths 0, 1, and 2. Include contact-overlap states as valid
physics, predict object position x/y and velocity x/y plus contact and impulse,
select configuration by held-source-context performance, and reserve all unseen
friction for final depth-wise authority and support evaluation.

## Next step after Round 70

Keep the nine deployable inference features and full recursive output contract.
Train position, velocity, impulse, and contact heads independently with equal
total source weight per context and depth. Select each head by worst depth and
held-context performance, then rerun the unchanged support, depth-wise physical
accuracy, untouched-friction, refusal, and reproducibility gates.

## Next step after Round 71

Define a dimensioned interaction-regime router using signed x/y surface
separation, object velocity, action direction, and commanded closing distance.
Require source population and held-context evidence for every specialized head,
retain an explicit fallback/abstention path, expose no depth or context label,
and rerun the unchanged recursive support and quantity authority gates.

## Next step after Round 62

Do not train the goal-conditioned selector on the rejected binary substrate.
Preregister and build richer physical mechanisms and action choices that make
at least three strategies genuinely oracle-optimal in calibration and unseen
groups. Rerun the unchanged Round 62 diversity gates before exposing the world
model to objective-conditioned selection.

## Next step after Round 63

Keep all Round 63 simulator outcomes frozen. Preregister a dimensioned
target-state objective with terminal displacement error, overshoot, contact,
impulse, and effort semantics. First prove that independently declared targets
produce at least three non-dominated oracle strategies in both roles; only then
train or audit a goal-conditioned world-model selector.

## Next step after Round 64

Freeze the target-objective suite and oracle decisions. Audit action selection
using only authorized world-model predictions for displacement, contact, and
impulse plus the declared action vector. Select any model or adapter using
calibration only, then require top-action accuracy, utility-order agreement,
low normalized regret, refusal outside authority, and untouched unseen-friction
transfer before multi-step planning.

## Next step after Round 65

Freeze the model and all objective parameters. Add a geometry-bound adapter
that projects object displacement, contact, and impulse to exact no effect for
stationary or retreating commands from positive separation. Require all
approaching-action outputs to remain byte-identical, then rerun the unchanged
Round 65 selection, regret, physical, refusal, and external-transfer gates.

## Next step after Round 66

Build a target-conditioned receding-horizon audit using the accepted outcome
model and invariant contract. Recompute actions after each realized transition,
propagate only authorized state, accumulate terminal error/contact/impulse/
effort costs, compare learned search with greedy and simulator-oracle baselines,
and abstain whenever a required forecast lacks authority.

## Next step after Round 67

Reuse the immutable three-transition tree; do not regenerate its 3,192 branches
for downstream audits. Preregister horizon-scale goals with terminal
displacement and velocity, progress/deadline timing, cumulative physical costs,
and path constraints. Require oracle first-action diversity and unique plan
margins before evaluating recursive learned prediction or receding-horizon
search.

## Next step after Round 41

Train a source-only probabilistic force-bearing contact model and a conditional
impulse model. Require calibration, proper scoring improvement, friction-
interpolation transfer, uncertainty coverage, support gating, and identity-
bound integration before extending the unified state contract.

## Next step after Round 40

Preregister force-bearing contact using a fixed positive impulse threshold,
retain geometric contact as a separate diagnostic, and re-audit balance and
matched intervention effects. Only then train occurrence and impulse-uncertainty
models.

## Next step after Round 39

Add contact-state prediction and uncertainty to the unified state contract,
then test multi-step rollout consistency. Do not introduce action authority
until position, velocity, contact, and uncertainty remain valid under recursive
rollout and explicit intervention tests.

## Next step after Round 38

Construct one unified moving-object task where learned position and analytic
velocity are predicted from the same episode, horizon, support artifact, and
state contract. Require simultaneous validity, joint accuracy, identity-bound
composition, and refusal when either required quantity is unavailable.

## Next step after Round 37

Promote the validated Round 34 context-only physics predictor into the explicit
validity contract as an `authoritative_physics` velocity source. Verify identity,
coverage, accuracy, containment, consumer semantics, and composition with
learned position without claiming that every world-model component is learned.

## Next step after Round 36

Preregister observable, source-only deceleration regions and grant residual
velocity authority only where calibration demonstrates at least 10% improvement
over physics. Use no friction labels at inference; retain physics explicitly in
regions without learned authority and keep external interpolation untouched.

## Next step after Round 35

Use leave-one-source-friction-out validation to select a robust residual model
by worst-mechanism performance. Keep the external interpolation test untouched,
retain physics noninferiority as a hard gate, and do not weaken source or
consumer authority requirements.

## Next step after Round 34

Train a source-only learned residual correction on top of the accepted physics
velocity baseline. Require improvement over physics—not just persistence—on
calibration and unseen-friction interpolation, plus independent validity,
physical containment, and Round 32 consumer enforcement.

## Next step after Round 33

Create a velocity-identifying substrate with nonzero velocity at forecast
boundaries, mechanism-stratified fit/selection/calibration splits, an explicit
support-overlap audit, and persistence plus physics-decay baselines. Preserve
the 10% authority margin and the Round 32 validity contract.

## Next step after Round 32

Build valid velocity estimation rather than weakening its authority threshold.
The next learned model should target velocity dynamics with dimensionally
grounded features, source-only validation, uncertainty/validity output, and the
same consumer-enforced contract. Action prediction remains out of scope until
both required state quantities earn authority.

## Next step after Round 31

Preregister fallback-specific authority. Using source data only, determine
whether persistence is demonstrably preferable for rejected learned forecasts;
otherwise retain the raw estimate or return an explicit no-estimate status.
Keep physical containment, independent position/velocity authority, and the
Round 31 invariant-aware artifact frozen.

Preregister an invariant-aware support estimator. It must use source data only,
separate constant/categorical coordinates from continuous distances, pass a
source-calibration coverage gate, and retain independent position/velocity
authority. Do not retune Round 30 after inspecting held-out outcomes.

## Next step after Round 72

Preregister a temporal contact-state representation computed only from
observable state-action history. Freeze the Round 72 memoryless regime model as
the comparison, preserve the same source/unseen splits and depth-wise gates,
and require repair of unseen depth-2 position and velocity without degrading
root or depth-1 authority. Sequence depth, simulator context, friction labels,
goals, and oracle outcomes remain prohibited inference inputs.

## Next step after Round 73

Freeze the accepted position, impulse, and contact behavior and preregister a
velocity-only residual around persistence. Select residual scale and regularity
from source contexts, impose physical finite bounds, and rerun every unchanged
depth-wise gate plus explicit non-degradation checks. Do not use depth, context,
friction, future outcomes, or interpolation-test targets.

## Next step after Round 74

Enumerate the finite joint regime-scale vectors using source data only. Reject
any vector that degrades aggregate velocity RMSE by more than 5% at any source
depth; rank the feasible remainder by worst context-depth velocity ratio with
deterministic tie-breaking. Preserve the Round 73 checkpoint, all non-velocity
outputs, the external split, and every authority threshold unchanged.

## Next step after Round 75

Audit a fully closed three-transition rollout from root states. At every step,
derive the next robot/object state and temporal memory only from the selected
action and Round 75 predictions. Require support or explicit abstention at each
node, depth-wise state/quantity accuracy, bounded error growth, and agreement
with the frozen Round 68 oracle plan ranking before enabling learned planning.

## Next step after Round 76

Train only on source contexts with a scheduled mixture of recorded and model-
generated parent states. Evaluate frozen root and teacher-forced contracts for
non-degradation, then repeat the exact Round 76 closed rollout and planning
gates on untouched unseen contexts. Keep simulator identity, friction, depth,
context, goals, utilities, and unseen outcomes out of model inference.

## Next step after Round 77

Run bounded iterative source-only aggregation. Regenerate closed source states
from the current candidate at every iteration, use a small fixed mixture/update,
and roll back any checkpoint that violates teacher preservation or fails to
improve the frozen closed-source score. Select the iteration using source
evidence alone, then perform one untouched unseen audit with the Round 76 gates.

## Next step after Round 78

Run leave-one-source-context-out on-policy validation for update and stopping
selection. In each fold, fit only on four source contexts and score teacher plus
closed rollout on the held fifth context. Choose the robust iteration protocol
by worst-fold preservation and recursive error, freeze it, refit on all source
contexts, and read the external roles only once for the final audit.

## Next step after Round 79

Preregister an episode-level physical-latent estimator from observable prior
actions, state changes, contact, and impulse. Train and evaluate it with the
same leave-one-source-context-out folds, prohibit friction/context labels at
inference, and require both latent identifiability and transition improvement.
Audit whether the five contexts provide enough variation; if not, expand the
source mechanism set under a frozen data-generation protocol.

## Next step after Round 80

Generate a preregistered factorial source dataset that independently crosses
multiple friction values, both surface gaps, and all lateral offsets. Reserve
distinct interpolation friction values and complete geometry combinations as
untouched evaluation roles. Re-run the frozen observable-latent equations and
identifiability gates before modifying any transition-model architecture.

## Next step after Round 81

Select a bounded active system-identification prefix from the existing
factorial tree. Candidate probes must be executable action sequences, use only
their own causal observations, remain within energy/contact limits, and be
ranked by whole-friction held identifiability plus probe cost. Freeze one probe,
evaluate untouched friction values, then expose its online latent to a later
transition-model experiment.

## Next step after Round 82

Integrate the frozen causal-probe fingerprint as an episode-level conditioning
input to a transition model. Use whole-friction source holdouts for architecture
and regularization selection, preserve Round 75 teacher-forced authority, and
open the untouched friction roles only after selection freezes. Do not restore
closed recursive or planning authority unless a later dedicated audit passes.

## Next step after Round 83

Factor the candidate into continuous displacement/velocity/impulse regression
and a class-balanced contact classifier. Permit only bounded, preregistered
latent interactions and choose them by worst whole-friction fold with an
explicit no-latent fallback. Freeze selection before untouched evaluation and
retain Round 75 as the accepted fallback unless every new gate passes.

## Next step after Round 84

Run a closed post-probe recursive audit. Seed only from the observed calibration
transition, then construct each later child state from Round 84 predictions and
reuse the frozen episode latent. Compare depth-wise state, impulse, and contact
against persistence and the observable-only factorized baseline. Freeze all
recursion and clipping rules on source folds before opening external mechanisms.

## Next step after Round 85

Generate a separate sequential benchmark with at least ten post-probe actions
per episode and source-held mechanism splits. Add an uncertainty envelope from
source rollout residuals and require explicit abstention outside calibrated
support. Freeze horizon, sequence families, uncertainty calibration, and stop
rules before opening untouched mechanisms; planning remains out of scope.

## Next step after Round 86

Use only source long-sequence evidence to select a horizon-aware conservative
state update that blends predicted displacement with persistence or a bounded
anchor. Require preservation of the latent model's advantage over the
observable fallback, calibrated uncertainty coverage, and the unchanged 10%
untouched horizon-10 persistence margin. Freeze the rule before external audit.

## Next step after Round 87

Construct an offline action-program ranking audit using the 12 fixed Round 86
programs and a dimensioned terminal physical objective. Rank only from accepted
closed predictions, abstain when support or uncertainty gates fail, and compare
first-choice agreement plus normalized oracle regret against persistence and
the observable fallback. Freeze objective and abstention rules on source
mechanisms before reading untouched outcomes.

## Next step after Round 88

Fit a source-only program-outcome correction or pairwise cost-difference head
using the frozen closed-rollout summaries, causal episode latent, action-program
descriptor, and terminal goal. Validate by holding out complete friction values
and explicitly classify near ties where oracle cost differences fall below a
source-calibrated margin. Freeze architecture, margin, and abstention before one
untouched ranking audit.

## Next step after Round 89

Replace the aggregate descriptor with the exact ordered 10x7 action encoding
plus per-step closed-rollout contact probability and impulse summaries. Factor
terminal state and cumulative interaction heads. Calibrate normalized cost
differences with a source-derived denominator floor so static/near-tie goals do
not create singular confidence scales. Retain complete-friction validation and
one sealed untouched audit.

## Next step after Round 90

Construct ordered program-pair features from the frozen physical summaries and
terminal goal. Fit an antisymmetric source-only cost-difference model, remove or
separately label source-calibrated near ties, and select regularization by worst
complete-friction ranking regret. Aggregate pairwise predictions into program
scores, freeze confidence/abstention, then open untouched outcomes once.

## Next step after Round 91

Construct matched program-ranking contexts across independently varied physical
mechanisms so that the same observable action program has different outcomes
and optimality under different causal latents. Balance program and goal
descriptors across mechanisms, select only on whole-mechanism source folds, and
require latent ablation to degrade both pairwise prediction and retained-choice
regret. Keep the experiment offline; receding-horizon execution starts only
after this causal-decision dependency passes.

## Next step after Round 92

Use source data to select a low-dimensional, physically interpretable projection
of the frozen causal-probe fingerprint, then interact that coordinate with the
same ordered action descriptor. Preserve the matched mechanism population,
observable-invariance audit, whole-friction folds, near-tie treatment, and
sealed interpolation role. Require both pair-error and retained-regret ablations
to pass before introducing receding-horizon replanning.

## Next step after Round 93

Keep the six-coordinate representation and preregister constrained source
selection. For each ridge, calculate whole-friction ranking feasibility,
pair-error improvement over the observable ablation, and goal-interaction
dependence. Exclude candidates failing any source gate; only then minimize
worst-fold and mean regret. Freeze the winner and confidence threshold before
opening untouched outcomes. Do not change the 10% causal threshold.

## Next step after Round 94

Preregister a simulated receding-horizon audit that regenerates an exact bounded
candidate set from the current observed state, scores it with the accepted
ranker, dispatches only through an independent safety supervisor, executes one
short prefix, observes the resulting state, and replans. Compare realized
dimensioned task cost against persistence, observable-only ranking, and the
best fixed open-loop program on source-selected episodes before one untouched
mechanism audit. No hardware action is authorized.

## Next step after Round 95

Generate source-only closed-loop trajectories from the supervised simulator and
construct training rows at every replan state. Each row must contain observed
robot-object relative geometry, object velocity, remaining goal, six physical
mechanism coordinates, candidate prefix encoding, and realized dimensioned
cost-to-go. Train a state-conditioned action-value or advantage model with
whole-friction validation, aggregate states induced by the learned controller,
and freeze support/dispatch rules before one untouched closed-loop audit.

## Next step after Round 96

Retain the identical multi-depth and source on-policy rows, but replace scalar
cost regression with factorized prediction of terminal object displacement
relative to the current state, terminal velocity, and future cumulative impulse.
Keep goal out of the physical heads. Reconstruct each frozen goal cost through
the exact dimensioned objective, select on whole-friction source folds using
both physical error and ranking feasibility, then run one untouched audit.

## Next step after Round 97

Select source history states across depths, replay each history to reproduce the
same robot-object geometry and velocity, then branch the bounded candidate
program library from that state. Record factorized terminal outcomes and keep
all branches from one state in the same validation fold. Require sibling pre-
state identity, state/action interaction dependence, mechanism dependence, and
analytic ranking authority before returning to closed-loop execution.

## Next step after Round 98

Replace the `0,2,4,6` anchor depths with at least four different action histories
of one identical length. Verify that their replayed states differ within each
context while progress is exactly constant, then branch all twelve programs from
each anchor with the unchanged four-step horizon. Retain exact sibling hashes,
whole-friction folds, physical/mechanism gates, and analytic ranking audit.

## Next step after Round 99

Freeze the same-depth matched dataset and factor the ridge penalty into a
base/state penalty and a separate mechanism-interaction penalty. Select their
Cartesian product by worst whole-friction physical error subject to source state
and mechanism ablation feasibility. Preserve all physical and ranking thresholds
and the sealed interpolation audit. Do not add capacity until this simpler
statistical mismatch is resolved.

## Next step after Round 100

Keep the same-depth matched branches and split terminal prediction into a
kinematics head for displacement/velocity and an interaction head for cumulative
impulse. Preregister a small set of physically interpretable mechanism masks
(impulse only, displacement plus impulse, velocity plus impulse, all outputs),
select by whole-friction source physical error subject to state/mechanism
dependence, and reconstruct analytic goal rankings once after freezing.

## Next step after Round 101

Keep the sealed same-depth branches and the accepted quantity-specific absolute
outcome composition. Add a paired learner whose examples are differences
between two sibling programs from the exact same pre-state. Train it with an
antisymmetric effect loss and an auxiliary consistency loss tying pairwise
differences back to the absolute terminal heads. Select only on whole-friction
source folds, require state and mechanism dependence, and preserve the untouched
physical-error, regret, and Spearman gates. Do not return to closed-loop claims
until local candidate ordering passes.

## Next step after Round 102

Retain the exact matched population, Round 101 absolute predictor, pair loss,
and integrable residual representation. Replace the generic expanded feature
map with a frozen low-dimensional contrast basis containing current relative
position and velocity, time-ordered commanded displacement/impulse summaries,
geometric contact opportunity, and only preregistered mechanism interactions.
Compare nested physical bases by whole-friction source folds and require positive
state and mechanism ablation degradation before opening the untouched split.

## Next step after Round 103

Freeze the Round 103 contact basis and construct at least twelve distinct
four-action anchor histories per physical context, spanning passive, monotonic
push, alternating lateral, push/retract, and mixed-speed regimes. Replay every
anchor separately before branching the unchanged twelve four-step candidates.
Require one exact pre-state digest per sibling group, at least twelve distinct
pre-state digests per context, state-space spread in relative pose and velocity,
whole-friction isolation, and the unchanged dependence, physical, regret, and
Spearman gates. Treat pair count by itself as insufficient evidence.

## Next step after Round 104

Keep the twelve equal-depth histories, candidate branches, contact basis, and
all coverage/authority gates. Execute the causal calibration probe in a separate
simulator episode, compute its observable latent, then reinitialize the scene at
the canonical approach geometry before replaying each anchor. Audit that probe
state cannot leak into task state except through the latent vector. Require
twelve distinct task pre-states and nonzero pose and velocity span in every
context before fitting any model.

## Next step after Round 105

Freeze the reset-isolated 6,912-row intervention protocol. Replace raw Cartesian
state interactions in the contact residual with geometry-aware quantities:
signed pusher-object surface gap, radial and tangential relative velocity,
cumulative radial command closure, per-step contact-opportunity hinges, and
bounded time-to-contact. Interact the six named mechanism coordinates only with
contact opportunity, radial impulse, and slip summaries. Preserve the absolute
physical anchor, paired integrability, all dependence/ranking gates, and the
sealed interpolation split.

## Next step after Round 106

Freeze the reset-isolated dataset and selected contact-time basis. Add only a
small named set of mechanism–state–action products: mechanism coordinate times
gap-weighted positive closure, radial-velocity-weighted closure, tangential-
velocity-weighted slip, cumulative contact hinge, early/late contact opportunity,
and bounded time-to-contact. Compare nested sparse sets with separate penalties,
retain matched ablations, and preserve every physical and ranking gate.

## Next step after Round 107

Construct a controlled state grid directly at episode initialization: exact
robot-object longitudinal gaps and lateral offsets crossed with every calibration
and interpolation friction. Run the isolated probe to obtain mechanism features,
reset, initialize the identical task geometry, and branch the unchanged candidate
programs immediately. Group and fold by controlled state and mechanism so no
state value can proxy friction. Preserve nonlinear contact-time features,
physical targets, analytic goals, and the sealed external audit. Initial object
velocity remains zero in this causal slice and must be expanded later.

## Next step after Round 108

Keep the exact factorial grid, friction crossing, isolated probe, candidate
programs, model, and gates. Remove only the task settle step. After simulator
initialization, define the pre-state directly from the commanded robot/object
poses and exact zero object velocity, compute its canonical digest, and execute
the first candidate action immediately. Audit one digest per grid cell across
all mechanisms and no physics substep before the branch.

## Next step after Round 109

Freeze the exact pre-physics factorial rows and four Round 109 candidates. For
each whole-friction fold, train three complete systems: full; no-state absolute
baseline plus no-state correction; and no-mechanism absolute baseline plus no-
mechanism correction. Compute paired effect error from each system's final
terminal predictions. Preserve selection, ranking, physical, identity, and
reproducibility gates. Do not change features, data, or thresholds.

## Next step after Round 110

Freeze the exact prephysics rows, contact-time representation, and whole-system
ablation protocol. For every sibling pair, compute its maximum normalized oracle
cost separation across the four frozen analytic goals using source rows only.
Weight the physical pair equation by `1 + alpha * relevance` for a small
preregistered alpha grid. Continue predicting the same five goal-independent
physical quantities. Retain unweighted physical error, whole-system causal
ablations, all ranking gates, and one untouched evaluation.

## Next step after Round 111

Return to Round 110's unweighted ridge `100`, absolute weight `0.1`, and exact
whole-system folds. Multiply the learned local physical residual by a scalar gain
from a frozen grid around one. Apply the same gain to full and ablated correction
paths, recompute final physical pair errors and ranking, and store the gain in a
strict runtime wrapper. Goals remain absent from both training and inference.

## Next step after Round 112

Freeze the accepted gain-`0.5` checkpoint and construct a factorial dynamic-state
intervention. Explicitly initialize nonzero object velocities across the same
geometries, mechanisms, and action programs without settling. Use source
velocity regimes for any selection and hold out at least one regime untouched.
Retain goal-independent physical outputs, whole-system state/mechanism ablations,
analytic ranking, exact state identity, immutable lineage, and reproducibility.

## Next step after Round 113

Integrate the accepted dynamic-state checkpoint with the existing dimensioned
objective and dispatch supervisor in a receding-horizon loop. At each action,
consume the observed moving state, predict the frozen candidate programs, rank
outside the physical model, execute one supervised action, and reobserve. Select
controller settings on source velocity/friction episodes only. Compare realized
cost with fixed-program, stationary-model, and idle policies, then open the joint
held-out velocity/friction audit once.

## Next step after Round 114

Freeze the Round 113 physical checkpoint and Round 114 execution populations,
baselines, thresholds, and supervisor. For each candidate at a replan, split its
remaining actions into chunks of at most four. Predict each chunk, update object
position and velocity, update robot position analytically from commanded motion,
accumulate impulse, and feed the predicted state into the next chunk. Rank the
full recursively composed terminal outcome with the same external objective.
Select only prefix length on source episodes and open the same joint untouched
population once.

## Next step after Round 115

Do not retrain yet. Generate matched ten-action trajectories with simulator
states recorded after actions 4, 8, and 10. For the same programs and initial
conditions, evaluate each chunk once from the true intermediate state and once
from the recursively predicted state. At every depth compare physical terminal
error, relative-geometry error, velocity error, impulse error, ranking regret,
and rank correlation. Preserve source/untouched separation and perform no
selection. Use the paired divergence to choose between closed-state training,
longer-horizon representation, or both.

## Next step after Round 116

Materialize source training rows at depths 0, 4, and 8 from the matched
trajectories. Represent observed robot-object geometry, object velocity,
mechanism latent, normalized progress, explicit valid chunk length, and the next
actions padded to the fixed schema. Fit one depth-balanced transition model and
select regularization using whole-friction source folds. Evaluate teacher-forced
physical error and analytic ranking separately at every depth on source,
held-out velocity, held-out friction, and joint held-out partitions. Do not run
closed recursion unless every depth passes its frozen authority gates.

## Next step after Round 117

Keep the balanced rows, folds, partitions, thresholds, and phase-aware physical
features fixed. Replace only the frozen depth-zero prediction anchor with an
inertial baseline: current velocity times valid chunk duration for displacement,
current velocity for terminal velocity, and zero impulse. Learn residual
contact/action/mechanism effects around that baseline. Select regularization on
source folds and require physical and ranking authority independently at every
depth and transfer partition before any closed rollout.

## Next step after Round 118

Freeze the accepted inertial phase checkpoint. Perform no fitting or controller
selection. From each true initial state, recursively predict chunks 0–4, 4–8,
and 8–10, updating object position, velocity, robot-relative geometry, progress,
valid chunk length, and cumulative impulse. Evaluate cumulative physical error,
ranking regret, and rank correlation at every depth on source, held-out velocity,
held-out friction, and joint held-out partitions. Reopen controller work only if
closed prediction passes every frozen authority gate.

## Next step after Round 119

Freeze the inertial baseline, learned checkpoint, trajectories, recursion,
metrics, and thresholds. On source trajectories only, evaluate correction gains
`{0.5,0.75,1,1.25,1.5}` applied uniformly to the learned residual at every
chunk. Require source physical and ranking authority at every depth. Select by
worst-depth source regret, then physical error and distance from gain one. Open
all three transfer partitions once after freezing the gain. Do not alter the
inertial term, features, model coefficients, or authority thresholds.

## Next step after Round 120

Freeze the accepted gain-`0.75` checkpoint, state recursion, objectives,
supervisor, populations, and execution budget. At every replan, score complete
remaining programs with calibrated closed prediction, execute one supervised
action, and reobserve. Select any controller setting only on source episodes.
Compare realized cost and safety with the Round 114 local dynamic controller,
stationary controller, fixed program, and idle policy; open friction, velocity,
and joint transfer partitions once only after source feasibility is frozen.

## Next step after Round 123

Freeze the Round 121 and Round 123 records. For every context and goal, obtain
the initial program ranking from both the old Round 113 local predictor and the
Round 120 calibrated full-horizon predictor. Execute each selected program once
under identical commitment, and include crossed executions where each
predictor's selected program is evaluated under the same simulator state.
Measure selection agreement, predicted-versus-realized ordering, goal-stratified
regret, and especially the zero-displacement held-out-friction strata. Perform
no controller tuning until the old predictor's fixed-policy advantage has a
matched causal explanation.

## Next step after Round 125

Freeze the Round 120 learned correction, residual gain, features, trajectories,
partitions, recursion, and authority thresholds. For chunks whose commanded
actions are all exactly idle, replace constant-velocity inertia with exponential
passive decay. Select `lambda >= 0` on source trajectories only using closed
physical and ranking authority; keep ordinary inertia for every active chunk.
Open held-out friction, velocity, and joint partitions only after selection.
First test prediction and ranking at depths 4, 8, and 10. Do not reopen realized
controller execution until every frozen prediction authority passes.

## Next step after Round 126

Freeze the accepted passive-decay checkpoint and rerun the Round 121 realized
controller protocol without changing candidate programs, objective, goals,
supervisor, populations, thresholds, or baseline implementations. Retain prefix
`2` as the primary frozen controller setting; optionally audit prefixes `1` and
`4` on source only if preregistered as secondary diagnostics. Require improvement
over local, stationary, old fixed, and idle on source and each separate transfer
partition before accepting realized controller authority.

## Next step after Round 128

Construct mirrored pairs under reflection across the longitudinal axis: negate
all lateral positions, velocities, goals, and action components; swap left/right
program semantics; preserve longitudinal quantities, friction, timing, and
latent identity. Compare Round 126 predicted physical outcomes and ranks with
mirrored simulator effects from the frozen Round 127 records or new matched
executions where necessary. Measure reflection error separately for model,
program library, objective, and simulator. Do not impose equivariance or tune a
directional correction until the violating component is causally identified.

## Next step after Round 130

Freeze the Round 126 checkpoint and Round 130 program suite. Construct a
reflection-equivariant predictor by averaging each prediction with the reflected
prediction of its exactly mirrored state-action input, reflecting that second
output back before averaging. This group average must be exactly equivariant by
construction and introduce no goal field. Evaluate it first on the original
Round 126 source trajectories and require every physical and ranking authority
to remain satisfied. Then open existing transfer partitions and a newly balanced
`+/-0.06 m/s` lateral-velocity audit. Do not execute a controller until
prediction, ranking, and mirrored-coverage gates pass.

## Next step after Round 131

Do not promote the rejected equivariant checkpoint and do not execute a
controller. Freeze both the accepted Round 126 model and the rejected Round 131
intervention. Generate matched simulator contexts with lateral velocity
`+0.06 m/s` and `-0.06 m/s`, reflecting lateral position, goals, actions, and
program semantics while preserving longitudinal state, friction, mechanism,
timing, and latent identity. Measure ground-truth substrate reflection error,
Round 126 prediction error, Round 131 prediction error, cost symmetry, and
ranking equivariance on exact pairs. Use this diagnostic only to decide whether
the next repair belongs to data coverage, model structure, or the simulator.

## Next step after Round 132

Freeze the Round 132 paired evidence. Preregister a contact-asymmetry audit that
repeats the worst and best programs under reversed pair execution order, fresh
simulator processes, mirrored geometry, and multiple deterministic solver
settings where exposed. Stratify by contact count, impulse, friction, and
program phase. Test whether the large `speed_ramp` violation is invariant to
branch order and process lifetime. If it is stable, represent dynamics as an
equivariant reference plus a bounded, balanced-data asymmetry residual. If it
changes with execution order or solver configuration, repair or quantify the
substrate before model training. Keep controller execution closed.

## Next step after Round 133

Build a diagnostic-only wrapper around the immutable bridge that reports and
controls solver iterations and cone-friction mode. Run the frozen Round 133
primary population at 50, 150, and 300 iterations with cone friction disabled
and enabled, retaining deterministic overlapping pairs and the fixed time step.
Require exact repeatability and effective-setting acknowledgement. Compare
case-level residual magnitude, direction, contact timing, and impulse against
the canonical configuration. Do not train until solver-stable structure and
solver-sensitive uncertainty have been separated.

## Next step after Round 134

Freeze the exact-equivariant Round 131 point predictor and the complete solver
ensemble. Generate source-friction outcomes across all six settings, calibrate
finite-sample per-coordinate conformal radii without goals or transfer reads,
and preserve point predictions bit-for-bit. Then open interpolation frictions
once and measure pooled and worst-solver coverage, interval width, and reflected
set equivariance. Do not learn a directional mean residual and do not execute a
controller until uncertainty coverage is authoritative.

## Next step after Round 135

Freeze the rejected global envelope and unchanged Round 131 point model. Build
reflection orbits over the fifteen exact programs and calibrate one coupled
coordinate-radius vector per orbit from source rows only. Dispatch by exact
ten-action tuple and fail closed for unknown programs. Reopen the identical
6,480 transfer rows once, retaining `0.90` pooled and `0.85` worst-solver
coverage gates. If high-friction undercoverage persists, add only a source-
learned observable contact-risk scale; never use solver identity or outcomes at
inference.

## Next step after Round 136

Split the five source frictions into scale-fit `{0.10, 0.55, 1.10}` and
conformal-calibration `{0.30, 0.80}` roles. Fit coupled positive residual-scale
heads from reflection-invariant point predictions, action statistics, episode
latent, gap, and absolute offset. Calibrate normalized residual quantiles only
on the second role. Open unchanged interpolation frictions once and retain the
`0.90` pooled and `0.85` worst-solver gates. Report risk-decile calibration and
never expose solver identity or realized contact to inference.

## Next step after Round 137

Freeze the rejected linear scale and all three data roles. Fit deterministic
bounded nonlinear absolute-residual quantiles using only the existing invariant
feature schema and source-fit cross-validation. Couple reflected coordinate
heads, cap radii at preregistered source-support limits, and apply only an
additive finite-sample correction on the disjoint calibration role. Reopen the
same transfer rows once, report source-support distance alongside every
coverage slice, and retain the `0.90` pooled, `0.85` worst-solver, and physical
width gates. Do not use solver identity, friction label, realized contact, or
transfer-derived inflation.

## Next step after Round 138

Freeze the rejected bounded model. Compute its nearest-center support distance
on the disjoint source-calibration role and fix the authority threshold at that
role's finite-sample `0.90` quantile. Return intervals only inside that boundary
and an explicit abstention outside it. Reopen the same sealed population once
and require both calibrated authorized predictions and at least `0.80` overall
retention (`0.70` per solver). If support selection cannot meet both, expand the
source physics/data distribution before another uncertainty model change.

## Next step after Round 139

Acquire and hash source-only rows at friction `0.15` and `0.25` across the full
solver/geometry/sign/program design. Before reading their contact outcomes,
compute a conservative reflection-invariant contact-reachability certificate
from initial geometry and planned longitudinal motion. Audit target impulse and
the frozen point/interval errors separately for certified noninteraction and
possible contact. Use this evidence to choose either an analytic no-interaction
mean composition or expanded low-friction contact training; do not promote the
already-opened `0.20` transfer targets into training.

## Next step after Round 140

Compose exact zero cumulative impulse and a degenerate zero interval only when
the accepted certificate returns `certified_noninteraction`. Add friction
`0.15` to conditional-quantile fitting and `0.25` to disjoint conformal
calibration for the remaining contact-capable population. Freeze this full
procedure, then generate new sealed frictions `0.18` and `0.22` across all six
solvers. Require `0.90` pooled and `0.85` worst-solver coverage while preserving
exact reflection and the original physical radius limits.

## Next step after Round 141

Run the unchanged settle-plus-fast-push identification probe at every `0.005`
friction increment from `0.15` through `0.25` for all six solver settings, twice
in fresh processes. Retain both the 16-dimensional fingerprint and its
dimensioned probe transition. Measure adjacent latent and physical-outcome
jumps, cone-formulation divergence, iteration sensitivity, and distance to the
Round 141 fitted centers. Do not train another outcome or uncertainty model
until representation discontinuity is separated from physical discontinuity.

## Next step after Round 142

Use the immutable dense probe evidence to construct a dimensionally normalized
joint fingerprint-and-probe space, separately for cone-on and cone-off contact.
Run a deterministic farthest-first covering procedure with endpoint anchors and
a frozen radius threshold, and compare it with an equal-size uniform-friction
design. Preserve iteration count as an invariance audit rather than a source
dimension. This round selects acquisition locations only; full rollout
collection, model training, and newly sealed validation follow in later rounds.

## Next step after Round 143

Materialize the complete Round 135 full-rollout factorial at the accepted
cone-specific friction anchors across all three iteration settings. Preserve
state, action, contact, target, initialization, provenance, and reflection
records, then independently regenerate the population byte-for-byte. Keep
off-grid frictions `0.1775`, `0.2075`, and `0.2275` entirely absent for later
sealed validation. Do not train or choose an uncertainty model in acquisition.

## Next step after Round 144

Assign entire cone-specific friction anchors to disjoint fit and conformal-
calibration roles by alternating their frozen ascending order, beginning and
ending with fit anchors. Audit opposite-role coverage in source probe space and
emit an immutable row-role manifest. Do not inspect terminal targets, physical
post-states, contacts, or residuals while assigning roles. Model architecture
and training begin only after this separation is sealed.

## Next step after Round 145

Build the causal one-step transition dataset from the sealed trace manifest.
Fit reflection-structured nonlinear displacement, velocity, contact, and
impulse heads on 97,200 fit transitions, then use 75,600 disjoint transitions
only for bounded conformal correction and evaluation. Compose certified
noninteraction before learned contact inference. Freeze and serialize the model
before generating any reserved off-grid validation population.

## Next step after Round 146

Freeze the accepted 26.5 KB checkpoint and generate complete trace populations
at reserved frictions `0.1775`, `0.2075`, and `0.2275` across all six solver
settings. Independently reproduce the 6,480-program dataset, then evaluate the
unchanged one-step model, intervals, contact head, and noninteraction certificate.
Do not use transfer outcomes for any repair or selection in this round.

## Next step after Round 147

Run the frozen transition recursively through every reproduced off-grid
ten-step program. After initialization, prohibit all recorded intermediate
states and contacts from the recursive path; update object state and causal
contact history from predictions while integrating known robot commands. Compare
horizon-wise error with teacher forcing and recursive constant motion. Treat
accumulated interval widths as diagnostic only, not calibrated trajectory sets.

## Next step after Round 148

On the original fit-role source programs, recursively generate model-visited
states and branch the simulator independently from every predicted pre-action
state at steps 1–9. Record 87,480 one-step physical interventions with effective
initialization provenance and causal predicted history. Reproduce the population
byte-for-byte. Do not train in acquisition and do not read opened Round 147
targets or generate the next reserved mechanism values.
# Next step after Round 349

Bridge the accepted Python CLF-CBF reasoning precedent and the native ABI-v19 contact-
load transaction with a deliberately narrower native tracking proof. Round 350 will
compute articulated joint accelerations from declared position/velocity references,
certify a one-step discrete quadratic Lyapunov contraction, and allow predicted joint
and physical resource state to commit only when the unchanged ABI-v19 force path is
fully feasible. Do not claim continuous-time, robust, servo, or hardware stability.
# Next step after Round 350

Test bounded robustness without promoting model branches to truth. Round 351 will
enumerate a fixed declared set of additive joint-acceleration disturbances, require
the tracking inequality and unchanged ABI-v19 physical certificate in every branch,
and report a deterministic worst case. Because the realized scenario is unknown at
proposal time, no scenario-specific predicted state may commit; observation-driven
reconciliation remains a later boundary.

# Next step after Round 351

Round 351 has accepted finite-set proposal robustness without treating a hypothetical
branch as realized state. The next research boundary should be observation-driven
state reconciliation: define timestamped measured joint/contact/resource evidence,
associate it with one prior proposal without assuming a scenario label, and advance
mutable state only through a fail-closed correction certificate. Preregister its
observability, ambiguity, delay, rollback, and estimator-consistency claims before
assigning an ABI or implementing it; do not reinterpret finite scenario coverage as
calibrated uncertainty or state-estimation truth.

Round 352 is now preregistered at
`docs/rounds/352_observation_driven_state_reconciliation_plan.md`. Its implementation
must replay all original branches to reconstruct omitted hypothetical resource states,
use complete timestamped observations, reject ambiguity, and commit observed state
atomically. The preregistration, not implementation convenience, controls its claims.

# Next step after Round 352

Round 352 is accepted but exposes an explicit multi-epoch state: joint kinematics at
$t+\Delta t$ and inherited physical resource state at $t$. Round 353 should first
preregister a time-aligned propagation boundary. It must propagate contact, mode,
actuator exposure, electrothermal, and source state to the same horizon under a
declared hold/interpolation model, quantify integration residuals and subdivision
sensitivity, and abstain on missing inputs or excessive gaps. It may not backdate,
forward-label, or interpolate measured state without an explicit model and error
claim, and it must not claim general asynchronous sensor fusion or hardware truth.

# Next step after Round 353

Round 353 accepts declared-model time alignment but still trusts caller-supplied
horizon contact evidence. Round 354 should preregister a sensor-evidence boundary for
contact kinematics: timestamp/frame/calibration identities, bounded gap and relative-
velocity uncertainty, cross-sensor consistency, missing/occluded evidence abstention,
and propagation only when intervals remain inside the accepted contact mode. It must
not claim raw perception, calibration truth, probabilistic optimality, or hardware
safety merely from typed sensor records.

# Next step after Round 354

Round 354 establishes conservative synchronous interval adaptation, but the registry
is caller-declared and every record must already share one horizon. Round 355 should
preregister bounded asynchronous contact evidence: explicit clock domains, bounded
latency and clock error, out-of-sequence abstention, and a declared transport model
that moves each interval to a common epoch without silently treating interpolation as
measurement. It must preserve hybrid-mode boxes and downstream atomic rollback, and
must not claim calibration truth or general asynchronous state-estimation accuracy.

# Next step after Round 355

Round 355 accepts bounded asynchronous transport but treats clock-error, acceleration,
calibration, and watermark contracts as caller declarations. Round 356 should
preregister cross-epoch contact-frame transport with bounded angular motion. It must
derive how uncertain frame rotation encloses vectors and signed gap without applying
componentwise bounds in incompatible frames, preserve mode-safe ABI-v24 composition,
and include zero-rotation and frame-covariance controls. It must not infer pose or
angular-rate truth from typed declarations.

# Next step after Round 356

Round 356 handles coordinate rotation only under a same-normal contract. Round 357
should preregister bounded contact-point kinematics for moving frames: angular velocity,
lever-arm uncertainty, the $\omega\times r$ contribution, and changing-normal gap-rate
geometry. It must distinguish coordinate change from physical motion, preserve interval
and hybrid-mode soundness, and include zero-lever-arm, zero-angular-rate, sign, frame-
covariance, and independent trajectory controls. It must not claim geometry or angular-
state truth from caller declarations.

# Next step after Round 357

Round 357 certifies changing-normal gap rate but deliberately does not integrate it.
Round 358 should preregister a geometry-aware interval gap integrator that couples
$n(t)$, point displacement, point velocity, and their bounded derivatives over the
clock/latency interval without double-counting ABI-v25 acceleration. It must prove
zero-normal-rate reduction, subdivision behavior, enclosure of independent trajectories,
and hybrid-event abstention. It must not equate a gap-rate box with integrated gap truth.

# Next step after Round 358

Round 358 closes the constant-residual first-order case. Round 359 should introduce an
independently declared $\dot Q$ enclosure and derive the second-order integral
remainder. It must reduce exactly at $\dot Q=0$, expose a first-order negative control,
preserve hybrid abstention and rollback, and avoid relabeling ABI-v25 acceleration as a
geometric residual derivative.

# Next step after Round 359

Round 359 closes the affine residual-rate case. Round 360 should preregister a bounded
$\ddot Q$ model and cubic interval-Taylor remainder, with exact ABI-v29 reduction,
quadratic trajectory controls, subdivision diagnostics, hybrid abstention, and the
same atomic rollback boundary. It must not claim derivative truth or general nonlinear
convergence from finite boxes.

# Next step after Round 360

Round 360 closes the single-interval quadratic residual-rate case. Round 361 should
define a bounded contiguous temporal partition with independently certified local
Taylor data, exact one-cell reduction, uncertain boundary handling, and whole-
transaction hybrid abstention. Refinement must remain bounded and must not be presented
as a proof of general convergence or event timing.

# Next step after Round 361

Round 361 composes independently declared local cells but does not connect their state
models. Round 362 should add explicit interval transition constraints for residual rate
and its derivative at every cell boundary, with exact quadratic controls and
inconsistent-transition negatives. Pairwise consistency must not be overstated as proof
of a unique global smooth trajectory.

# Next step after Round 362

Round 362 preserves componentwise interval states but loses the correlation between
$Q$ and $J$. Round 363 should introduce a bounded joint affine-set representation and
linear transition, with a conservative sufficient containment test, shared-coefficient
sampling, and an impossible-box-corner negative control. Sufficient-test failure must
not be mislabeled as proof of set disjointness.

# Next step after Round 363

Round 363 preserves correlation but adds a generator per transition and has a fixed
budget. Round 364 should define deterministic conservative order reduction: preserve
selected named generators and box the discarded remainder with axis generators. It
must quantify correlation loss, keep ranking frozen, and avoid claims of optimal or
minimal-volume reduction.

# Next step after Round 509

Round 509 proves finite persistence of authenticated remediation outcomes but does
not prove that each cycle used newly acquired evidence. Round 510 should bind
unit-level acquisition lineage across cycles, quantify replay and novelty, and enforce
a preregistered non-reuse policy. Different certificate wrappers must not convert the
same evidence unit into an independent longitudinal observation.

# Next step after Round 510

Round 510 exposes acquisition replay but does not itself produce the final evidence-
promotion conjunction. Round 511 should compose ABI v173 persistence and ABI v174
non-reuse qualification, preserve every blocker independently, and remain strictly
proposal-only with no controller or execution authority.

# Next step after Round 511

Round 511 composes persistence and non-reuse, but unique unit identities still do not
establish independence. Round 512 should bind acquisition units to declared common-
cause clusters, quantify cluster reuse and multiplicity by axis, and avoid interpreting
cluster diversity as a proof of statistical independence.

# Next step after Round 519

Round 519 proves exact terminal derivation for finite joint-persistence evidence but
does not apply that evidence to a promotion decision. Round 520 should compose ABI
v183 with the pre-renewal blocker vector, clear only lineage-qualified persistence,
non-reuse, and remediated-cluster blockers, preserve all unrelated failures exactly,
and retain every controller, runtime, hardware, safety, and execution prohibition.

# Next step after Round 520

Round 520 qualifies a research-promotion decision but does not name a deployable model
artifact. Round 521 should bind the exact promoted certificate to immutable model,
training-configuration, dataset, canonical world-state, and canonical action-schema
identities. Registration must remain distinct from runtime loading, controller
activation, safety approval, and hardware execution.

# Next step after Round 521

Round 521 identifies a portable candidate and canonical schemas but does not prove a
company adapter maps its robot or virtual-agent interface correctly. Round 522 should
bind an immutable embodiment adapter and verify finite state/action mapping vectors,
units, frames, dimensions, modes, missing-data behavior, and timing declarations while
retaining all runtime, safety, and execution prohibitions.

# Next step after Round 522

Round 522 proves finite adapter conformance but does not load or invoke the registered
model. Round 523 should compose exact registration and adapter certificates into a
deterministic offline inference transcript: source state to canonical tensor, explicit
memory, model-provider output, canonical proposal, and target mapping. It must expose
no actuator or device transport and must not interpret deterministic plumbing as model
intelligence, physical correctness, real-time behavior, safety, or execution authority.

# Next step after Round 523

Round 523 proves a pure callback can compose the registered model identity and
conformant adapter into an offline transcript, but it does not define a reusable
provider lifecycle or memory-ownership contract. Round 524 should introduce a
versioned provider function table with caller-owned state and buffers, deterministic
reset/replay, structured errors, canary checks, and robot/virtual smoke conformance.
It must not load an OS dynamic library or claim production-model quality, process
isolation, real-time behavior, safety, deployment, or execution authority.

# Next step after Round 524

Round 524 verifies a supplied function table but does not discover or load a provider
binary. Round 525 should bind a content-addressed local bundle, canonical relative
path, platform/architecture, dependency allowlist, one versioned entry symbol, and an
exact load-to-unload receipt sequence. It must disable search paths and environment
resolution and must not describe in-process native loading as sandboxing, safety,
production readiness, or execution authority.

# Next step after Round 525

Round 525 loads and exercises a provider binary inside the host process, so a provider
crash, hang, or memory violation can still affect the host. Round 526 should launch a
content-addressed worker process with a minimal versioned protocol, strict message and
resource bounds, crash/timeout recovery, exact cleanup receipts, and no inherited
network, device, actuator, controller, or hardware handles. It must report only the
OS containment properties actually configured and tested, and must not promote
process separation into a universal sandbox, safety, deployment, or execution claim.

# Next step after Round 526

Round 526 contains one provider-process failure but does not resume useful work.
Round 527 should add content-addressed state checkpoints, idempotent logical request
identities, terminate-before-restart ordering, one-uncommitted-request replay, fixed
retry/deadline budgets, and circuit breaking. No output may publish before checkpoint
commit, and offline recovery must not be described as distributed exactly-once
delivery, production availability, safety, deployment, or execution authority.

# Next step after Round 527

Round 527 proves one bounded crash-after-commit recovery but not a multi-boundary
history or circuit reset. Round 528 should inject failures before commit and during
restore, replay, checkpoint, and shutdown; bind per-epoch and lifetime budgets; reject
same-epoch work after circuit opening; and require an authenticated newer epoch for one
half-open probe. Finite recovery remains distinct from production availability,
consensus, safety, deployment, or execution authority.

# Next step after Round 528

Round 528 verifies bounded recovery across multiple failures but still assumes one
preselected provider. Round 529 should introduce a content-addressed provider catalog,
hard task-capability filtering, deterministic dimensioned preference scoring, stable
tie resolution, rejection explanations, permutation invariance, and binding of the
selected provider into the existing offline inference/recovery interface. It must
abstain rather than weaken requirements and must not infer quality, safety, deployment,
or execution authority from compatibility.

# Next step after Round 529

Round 529 selects among declared content-addressed provider capabilities but does not
authenticate who authorized those declarations. Round 530 should verify canonical
catalog signatures with a standard primitive, explicit offline trust domains,
publisher authorization, validity windows, monotonic sequence state, key/provider
revocation, and controlled key rotation before handing surviving entries to ABI v193.
It must not equate publisher authentication with provider quality, binary safety,
physical correctness, safety, deployment approval, or execution authority.

# Next step after Round 530

Round 530 authenticates and selects a provider catalog entry but does not yet prove
that the exact selected bundle is the process actually activated. Round 531 should
bind the ABI v194 receipt to an already-opened content-verified bundle handle, the
contained worker protocol, recovery state, task, and session; reject path or identity
substitution; and run robot and virtual transcripts end to end. This remains bounded
offline activation, not universal TOCTOU elimination, binary safety, model quality,
physical correctness, deployment approval, safety, or execution authority.

# Next step after Round 531

Round 531 proves the exact authenticated selection-to-worker activation chain on the
tested Windows configuration, but robotics deployments commonly target Linux. Round
532 should separate platform-neutral activation semantics from platform file/process
mechanics, preserve the existing Windows retained-handle proof, and add Linux
descriptor-based exact-file, no-symlink, close-on-exec, containment, reaping, and
recovery parity. It must not weaken any identity, task, sequence, publication,
abstention, or authority boundary merely to obtain portability.

# Round 533 sealed: structured observation ingress

Round 532 makes authenticated provider activation portable across Windows and Linux,
but the deployed native stack still begins from an already-constructed physical-state
snapshot. Round 533 adds a modality-independent structured observation ingress:
source/schema/frame/clock/calibration binding, interval-consistent multi-source fusion,
explicit conflict and missingness, bounded prior persistence under declared drift, and
canonical robot-joint/object/contact state output. Perception remains an adapter; the
round does not claim image understanding, object discovery, environment completeness,
causal correctness, safety, deployment, or execution authority.

ABI v196 now seals this boundary with exact interval intersection, explicit conflict
and missing-state abstention, exact-lineage drift-bounded persistence, canonical
robot/virtual output, strict adversarial validation, complete Windows and Linux
regression suites, and independent installed-SDK consumers. The next round must be
selected from a fresh gap audit of the environment-state-to-dynamics path rather than
expanding this ingress into modality processing or execution authority.

The post-seal integration audit found and corrected an ordering/orientation mismatch
with ABI v127. The final gate now exercises the actual ABI v127 binder and constructs
an ABI v128 transition and ABI v129 interval prediction from two ingress-produced
states; mixed entity IDs and a four-component dimensionless orientation ensure the
former mismatch cannot hide.

# Round 534 sealed: canonical provider-state tensor

The post-ingress audit found that ABI v196 exposed typed sparse physical channels
while the portable provider boundary consumed an eight-value dense tensor with no
identity-bound mapping between them. ABI v197 now closes that gap through an explicit
sealed feature schema: full channel identity, interval statistic, tensor index, and
affine normalization are all declared and validated. The output is the exact provider
input type already consumed by the portable inference and contained-provider stack.

This is state representation plumbing, not learned reasoning. The next audit must
connect a materialized live tensor to an authenticated provider invocation and bind
the returned action or predicted-state semantics without treating deterministic bytes
as evidence of physical correctness, causality, stability, safety, or authority.

# Round 535 selected: authenticated live provider inference

The audit found that ABI v190 is correctly limited to replaying a sealed evaluation
suite whose outputs are known in advance. Round 535 therefore adds a distinct ABI v198
live exchange: one complete ABI v197 tensor enters the exact worker object retained by
ABI v195, and one previously unknown result returns under explicit canonical-action
schema, dimension, finiteness, digest, sequence, and lifecycle checks. The result is a
proposal only. Existing evaluation and recovery protocols remain unchanged, and no
hardware, controller, safety, deployment, execution, quality, or physical-correctness
authority is inferred.

ABI v198 is now sealed with Windows retained-lock and Linux sealed-descriptor
execution, robot and virtual unknown-input proposals, symmetric worker-failure
containment, complete regression suites, and installed-SDK verification. The next gap
audit must connect the canonical proposal to an explicit embodiment action adapter and
downstream safety/revalidation chain without allowing provider inference to bypass
those independent authority boundaries.

# Round 536 sealed: live embodiment-action materialization

The audit found that ABI v186 proves adapters only against sealed probes, while the
existing typed-action paths are bound to older recommendation lineages. ABI v199 now
consumes ABI v198 directly, applies the exact conformance-qualified permutation, sign,
and scale into an explicit target interface, and emits a body-coordinate proposal with
no execution authority. The implementation separately binds the registered ABI v186
schema identifier and the full ABI v198 schema content identity. Windows 215/215,
Linux 216/216, installed ABI v199 consumers, and 198/198 header parity are sealed.
Live-state freshness, safety, controller arbitration, and execution remain downstream
gates and must be selected only after a fresh post-seal audit.

# Round 537 sealed: live proposal state revalidation

The post-seal audit found that ABI v199 produces body coordinates but does not prove
that the ABI v196 state underlying the ABI v197 tensor is still current. ABI v200 now
reconstructs the exact ABI v199-to-v198-to-v197-to-v196 lineage and compares a new ABI
v196 snapshot against a sealed, dimensioned channel-drift and maximum-age envelope.
It abstains on staleness, excessive drift, missing or forbidden persisted critical
evidence, or lineage mismatch. Windows 217/217, Linux 218/218, independent installed
ABI v200 consumers, and 199/199 header parity are sealed. Safety, controller
arbitration, hardware, and execution remain separate downstream gates.

# Round 538 sealed: live temporal action feasibility

The audit found that ABI v108 and ABI v112 are coupled to an older proposal lineage.
ABI v201 adds a live-native gate joining exact ABI v199/v200 identities, one clock
domain, an explicit prior reference, and a typed per-channel slew policy. Windows
219/219, Linux 220/220, installed ABI v201 consumers, and 200/200 header parity are
sealed. Collision safety, higher-order actuator dynamics, controller tracking,
hardware approval, and execution remain downstream independent gates.

# Round 539 selected: live action-state semantic binding

The post-ABI v201 audit found that higher-order physics cannot yet be stated
truthfully: ABI v199 retains canonical coordinate IDs after body mapping, but does not
publish the entity/component state tuple needed to associate a target body channel
with the current ABI v196 state. Round 539 therefore preregisters ABI v202 to
reconstruct that exact relation through ABI v198 schema and ABI v186 mapping lineage.
Position and velocity actions receive typed state analogues and transformed current
intervals; effort, gripper, and virtual-control kinds are explicitly marked as having
no universal ABI v127 state analogue. No dynamic or safety claim is inferred.

ABI v202 is now sealed. Robot and virtual targets exercise a nontrivial permutation,
negative sign, positive scale, direct position/velocity relations, and an explicit
effort channel without a fabricated state analogue. Windows 221/221, Linux 222/222,
installed ABI v202 consumers, and 201/201 header parity pass. The next audit may now
state mode-specific physics against proven action-state relations.

# Round 540 selected: live robust kinematic reachability

The ABI v202 post-seal audit found that ABI v201 elapsed time is historical command
age, not a future motion horizon. Round 540 therefore preregisters ABI v203 with an
explicit per-channel future horizon and exact interval equations for position and
velocity constant-acceleration profiles. The theorem uses a pointwise robust
$\forall$-state/$\exists$-acceleration quantifier and leaves effort, gripper, actuator,
multibody, collision, controller, and execution claims outside its boundary.

ABI v203 is now sealed. Exact interval equations, negative-sign mapping, robot and
virtual targets, equality boundaries, zero displacement, policy permutation, and
distinct failure domains pass. Windows 223/223, Linux 224/224, installed ABI v203
consumers, and 202/202 header parity are sealed. Non-kinematic modes remain explicitly
unresolved for later actuator-specific routing.

# Round 541 selected: live action dimensional semantics

The ABI v203 post-seal audit found that effort routing is blocked by a dimensional
ambiguity: older APIs reuse raw numeric codes without a common named force/torque
contract, and ABI v198 accepts any nonzero action unit. Round 541 therefore
preregisters ABI v204 to bind every canonical/target unit code to an explicit physical
dimension and to distinguish torque from linear force before any actuator claim.

ABI v204 is now sealed. It binds dimensions through exact content identities and
rejects force/velocity numeric collisions, torque/force swaps, and opaque controls on
physical targets. A missing descriptor abstains rather than fabricating semantics.
Windows 225/225, Linux 226/226, installed ABI v204 consumers, and 203/203 header parity
pass. Unit conversion, calibration, actuator and multibody feasibility remain separate.

# Round 542 selected: live joint-effort demand binding

The ABI v204 post-seal audit found that dimensional effort identity alone is not a
valid actuator observation. Effort-speed envelopes require the current velocity of
the same joint, and the effort adapter scale cannot be applied to velocity because it
has a different physical dimension. Round 542 therefore preregisters ABI v205 to join
canonical torque/force proposals to exact same-joint angular/linear velocity intervals
from the current ABI v196 snapshot. This prepares—not proves—robust actuator
feasibility and retains all calibration, dynamics, safety, and execution boundaries.

ABI v205 is now sealed. Mixed torque/force demands survive action and snapshot
permutations, preserve velocity uncertainty intervals, and use canonical effort even
when the body-mapped command has different sign and scale. Missing, duplicate, and
dimensionally incompatible velocity evidence abstains. Windows 227/227, Linux
228/228, installed ABI v205 consumers, and 204/204 public-header parity pass. Robust
actuator-envelope feasibility remains the next independent contract.

# Round 543 selected: live robust actuator-envelope feasibility

The ABI v205 post-seal audit establishes an exact finite robust evaluator for the
legacy monotone actuator model. Fixed effort makes motor effort piecewise constant in
motoring/regeneration regions, motor speed is affine in joint velocity, and envelope
limits are nonincreasing in absolute speed. Interval endpoints plus included zero are
therefore sufficient exact witnesses. Round 543 preregisters ABI v206 to evaluate all
effort, speed, signed-envelope, quadrant, and peak-exposure constraints over the full
velocity interval while retaining declared-model and non-authority boundaries.

ABI v206 is now sealed. Exact endpoint-plus-zero extrema cover signed transmission,
motoring/regeneration, effort, speed, monotone signed envelopes, quadrants, and peak
exposure. Two hundred generated intervals agree with dense 10,001-point oracles.
Windows 229/229, Linux 230/230, installed ABI v206 consumers, and 205/205 public-header
parity pass. Model truth, inverse dynamics, calibration, collision, control, and
execution remain independent.

# Round 544 selected: live affine acceleration witness

The post-ABI v206 dynamics audit found that ABI v203's pointwise robust reachability
interval is not itself one inverse-dynamics input. Round 544 therefore preregisters
ABI v207 to expose the closed-form affine Skolem witness that selects a constant
acceleration from the measured initial position/velocity. This converts an existential
set statement into an explicit state-conditioned motion law while withholding
continuous-control, multibody, collision, hardware, and execution claims.

ABI v207 is now sealed. The published affine laws reproduce every ABI v203
acceleration interval and satisfy terminal position or velocity equations across
10,000 deterministic interior states. Windows 231/231, Linux 232/232, installed ABI
v207 consumers, and 206/206 public-header parity pass. This is an initial-state
constant-acceleration witness, not continuous feedback or inverse dynamics.

# Round 545 selected: live inverse-dynamics input assembly

The ABI v207 post-seal audit shows that acceleration alone cannot define a recursive
Newton-Euler problem. Round 545 therefore preregisters ABI v208 to bind a complete
fixed-base rigid tree, current position/velocity evidence, explicit action-to-state
and state-to-dynamics coordinate transforms, gravity/base acceleration, and external
wrenches into deterministic ABI v9 inputs. It must fail rather than invent a zero
state. Required generalized effort and actuator feasibility remain later contracts.

ABI v208 is now sealed. It produces complete ABI v9 arrays for revolute, prismatic,
fixed, serial, and branched declared models; missing state is never replaced with
zero. Windows 233/233, Linux 234/234, installed ABI v208 consumers, and 207/207
public-header parity pass. Required effort is deliberately not published yet.

# Round 546 selected: live inverse-dynamics effort

The post-ABI v208 audit separates provider-proposed effort from dynamics-required
effort. Round 546 preregisters ABI v209 to execute the sealed recursive Newton-Euler
kernel on the exact assembled problem and publish dimensioned per-joint demands plus
body wrench transmission. Model truth, uncertainty robustness, actuator feasibility,
feedback, collision, and execution remain independent.

ABI v209 is now sealed. Independent prismatic and revolute closed forms, fixed/serial/
branched/mixed trees, velocity coupling, and 500 generated linearity cases pass.
Windows 235/235, Linux 236/236, installed ABI v209 consumers, and 208/208 public-
header parity pass. These are declared-model demands, not actuator or hardware claims.

# Round 547 selected: live dynamics actuator feasibility

The ABI v209 post-seal audit finds that dynamics-required effort and actuator-envelope
evaluation remain on disconnected evidence paths. Round 547 preregisters ABI v210 to
join each exact required torque/force and velocity to its same-joint declared actuator
model, evaluate transmission, efficiency, signed envelope, quadrant, and peak exposure,
and publish stable limiting witnesses. This is exact-state declared-model feasibility,
not state/parameter robustness, calibrated hardware truth, feedback, safety, or
execution authority.

ABI v210 is now sealed. It maps exact ABI v209 required torque/force and velocity
through same-joint signed transmission, efficiency, effort-speed envelopes, quadrants,
and temporal peak exposure. Five hundred generated scalar-oracle cases pass. Windows
237/237, Linux 238/238, installed ABI v210 consumers, and 209/209 public-header parity
pass. Parameter truth, uncertainty robustness, feedback, safety, and execution remain
independent.

# Round 548 selected: live interval inverse dynamics

The ABI v210 post-seal audit finds no scientifically valid bridge from existing
state-transition conformal residuals to generalized torque uncertainty. Round 548
therefore preregisters ABI v211 to propagate declared intervals over spatial-inertia
coefficients, gravity/base acceleration, and external wrenches through the exact ABI
v208 kinematics using outward-rounded interval recursive Newton-Euler equations. The
result will be an inclusion enclosure, not parameter identification, probabilistic
coverage, calibrated hardware truth, or execution authority.

ABI v211 is now sealed. Outward-rounded interval recursive Newton-Euler propagation
contains 1,000 prismatic and 1,000 physically realizable revolute samples, including
signed off-diagonal spatial-inertia terms, and covers fixed, serial, and branched trees.
Windows 239/239, Linux 240/240, installed ABI v211 consumers, and 210/210 public-header
parity pass. Real parameter containment, physical realizability of the full coefficient
box, statistical coverage, actuator feasibility, and execution remain independent.

# Round 549 selected: live robust interval actuator feasibility

ABI v211 encloses required effort but ABI v210 evaluates only its nominal value. Round
549 preregisters ABI v212 to join the complete torque/force interval to same-joint
velocity and actuator evidence. Because fixed-speed motor effort is piecewise affine in
joint effort with its only sign breakpoint at zero, endpoint-plus-zero evaluation is an
exact finite robust test for the declared actuator model. Real parameter containment,
calibration, feedback, safety, and execution remain independent.

ABI v212 is now sealed. Exact endpoint-plus-zero evaluation covers every ABI v211
effort value against signed transmission, efficiency, effort/speed limits, asymmetric
envelopes, quadrants, and temporal peak exposure. Five hundred generated intervals
agree with independent 10,001-point dense oracles. Windows 241/241, Linux 242/242,
installed ABI v212 consumers, and 211/211 public-header parity pass. Real parameter
containment, calibration, feedback, collision safety, hardware approval, and execution
remain independent.

# Round 551 selected: live state-and-parameter interval inverse dynamics

ABI v213 supplies state boxes, while ABI v211 supplies parameter/load boxes but holds
state exact. Round 551 preregisters ABI v214 to combine them in one outward-rounded
recursive Newton-Euler evaluation. Revolute transforms require certified sine/cosine
critical-point bounds, and interval velocity introduces bilinear Coriolis and
centrifugal terms. The result will be an inclusion enclosure, not a tight hull, real-
robot containment claim, calibrated controller proof, or execution authority.

ABI v214 is now sealed. It combines ABI v213 state boxes and ABI v211 parameter/load
boxes through outward-rounded trigonometric recursive Newton-Euler dynamics. Four
thousand physical oracle samples cover one-body, serial, branched, and mixed trees;
10,000 interval phase grids directly verify the exported trig enclosure. Windows
246/246, Linux 247/247, installed ABI v214 consumers, and 213/213 public-header parity
pass. Real-world box containment, calibration, actuator feasibility, feedback,
collision safety, hardware approval, and execution remain independent.

# Round 552 selected: live combined-interval actuator feasibility

ABI v212 evaluates an effort interval only at one exact velocity, while ABI v214 now
publishes effort bounds generated from uncertain state and parameters and ABI v213
retains the associated velocity bounds. Round 552 preregisters ABI v215 to evaluate
both intervals together. The actuator law is piecewise affine across effort/velocity
sign cells, and each validated envelope is nonincreasing with absolute speed, so the
Cartesian product of effort endpoints/zero and velocity endpoints/zero is a complete
finite candidate set. Outward ratio bounds and Cartesian correlation loss make the
result conservative; calibration, feedback, safety, and execution remain independent.

ABI v215 is now sealed. At most nine effort/velocity endpoint-plus-zero candidates per
joint cover every actuator sign cell, while outward arithmetic conservatively bounds
transmission, efficiency, envelope, and exposure ratios. Five hundred generated
rectangles agree with 33,024,500 independent dense oracle points and cover both effort
signs, zero crossings, torque, force, and multibody lineage. Windows 248/248, Linux
249/249, installed ABI v215 consumers, and 214/214 public-header parity pass. Reachable
correlation, real-world containment, calibration, feedback, safety, and execution
remain independent.

# Round 553 selected: live partitioned-state actuator feasibility

The ABI v215 post-seal audit finds that crossing the global effort and velocity
marginals can reject an action because of a pair produced by no common state. Round
553 therefore preregisters ABI v216 to partition the original position--velocity
domain, recompute the ABI v207 affine acceleration image in every cell, propagate the
full parameter/load box through interval recursive Newton--Euler dynamics, and test
only same-cell effort--velocity rectangles. The finite union remains conservative and
cover-complete while recovering some state-induced dependence. It is not an exact
reachable set, full correlation proof, real-world containment claim, safety result,
or execution authority.

ABI v216 is now sealed. Its deterministic nominal-star cover recomputes the exact
affine acceleration image, interval dynamics, and actuator bounds inside each state
cell while retaining the full parameter/load box. Five hundred generated revolute and
prismatic problems contain 17,000 direct physical samples, and a constructed case
removes an ABI v215 Cartesian false rejection. Windows 250/250, Linux 251/251,
focused ASan+UBSan 2/2, installed ABI v216 consumers, and 215/215 public-header parity
pass. Correlation within a cell, parameter dependence, real-world containment,
calibration, feedback, safety, and execution remain independent.

# Round 554 selected: live arbitrary-state-cell interval dynamics

The ABI v216 post-seal audit finds that every child must retain the original nominal
only because ABI v214 couples interval inclusion to nominal-effort reproduction. That
prevents repeated bisection away from the nominal hyperplane. Round 554 therefore
preregisters ABI v217 to evaluate any validated position--velocity subcell, recompute
its ABI v207 affine acceleration image, and run the same refactored interval dynamics
kernel with the complete parameter/load box without requiring nominal containment.
This enables later adaptive correlation refinement; it is not yet actuator
feasibility, a tight reachable set, real-world containment, safety, or execution.

ABI v217 is now sealed. It accepts cells excluding nominal position, velocity, or
both and evaluates them through the same private interval recursive Newton--Euler
kernel as ABI v214. One thousand generated non-nominal cells contain 17,000 direct
physical samples, including revolute, prismatic, serial, branched, and mixed cases.
Windows 252/252, Linux 253/253, focused ASan+UBSan 2/2, installed ABI v217 consumers,
and 216/216 public-header parity pass. Reachability, tightness, full correlation,
real-world containment, actuator feasibility, calibration, safety, and execution
remain independent.

# Round 555 selected: live adaptive-state-partition actuator feasibility

The ABI v217 post-seal audit shows that arbitrary repeated subcells are now possible,
but there is no cover-producing adaptive policy or same-leaf actuator aggregation.
Round 555 therefore preregisters ABI v218 to repeatedly bisect any leaf at a
representable midpoint, run ABI v217 per leaf, and apply a shared ABI v215 actuator
kernel only inside that leaf. It must preserve complete source coverage and update
exposure once over the union. The finite result remains conservative and is not exact
reachability, real-world containment, safety, or execution authority.

ABI v218 is now sealed. It repeatedly bisects arbitrary leaves at representable
midpoints, runs ABI v217 dynamics and the shared ABI v215 actuator kernel per leaf,
and aggregates exposure once over the complete cover. One thousand generated leaves
contain 5,000 independent dynamics-and-actuator samples, and a constructed case
improves only after splitting away from nominal. Windows 254/254, Linux 255/255,
focused ASan+UBSan 2/2, installed ABI v218 consumers, and 217/217 public-header parity
pass. Finite leaves remain conservative and do not establish exact reachability,
real-world containment, calibration, safety, or execution.

# Round 556 selected: live partition-refinement convergence audit

The ABI v218 post-seal audit finds that one finite budget gives no evidence about
stability across refinement budgets or whether a plateau is temporary. Round 556
therefore preregisters ABI v219 to join a nested sequence of ABI v218 certificates,
audit monotone worst bounds and verdict changes, and publish only a caller-declared
finite-tolerance stability witness. It must reject one-step plateaus as convergence
and must not claim an exact infinite-resolution reachable set.

ABI v219 is now sealed. It byte-replays every ABI v218 certificate, requires common
source and nested partition lineage, rejects material regressions, and reports only
terminal sustained finite-tolerance and verdict stability. A temporary plateau with a
later strict improvement, stable feasible/infeasible endpoints, fixed topology cases,
and twenty generated trajectories pass. Windows 256/256, Linux 257/257, focused
ASan+UBSan 2/2, installed ABI v219 consumers, and 218/218 header parity pass. Exact
convergence, real containment, safety, and execution remain independent.

# Round 557 selected: live limiting-witness-guided partition

The ABI v219 audit makes finite-budget plateaus visible but ABI v218 still spends
splits by global scaled width, even when a different leaf controls the worst actuator
bound. Round 557 preregisters ABI v220 to refine a currently limiting leaf first,
retain representable midpoint cover guarantees, and compare equal-budget behavior
honestly against ABI v218. This is a deterministic compute-allocation heuristic, not
proof of optimal partitioning, exact reachability, real-world safety, or execution.

ABI v220 is now sealed. It evaluates the current leaves before every split, targets a
leaf attaining the global actuator upper bound, retains the ABI v217/ABI v215 physical
path, and reports exact equal-budget comparison against ABI v218. The registered
plateau and all twenty generated comparisons are equal, so no superiority claim is
made. Windows 258/258, Linux 259/259, focused ASan+UBSan 2/2, installed ABI v220
consumers, and 219/219 header parity pass.

# Round 558 selected: live co-limiting-cohort partition

The ABI v220 post-seal audit shows that selecting one maximizer can leave another
co-limiting leaf untouched, preserving the global plateau. Round 558 preregisters ABI
v221 to identify the entire eight-ULP co-limiting cohort, split a deterministic prefix
under the remaining budget, and disclose incomplete cohort rounds. This remains a
finite heuristic comparison, not optimality, exact convergence, safety, or execution.

ABI v221 is now sealed. It freezes every leaf within eight ULP of the exact maximum,
splits a deterministic prefix under the remaining budget, and publishes unresolved
cohort members. The registered plateau is incomplete at three leaves and complete
with a strict reduction at four; twenty generated equal-budget comparisons remain
equal. Windows 260/260, Linux 261/261, focused ASan+UBSan 2/2, installed ABI v221
consumers, and 220/220 header parity pass.

# Round 559 selected: live split-bound-reduction lookahead

The ABI v221 post-seal audit shows that width, current-witness, and cohort membership
remain proxy policies; generated bounds are unchanged across all three. Round 559
preregisters ABI v222 to exhaustively evaluate every representable one-step midpoint
candidate, retain unchanged leaves in each counterfactual global maximum, and select
the greatest actual finite-step reduction. This is one-step finite optimality only,
not global multi-step optimality, exact convergence, safety, or execution.

ABI v222 is now sealed. It exhaustively evaluates every representable one-step
midpoint candidate, retains unchanged leaves in the counterfactual maximum, and
requires prediction/realization equality. The registered case reaches about 0.80 with
three leaves, below the prior four-leaf bound, then stops on a complete zero-reduction
step. Windows 262/262, Linux 263/263, focused ASan+UBSan 2/2, installed ABI v222
consumers, and 221/221 header parity pass.

# Round 560 selected: live depth-two split lookahead

ABI v222's zero-reduction stop is honest but myopic: a flat first split may enable a
profitable second split. Round 560 preregisters ABI v223 to exhaustively evaluate
ordered two-midpoint sequences only at a complete one-step plateau, require exact
intermediate/final reproduction, and stop on zero net two-step reduction. This does
not claim optimality beyond depth two, convergence, safety, or execution.

ABI v223 is now sealed. It triggers only at a complete ABI v222 plateau, enumerates
every ordered pair, and exactly reproduces intermediate and final bounds. The positive
oracle remains flat at `1.8757592375898804` after its first split and reaches
`1.8469999237768551` after the pair. Symmetric, fixed, and twenty unfiltered generated
systems preserve honest flat outcomes. Windows 264/264, Linux 265/265, focused
ASan+UBSan 2/2, installed ABI v223 consumers, and 222/222 header parity pass.

# Round 561 selected: live alternating depth-two refinement

ABI v223 applies at most one pair. Round 561 preregisters ABI v224 to resume complete
one-step search from that realized partition, invoke depth-two fallback only at later
complete one-step plateaus, and iterate under the declared leaf budget. A joint
one-step/depth-two plateau remains a bounded frontier, not convergence or safety.

ABI v224 is now sealed. It reconstructs ABI v223's realized partition, alternates
fresh exhaustive one-step search with triggered exhaustive ordered depth-two search,
and requires exact prediction/realization equality at every applied event. The
positive oracle applies a depth-two event and then an unlocked greedy event, reducing
the maximum ratio from `1.8469999237768551` to `1.8362151810969705`. Windows 266/266,
Linux 267/267, focused ASan+UBSan 2/2, installed ABI v224 consumers, and 223/223
public-header parity pass. The bounded joint plateau is not convergence or safety.

# Round 562 selected: live depth-three plateau escape

ABI v224 can certify exhaustion only across its registered one-step and ordered
depth-two searches. Round 562 preregisters ABI v225 to invoke exhaustive ordered
depth-three midpoint search solely at that joint plateau. A zero result remains a
depth-three bounded frontier, not arbitrary-horizon convergence.

ABI v225 is now sealed. It exhaustively enumerates ordered midpoint triples only at
an exact ABI v224 joint plateau. The positive 192-triple oracle reduces
`2.0773012124702852` to `2.0772816537965308`; the flat oracle exhausts 192 triples
without reduction. Windows 268/268, Linux 269/269, focused ASan+UBSan 2/2, installed
ABI v225 consumers, and 224/224 public-header parity pass.

# Round 563 selected: unified physical-world transition interface

Further fixed-depth search alone does not close the product-level world-model gap.
Round 563 preregisters ABI v226 to unite embodied state, persistent structured
environment state, typed action, predicted causal effects, alternative futures,
uncertainty, and analytic/learned provider implementations behind one non-visual
transition query. Prediction remains separate from planning and execution authority.

Progress accounting is now governed by `docs/40_research_to_product_progress.md`.
The sealed Round 562 baseline is 37.81% of the complete research-to-product system.
Every subsequent sealed round must update both that ledger and its machine-readable
JSON using fixed weights and direct evidence; additional code or tests alone do not
earn completion percentage.

# Round 564 selected: persistent multi-observation world memory

ABI v226 represents a complete world at one tick and predicts alternatives, but it
does not reconcile successive validated observations into one durable environment.
Round 564 therefore preregisters ABI v227 to join ABI v196 structured ingress with
ABI v226 entity/relation state under explicit association evidence, bounded occlusion,
hypothesis aging, declared retirement, relation endpoint integrity, and atomic conflict
refusal. This is structured persistent memory, not raw perception or learned identity
association.

ABI v227 is now sealed. Explicitly associated structured observations update a
canonical durable world across observation refresh, occlusion, hypothesis aging,
reacquisition, relation lifecycle, and retirement. Invalid or conflicting evidence
fails atomically. Windows 272/272, Linux 273/273, focused ASan+UBSan 2/2, installed
consumers on both platforms, and 226/226 public-header parity pass. Perception and
learned association remain outside the claim.

# Round 565 selected: memory-conditioned world-transition cycle

Round 565 preregisters ABI v228 to prove that the exact accepted ABI v227 memory
certificate anchors an ABI v226 action-conditioned transition. Forecast alternatives
remain hypotheses and cannot silently become durable observations; a later validated
observation is required to update memory. Planning, selection, control, safety, and
execution remain separate gates.

ABI v228 is now sealed. An accepted ABI v227 memory certificate can directly anchor
ABI v226 analytic, learned, or hybrid alternatives with exact byte lineage. Predicted
worlds remain hypotheses, the memory input remains immutable, and later observation
is required for durable update. Windows 274/274, Linux 275/275, focused sanitizer
2/2, installed consumers on both platforms, and 227/227 public-header parity pass.

# Round 566 selected: goal-conditioned finite minimax action proposal

Round 566 preregisters ABI v229 to add an explicit unit-bearing entity-position goal,
evaluate every alternative of every declared memory-rooted action, and propose the
unique minimum robust terminal-distance action. Exact ties abstain. This is finite-set
goal reasoning, not candidate completeness, long-horizon planning, safety, policy,
controller, or execution authority.

ABI v229 is now sealed. It reconstructs a weighted interval terminal-position loss
from every supplied ABI v228 future, computes each typed action's worst upper loss,
and embeds only a unique finite-set minimax action. Exact ties and missing targets
abstain. Windows 276/276, Linux 277/277, focused sanitizer 2/2, installed consumers
on both platforms, and 228/228 public-header parity pass.

# Round 567 selected: observed receding-horizon feedback

Round 567 preregisters ABI v230 to compare prior and later observed target state
around explicit measured/simulated/virtual action evidence, reconstruct interval goal
progress, and return reached/progress/no-progress/diverged replanning decisions.
Temporal association remains distinct from causal attribution and execution proof.

ABI v230 is now sealed. It binds prior/later durable observations around an explicit
reported action outcome, reconstructs interval goal progress, and returns reached,
progress, no-progress, divergence, or abstention decisions. Windows 278/278, Linux
279/279, focused sanitizer 2/2, installed consumers on both platforms, and 229/229
public-header parity pass. Physical execution and causality remain unproven.

# Round 568 selected: goal-directed velocity candidate generation

Round 568 preregisters ABI v231 to regenerate hold, signed-axis, and normalized
goal-direction velocity actions from the latest memory, goal, and explicit embodiment
axis IDs. The finite set is transparent and portable but not complete, feasible,
safe, selected, controlled, or executed.

ABI v231 is now sealed. It binds latest memory and goal to a deterministic set of
hold, signed-axis, and normalized goal-direction velocity actions with exact duplicate
removal. Windows 280/280, Linux 281/281, focused sanitizer 2/2, installed consumers
on both platforms, and 230/230 public-header parity pass. Completeness, feasibility,
safety, selection, control, and execution remain unproven.

# Round 550 selected: live inverse-dynamics state interval assembly

The ABI v212 post-seal audit finds that ABI v208 consumes certified position/velocity
intervals and an ABI v207 affine acceleration image but publishes only one nominal
dynamics state. Round 550 preregisters ABI v213 to preserve the exact affine images of
all three state quantities under the declared signed coordinate transforms and to
reproduce ABI v208 nominal state byte-for-byte. This is the necessary input boundary
for later state-uncertain recursive Newton-Euler propagation; it is not itself an
effort enclosure, calibrated robot truth, feedback proof, or execution authority.

ABI v213 is now sealed. It independently reproduces ABI v208 byte-for-byte and
publishes dynamics-coordinate position, velocity, and affine-acceleration interval
images for every active joint. One thousand generated boxes agree with exhaustive
corner oracles. Windows 243/243, Linux 244/244, installed ABI v213 consumers, and
212/212 public-header parity pass. Configuration-dependent interval transforms,
uncertain-state effort, real-state containment, calibration, safety, and execution
remain independent.
