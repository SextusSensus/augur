# Round 572 memory/candidate obstacle admissibility: plan

Status: preregistered  
Target ABI: v233

## Product gap

The SDK already contains a swept action/ellipsoid obstacle filter, but ABI v227
persistent entities and ABI v231 typed velocity candidates cannot enter it directly.
Goal-distance minimax must not rank collision-blocked actions as though they were
admissible. This round adds the missing evidence-bound adapter without inventing a
second collision algorithm.

## Contract

ABI v233 consumes the exact accepted memory certificate, exact ABI v231 candidate
certificate, an actor entity, an ordered set of obstacle entity IDs, and a declared
filter specification. For each candidate it constructs the actor centre segment

\[
p_1 = p_0 + u\Delta t
\]

and maps each declared obstacle's exact centre and half-extents to an axis-aligned
ellipsoid belief. It calls the existing `wm_filter_actions` kernel, retains safe
actions in canonical candidate order, and publishes one receipt per input action.

## Supported reference domain

- one to three Cartesian velocity components with explicit component mapping;
- exact actor position and exact candidate velocities;
- active, stationary, axis-aligned box or sphere obstacles;
- exact positive obstacle half-extents;
- declared nonnegative robot radius, safety margin, and strict-clearance epsilon;
- one finite positive horizon duration.

Anything outside this domain fails closed instead of being approximated silently.

## Required invariants

- Exact memory, candidate, and specification identities are bound.
- Actor/obstacle IDs exist exactly once, are distinct, active, and share the canonical
  frame.
- Candidate memory lineage, actor, tick interval, axis IDs, and units match.
- Every input candidate receives a safe/blocked receipt with minimum margin and
  blocker identity; output actions are byte-exact copies of safe input actions.
- At least one admissible action is required; otherwise the certificate completes
  with an explicit empty admissible set rather than selecting an unsafe action.
- The contract filters only. It performs no prediction, goal ranking, selection,
  control, execution, or safety authorization.
- Repetition is byte-identical; input mutation, invalid geometry, and aliasing fail
  atomically.

## Falsification scenarios

- From `(0,0,0)`, a direct `+x` segment through an obstacle is blocked while hold,
  `-x`, and a lateral `+y` segment remain admissible.
- Exact nominal tangency is blocked when the declared strict-clearance epsilon is
  positive; zero epsilon preserves the underlying kernel's nonpenetration semantics.
- Moving, rotated, uncertain, missing, duplicate, or actor-equal obstacles fail.
- Stale identities, wrong units/component maps/ticks, and output aliasing fail.
- The input memory and candidate certificates remain byte-identical.

## Explicit non-claims

Passing ABI v233 does not prove global path existence, future obstacle behavior,
dynamic feasibility, articulated-body clearance, self-collision freedom, controller
tracking, safety certification, hardware execution, or task success.
