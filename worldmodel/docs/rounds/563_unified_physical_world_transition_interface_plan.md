# Round 563 unified physical-world transition interface: preregistered plan

Status: preregistered  
Proposed ABI: v226

## Objective

Consolidate the existing robot-state, environment-observation, typed-action,
physics-transition, causal-alternative, uncertainty, and provider-plugin boundaries
into one model-facing transition query. The interface must express

\[
P(X_{t+\Delta}, E_{t+\Delta}, C_{t:t+\Delta}\mid X_t,E_t,A_t,\Delta),
\]

without requiring image, video, or 3D generation. Here `X` is embodied robot state,
`E` is persistent environment state, `A` is a typed embodiment action, and `C` is a
set of causal events/effects.

## Required gates

1. Define versioned, unit-bearing robot, environment-entity, relation, action,
   horizon, prediction, causal-effect, and uncertainty records.
2. Represent persistent identities, pose/twist, geometry class, physical-property
   intervals, support/contact/containment relations, observability, timestamps, and
   confidence without embedding pixels or generated visuals.
3. Accept externally produced perception state; never claim the transition core
   performed perception merely because it consumed structured observations.
4. Bind every state/action record to model, embodiment, action-space, clock, frame,
   and provenance identities.
5. Support multiple causally distinct next-state alternatives with normalized
   probability intervals and explicit epistemic/aleatoric uncertainty.
6. Carry forward unchanged entities and relations; distinguish persistence,
   creation, deletion, occlusion, contact change, and motion.
7. Provide a portable provider hook so analytic physics, a trained model, or a
   hybrid residual model can implement the same query without ABI changes.
8. Include a deterministic analytic reference provider and fixtures for free motion,
   support persistence, push/contact change, and an explicitly unresolved outcome.
9. Keep planning, policy choice, control authorization, collision certification,
   hardware approval, deployment, and execution outside this prediction interface.
10. Pass malformed, stale-lineage, unit/frame mismatch, capacity, deterministic,
    atomic, recursive-alias, Windows, Linux, sanitizer, installed-SDK, metadata, and
    public-header parity gates.

## Claim boundary

Passing will establish a unified portable transition-model contract and deterministic
analytic reference implementation. It will not establish learned generalization,
perception, calibrated real-world probabilities, complete environment understanding,
safe planning, or robot execution.
