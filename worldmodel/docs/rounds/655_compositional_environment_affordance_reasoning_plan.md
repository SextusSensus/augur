# Round 655 — Compositional Environment Affordance Reasoning

Status: sealed on 2026-08-21.

Final result: Gates 1–10 pass 160/160 frozen checks in registered tests #561–570.

## Purpose

Round 634 already converts structured robot, external-perception, simulator, and
virtual-experience observations into persistent uncertainty-bearing environment
state. Round 654 already turns one bounded continuous physical state into a fresh,
proposal-only embodied decision. What remains disconnected is explicit scene-level
environment understanding: objects, surfaces, obstacles, articulated fixtures, other
agents, spatial/contact relations, occlusion, and the physical affordances those facts
permit or forbid.

Round 655 joins those sealed boundaries without requiring images or video. It accepts
sensor-agnostic structured state, constructs a persistent typed uncertain scene graph,
derives affordances only from explicit geometry, dynamics, contact, capability, and
causal evidence, predicts joint scene consequences for candidate actions, and emits
only a revalidated proposal or abstention.

## Frozen gates

1. Scene, relation, affordance, action, evidence, and claim-boundary contract.
2. Persistent structured-observation scene graph with uncertainty and missingness.
3. Physics-grounded support, containment, blocking, reachability, and contact relations.
4. Capability-conditioned push, grasp, place, traverse, and open affordance certificates.
5. Matched scene interventions and causal affordance-effect attribution.
6. Joint multi-entity continuous reachable-scene construction.
7. Universal collision, support, stability, contact, and capability constraints.
8. Goal-, risk-, uncertainty-, and information-aware robust scene action selection.
9. Fresh-observation dynamic zero-code environment-reasoning provider.
10. Clean packaging, installed parity, predecessor preservation, and regression seal.

Every gate must pass 16 frozen checks. An affordance is a conditional physical claim,
not an object label. It must name the acting body, target, action family, required
capability, reference frame, validity state, uncertainty, causal evidence, predicted
consequence, and failure reason. Unknown geometry, unresolved identity, missing
capability, stale observation, incomplete reachable scene, constraint failure,
insufficient robust margin, or exhausted resources must abstain.

This round does not process raw modalities, learn recognition, claim empirical sensor
calibration, train model weights, dispatch hardware, approve safety, deploy a model,
or authorize physical execution. Overall completion remains 94.40% until evidence
crosses one of those still-open product boundaries.

## Gate 1 result

Gate 1 binds the exact Round 634 structured-environment seal and Round 654 embodied-
decision seal. It freezes six entity types, eight physical/epistemic relations, five
embodied affordance families, twelve required grounding fields per affordance, and
twenty family-specific physical evidence requirements.

Push requires contact geometry, resistance, force capability, and free-motion or
blocking evidence. Grasp requires reachable geometry, closure or attachment, payload
capability, and collision clearance. Place requires support geometry, stability,
release clearance, and post-release contact. Traverse requires swept clearance,
support or free space, kinematic capability, and moving-obstacle uncertainty. Open
requires articulation, limits, handle/contact geometry, and effort capability.

The contract freezes complete matched-scene consequences, universal constraint
verdicts, a 0.01 robust margin, fresh state, and eight mandatory abstention reasons.
It performs no scene construction, affordance inference, reachability, selection, or
proposal emission. Source and clean-installed module, CLI, and contract are byte-
identical; installed execution reproduces the receipt. All 16 checks and registered
test #561 pass. Receipt:
`98c8e10507494d3298a0774e172feb3da07238c8c904f3593c6bd0a35aca6f40`.
Evidence identity:
`4a1822672185738ad8dc219a73cfb5172bca18f224071542580856e7b2283900`.

No product score is awarded for contract materialization. Overall remains 94.40%.

## Gate 2 result

Gate 2 atomically reconciles a structured sequence-200 scene into sequence 201. The
persistent graph contains exactly one robot body, rigid object, support surface,
obstacle, articulated fixture, and agent. Five entities bind fresh provider,
observation, calibration, frame, and time provenance. The explicitly occluded agent
is not relabeled as observed: bounded constant-velocity propagation over 20 ms expands
its position and velocity intervals under a 1 m/s² acceleration set.

Stable entity IDs, types, geometry, physical properties, robot capability, and all
six continuity edges are preserved. An explicit deletion control carries no pose or
physical state. Source enumeration order preserves the canonical scene identity.
All 240 possible ordered entity/relation slots are represented as candidates but
remain uncertified until Gate 3 applies physical relation mathematics.

Sequence, missingness, duplicate identity, type/property substitution, uncertainty,
orientation, provenance, raw-field, atomicity, motion-model, and claim attacks fail
closed. Source and clean-installed module, CLI, policy, and observation bytes match;
installed execution reproduces the receipt. All 16 checks and registered test #562
pass. Receipt: `a727fa3f9abf3d7c095d13f4659fbb754fd6317cf972ba62c8a75df9bf52142b`.
Evidence identity:
`138da9e09315b874a03a8dc5fbb410d37b31512bd6409a230cf2c7409e2129b3`.

This constructs structured persistent state only. It does not certify relations,
infer affordances, select actions, or emit proposals. Overall remains 94.40%.

## Gate 3 result

Gate 3 converts eight preregistered relation queries into interval-valued physical
certificates. It certifies support and contact between the table and cube from the
uncertain cube-bottom/table-top surface gap, projected stability margins, relative
normal velocity, and a 11.760–11.784 N gravity-load interval. The table does not
contain the cube because the cube extends 0.1 m above the table's outer volume.

All 64 robot/person uncertainty-corner rays intersect the barrier's inner AABB, so
blocking and occlusion are robustly true. Every robot/cube endpoint distance remains
within the capability-bound 0.8 m reach radius. Positive AABB separation plus no
attachment receipt certifies nonattachment. Removing the certified support changes
the cube's vertical acceleration from exactly zero to [-9.82, -9.80] m/s², providing
the explicit counterfactual witness for dependency.

The first execution left support, contact, and dependency unresolved because the
implementation compared complete object AABBs rather than the two uncertain contact
surfaces. The surface-interval calculation was corrected without weakening the frozen
policy; the independent harness recomputes the gap and all ray/distance witnesses.
Stale geometry, lineage, completeness, authority, and policy attacks fail closed.

Six relations are certified true, two certified false, and none unresolved. Source
and installed CLI/policy bytes match, and installed execution reproduces the source
receipt. All 16 checks and registered test #563 pass. Receipt:
`1bfbbda377cfab73c7a1e486a4b10ed9c83b0fdc764ca8219f59ef29676bf80f`.
Evidence identity:
`6efdbb8623a8f7f8d94acda3a998d5666f6f01ed29356fe5972aeb9b2d19e50d`.

These are bounded relation certificates, not affordances or actions. No training,
hardware dispatch, safety approval, deployment, or physical authority is claimed.
Overall remains 94.40%.

## Gate 4 result

Gate 4 evaluates exactly one candidate in each frozen affordance family. Every result
contains all twelve grounding fields and its four family-specific physics items, for
twenty explicit evidence entries total. All certificates bind the sequence-201 scene,
the `robot-cap-655` capability receipt, closed uncertainty intervals, causal relation
identities, a predicted consequence, a constraint verdict, validity, and failure.

Push is valid: its worst-case Coulomb resistance is 5.892 N versus 30 N available,
and the prospective +y motion retains at least 0.248 m of table clearance. Grasp is
valid: the 0.1 m cube fits the 0.12 m aperture, its 1.2 kg mass is below the 2 kg
payload limit, reach is certified, and obstacle clearance is positive. Place is valid
at the candidate pose: the prospective contact gap is [-0.001, 0.001] m, all four
projected support margins are positive, and release clearance is 0.189 m.

Traverse is physically invalid rather than unknown: all 64 uncertain robot/person
paths intersect the obstacle AABB after inflation by the robot body's 0.25 m swept
half-width. Open is also invalid: the door articulation and torque interval are
supported, but the complete handle-distance interval exceeds the 0.8 m manipulation
reach. Thus an object type alone never creates an affordance.

Relation, scene, capability, completeness, authority, and policy attacks fail closed.
Source and installed module, CLI, and policy are byte-identical; installed execution
reproduces the receipt. All 16 checks and registered test #564 pass. Receipt:
`4c79e6d5084ee3c30a47518e252ba4b9921ba948f590d1ab68453d6a8aa633c1`.
Evidence identity:
`1392369a1ada5a24a40034eae1c54cda1fe4c3a5e56148e0b3680c84b058d7b3`.

Affordance inference is complete only for this bounded scene. No matched intervention,
joint reachable scene, action selection, proposal, training, hardware dispatch,
safety approval, deployment, or physical authority is claimed. Overall remains
94.40%.

## Gate 5 result

Gate 5 constructs three matched structural-intervention pairs and two refusal controls.
Every active/control pair binds the same sequence-201 scene identity, uncertainty
model, six-entity consequence set, horizon, and conditional context. The named
intervention variable is the only exogenous difference.

For push, shared propagated state cancels and the cube's paired y-coordinate effect is
strictly positive at [0.08, 0.10] m; every other coordinate, entity, velocity, and
relation remains identical. For grasp, closed versus open gripper state creates only
the cube-to-robot attachment relation. For place, both branches share the Gate 4
placement pose and carried-object context. Both geometrically contact the table;
release removes attachment and creates load-bearing support, while retention preserves
attachment without support loading.

Traverse and open are invalid Gate 4 affordances, so Gate 5 refuses both interventions,
executes no branch, and claims no effect. This is essential: a world model must not
manufacture counterfactual consequences for actions already proved inadmissible.

Validity, sequence, completeness, authority, matching, and population-causality claim
attacks fail closed. Source and installed module, CLI, and policy are byte-identical;
installed execution reproduces the receipt. All 16 checks and registered test #565
pass. Receipt:
`0d7c95b15efd5fc3bc9d8b6e12ff32d9032768c05fad3dfd504c2637879401c9`.
Evidence identity:
`c8d6621f914059309c04f550988fdcb7351823b9d71e7c752553038c257b99a1`.

The result is matched repository-fixture causal attribution, not population causality,
joint reachable-scene construction, action selection, training, physical execution,
hardware dispatch, safety approval, or deployment. Overall remains 94.40%.

## Gate 6 result

Gate 6 converts the three valid matched interventions into joint hybrid reachable
scenes. Each action contains all six entities at times 0, 0.05, 0.10, 0.15, and
0.20 seconds, plus four adjacent closed tube hulls. The complete set therefore has
three scenes, fifteen slices, ninety entity states, twelve tubes, and two hybrid
events under frozen resource limits.

Push uses one shared displacement latent across time and a linear ramp, preserving
cross-time dependence rather than treating each slice independently. Grasp explicitly
switches from pre-event to attached at 0.10 s; after attachment, cube velocity equals
robot velocity and the event-relative pose interval persists. Place shares the Gate 4
conditional placement pose, switches from attached to supported/contact at 0.10 s,
and maintains zero cube velocity.

The occluded person is not reduced to constant velocity. Its retained 1 m/s²
acceleration bound expands the 0.20 s position and velocity intervals in every scene.
All twelve tubes cover both adjacent slices; every interval is finite and ordered.
Traverse and open remain invalid and receive no reachable scene.

Eligibility, sequence, completeness, resources, authority, soundness, and claim attacks
fail closed. Source and installed module, CLI, and policy are byte-identical; installed
execution reproduces the receipt. All 16 checks and registered test #566 pass. Receipt:
`04d24c82ee51363e3efa354de905f930568576f551cf1c6211d4b5d7896ba976`.
Evidence identity:
`4f2bdbebd27f27c84efcc124652f5c0fb251b38b601f851fcf84fef427d84c80`.

This remains bounded repository-fixture reachability, not arbitrary-world prediction,
constraint approval, action selection, training, hardware dispatch, safety approval,
deployment, or physical execution. Overall remains 94.40%.

## Gate 7 result

Gate 7 evaluates collision, support, stability, contact, and capability constraints on
all fifteen slices and all twelve continuous tube hulls. Each of the twenty-seven
domains receives all five family verdicts, producing 135/135 passes with zero failures
or unresolved results. Collision evaluation expands to six explicitly forbidden
robot/object/environment pairs per domain, for 162 strict positive-clearance checks.

Support uses the uncertain cube-bottom/table-top surface gap rather than whole object
bounds. Stability requires nonnegative projected margins. Contact requires the surface
gap to overlap the frozen ±2 mm tolerance and projected overlap to remain nonnegative.
Capability checks independently bind force, resistance, and clearance for push;
aperture, payload, and clearance for grasp; and prospective support and release
clearance for place. The hybrid release tube passes support, stability, and contact
simultaneously.

The policy explicitly discloses allowed structural overlap pairs separately from the
forbidden collision matrix. Domain, capability, scene, collision, tolerance, count,
authority, and claim attacks fail closed. Source and installed module, CLI, and policy
are byte-identical; installed execution reproduces the receipt. All 16 checks and
registered test #567 pass. Receipt:
`9bc585e203a9b03c5ac9a0b4997e9e4a81e75efb74e14897cbbc3889d9bb8414`.
Evidence identity:
`b753afb9d9297eb15392931e4bc930315a498ab8569a6e1be4f55f50ee94da38`.

These are bounded internal constraint verdicts, not independent safety approval,
action selection, training, hardware dispatch, deployment, or physical authority.
Overall remains 94.40%.

## Gate 8 result

Gate 8 first applies context eligibility, then robust minimax scoring. Push and grasp
share the current unattached sequence-201 scene and enter the ranking. Place remains a
valid conditional affordance but requires the carried-object context, so it is not
misrepresented as immediately executable. Traverse and open remain constraint-invalid.

The frozen objective weights goal loss at 0.55, risk at 0.20, terminal joint
uncertainty at 0.15, and information deficit at 0.10. Risk is bounded from the minimum
clearance across every universal domain. Uncertainty is bounded from the terminal sum
of all entity position widths. Information deficit reaches zero only when the matched
causal effect is robustly observable.

Grasp produces score interval [0, 0.103229411764706]; push produces
[0.55, 0.656229411764706]. Grasp's worst case is below push's best case by
0.446770588235294, exceeding the frozen 0.01 dominance requirement. Grasp is selected
and push is runner-up. A tie, overlap, or insufficient margin would abstain.

Constraint, reachability, context, effect, weight, margin, authority, and claim attacks
fail closed. Source and installed module, CLI, and policy are byte-identical; installed
execution reproduces the receipt. All 16 checks and registered test #568 pass. Receipt:
`6e888f50aac97dd7a0e086b0d592647ab8d4d1249cc54c95095091c1d0a2f65c`.
Evidence identity:
`e6132d7685937f0b4970a3acecf8b73761106daa783f816f8bb1e2b918a7b60a`.

This is advisory selection only. It emits no proposal, grants no independent safety
approval, performs no training or hardware dispatch, and authorizes no deployment or
physical execution. Overall remains 94.40%.

## Gate 9 result

Gate 9 accepts a fresh structured sequence-202 observation in which the cube is
explicitly deleted. It does not reuse Gate 8's grasp selection. The provider rebuilds
the scene with five active entities and one deletion, enumerates 160 ordered relation
candidate slots, recomputes all 64 blocking/occlusion rays, and recomputes the
door-handle reach relation as false.

No action remains eligible: push, grasp, and place lack the deleted target; traverse
remains blocked; and open remains out of reach. The provider therefore invalidates the
stale grasp selection and abstains with `unknown_geometry`, emitting no proposal. A
matched changed-person-position control changes the blocking relation to unresolved
and the traverse disposition to `goal_ineligible`, proving that the result is freshly
derived rather than copied from the prior scene.

Freshness, deletion, scene completeness, dynamic relation recomputation, affordance
recomputation, stale-selection, abstention, authority, and claim attacks fail closed.
Source and installed module, CLI, policy, and request bytes match; installed execution
reproduces the source receipt. All 16 checks and registered test #569 pass. Receipt:
`14a3f93fef622de7f2096a1217ee65038779e88cdb539ab2324c42293e94c13f`.
Evidence identity:
`a8c569cab2a0771823026405a1a5a7d711851153d71cf843759121c095df7722`.

This is a structured, nonvisual, repository-fixture provider. It performs no raw
perception, training, hardware dispatch, independent safety approval, deployment, or
physical execution. Overall remains 94.40%.

## Gate 10 result

Gate 10 seals the complete bounded Round 655 chain. All nine scientific harnesses
replay 144/144 checks without changing their evidence identities. Nine Python modules,
nine zero-code CLIs, nine frozen templates, and the dynamic sequence-202 request are
byte-exact in the clean install. The installed functional digest equals the source
digest: `3cd91424bcff4fad206287ab41028d591ee5b9d866a1fc3477b90655ea333692`.

Strict Python compilation and warning-as-error native builds pass. The exact Round 654
seal `2bd8ce3cf469fed1b40060405e9f6078463f62cdf216fb86de055552cca94ecf`
remains self-valid and immutable. The complete pre-seal regression passes 569/569
registered tests with zero failures, errors, or skips. The installed dynamic journey
reproduces Gate 9's receipt, explicit cube deletion, fresh recomputation, stale-grasp
invalidation, `unknown_geometry` abstention, and no-proposal truth boundary.

All 16 seal checks and registered test #570 pass. Seal identity:
`c1e894393575810bcfccded76fdfe1b7eb4271fdc678ebd25ff44b8a6f04d087`.

Round 655 is therefore sealed at 10/10 gates and 160/160 checks for its declared
bounded repository-fixture scope. It does not establish authentic training, external
evaluation, arbitrary-environment generalization, hardware safety, deployment, or
physical execution authority. Overall remains 94.40%.
