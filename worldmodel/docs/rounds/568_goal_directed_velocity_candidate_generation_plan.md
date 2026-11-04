# Round 568 goal-directed velocity candidate generation: plan

Status: preregistered  
Target ABI: v231

## Product gap

ABI v230 can request replanning, but ABI v229 still requires callers to supply every
candidate action manually. A reusable robot product needs deterministic candidate
regeneration from the latest memory, goal, embodiment/action-space identity, and
declared action channels.

## Candidate set

For one to three active Cartesian goal components and declared speed \(v>0\), ABI
v231 generates at most eight velocity actions:

1. an optional zero-velocity hold action;
2. negative and positive speed along each active axis; and
3. one normalized goal-directed velocity
   \(u=v(g-x)/\lVert g-x\rVert_2\), when nonzero and not already present.

Every action contains all active channels; inactive components are absent. Duplicate
vectors are removed exactly. The small set is intended as a transparent reference
candidate generator and not as a complete control discretization.

## Required invariants

- The exact accepted ABI v227 memory certificate and ABI v229 goal are bound.
- The target entity exists in the current memory and uses the goal frame.
- Axis IDs are nonzero, unique, and explicitly mapped to active Cartesian components.
- Generated values are finite, use metres per second, respect the declared speed,
  and span the declared future tick interval.
- Action and candidate identities are deterministic and unique.
- Generation performs no prediction, ranking, selection, safety filtering, control,
  or execution.
- Repetition is byte-identical and invalid input or aliasing fails atomically.

## Falsification scenarios

- A 3D goal delta `(1,2,2)` at speed 3 m/s produces goal-directed `(1,2,2)` m/s
  plus hold and six axis probes.
- A one-dimensional at-goal state omits the zero goal-direction duplicate.
- Duplicate/zero axis IDs, invalid speed/horizon, stale identities, missing targets,
  and output aliasing are rejected without partial publication.

## Explicit non-claims

The generated finite set is not complete, adaptive, dynamically feasible,
collision-free, safe, globally optimal, a learned policy, a controller command,
hardware-approved, deployed, runtime-active, or execution-authorized.

