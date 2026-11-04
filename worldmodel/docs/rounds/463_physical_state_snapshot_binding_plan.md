# Round 463 preregistration: physical-state snapshot binding

## Objective

Bind a current ABI v126 proposal to a content-addressed, nonvisual physical-state
snapshot representing the robot and environment through typed scalar channels. Each
channel will identify an entity, physical quantity, unit, nominal value, and uncertainty
interval. This begins replacing an opaque live-state identifier with inspectable joint,
object, and contact state evidence usable by real robots and virtual experiences.

## Preregistered gates

1. independently validate and content-bind ABI v126 and the physical-state snapshot;
2. require matching live-state identifier, embodiment, action space, clock domain, and
   current observation tick;
3. require a nonempty canonically ordered set of unique `(entity, quantity, component)`
   channels with explicit units and finite values;
4. require every nominal value to lie inside its declared uncertainty interval;
5. preserve robot-joint, object-pose/twist, and contact quantities without assuming a
   visual or video representation;
6. propagate expired or upstream-abstained state without action values and never
   promote it from snapshot evidence;
7. reject stale/crossed identities, duplicate or unordered channels, incompatible
   dimensions, nonfinite or inverted intervals, hidden tails, reserved fields, and
   aliases atomically;
8. expose deterministic C17 ABI v127 without claiming sensor calibration, state
   estimator correctness, environmental completeness, causality, safety, hardware
   approval, or execution.

## Claim boundary

Passing will prove that a fresh proposal and a structured physical snapshot share a
declared state lineage. It will not prove that snapshot values are true, complete, or
sufficient for safe control.
