# Round 570 kinematic self-motion provider: plan

Status: preregistered  
Target ABI: v232

## Product gap

The unified analytic constant-velocity reference propagates velocities already in
state; it does not apply a newly proposed action. The kinematic-push reference applies
an action to a different target entity and requires actor and target to differ.
Neither contract truthfully represents a robot moving its own body toward a reach
goal. A reach benchmark must not disguise self-motion as object pushing.

## Contract

ABI v232 converts one accepted ABI v227 observation-backed memory certificate, one
typed commanded Cartesian velocity action, exact ABI v128 timing, and one explicit
actor entity ID into a single-alternative ABI v226 analytic provider result. For each
commanded component (i):

\[
v_i^+ = u_i, \qquad p_i^+ = p_i + u_i\Delta t.
\]

Only the declared actor changes. Other entities and relations persist unchanged.
The result remains a prediction hypothesis and is intended to enter ABI v228 through
its external-provider path; it is never committed directly to memory.

## Required invariants

- Memory, action, and timing are bound by exact content identities.
- Actor exists, is active, and uses the world's canonical frame.
- One to three strictly ordered action axes use metres per second.
- Action and timing intervals match the memory observation tick and each other.
- Duration is finite and positive.
- Actor position and velocity intervals are updated componentwise; all non-actor
  entity bytes remain unchanged except explicit persisted/index bookkeeping already
  required by a predicted world.
- One resolved moved-effect receipt exists per commanded component.
- The input memory is immutable, repetition is byte-identical, and invalid input or
  output aliasing fails without partial publication.

## Falsification scenarios

- A robot at `(1,2,3)` with velocity action `(2,-1,0.5)` for two seconds reaches
  `(5,0,4)` and records three actor-only moved effects.
- A second object remains position- and velocity-identical.
- Negative velocity is handled algebraically rather than clamped.
- Missing/duplicate actor, wrong units, stale identities, mismatched intervals,
  zero duration, authority-contaminated memory, and aliasing are refused atomically.
- The generated provider result must be accepted by ABI v228 external composition and
  remain a hypothesis rather than a memory update.

## Explicit non-claims

This kinematic reference does not prove dynamic feasibility, joint reachability,
inverse kinematics, collision freedom, contact behavior, controller stability,
tracking accuracy, safety, hardware execution, learned reasoning, or task success.

