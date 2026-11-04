# Round 616 plan: action-conditioned coupled scene transition

Status: active; preregistered before implementation  
Target ABI: v261

## Objective

Make represented world futures depend on the robot action itself. ABI v258 modes and
ABI v259 joint scenes currently describe exogenous object motion; ABI v260 can choose
among actions robustly, but it does not yet predict how a robot's contact changes an
object. This round introduces a bounded coupled transition for deliberate physical
interaction without visuals, intent inference, or learned weights.

## Preregistered physical model

For a declared robot action trajectory and a scene object, first prove whether swept
geometry reaches contact. At a contact witness, resolve a bounded normal impulse
\(\lambda_n\) under declared mass, restitution, friction, and uncertainty intervals,
then propagate both robot and object state:

\[
v_r^+ = v_r^- - M_r^{-1}J_r^T\lambda,\qquad
v_o^+ = v_o^- + M_o^{-1}J_o^T\lambda.
\]

No-contact alternatives preserve the exogenous transition. Unresolved contact,
unknown inertial parameters, inconsistent geometry, or non-unique unsupported
impulses remain explicit alternatives or fail closed; they may not be converted into
a convenient deterministic push.

## Gates

1. At least three distinct robot actions—avoid, contact/push, and stop—produce
   demonstrably different next-world alternatives from the same initial scene.
2. No-contact leaves object momentum unchanged within declared uncertainty; contact
   changes both robot and object momentum with equal-and-opposite impulse accounting.
3. Kinetic energy obeys the declared restitution/friction bounds; the model cannot
   create unsupported energy.
4. The complete action-conditioned alternatives feed ABI v259/v260 so minimax choice
   is based on causal consequences of each action, not only exogenous obstacle motion.
5. Time translation, rigid-frame transformation, entity/contact ordering, and
   increased-uncertainty monotonicity hold.
6. Missing mass/inertia, invalid normals, inconsistent units/frames/times, stale
   lineage, duplicate contacts, NaNs, overflow, tampering, and aliases fail atomically.
7. Strict build, installed exported-symbol C consumer, metadata, header parity,
   predecessor chain, and full regression suite pass.

## Claim boundary

This round will establish an analytical bounded contact-conditioned transition for
declared rigid bodies. It will not establish learned interaction dynamics, deformable
contact, articulated human response, intent, calibrated probabilities, universal
physics, safety certification, real-time control, hardware validation, controller
authority, or execution.
