# Round 140 Plan: Low-Friction Noninteraction Source Audit

Date: 2026-08-09  
Status: preregistered before implementation

## Question

Does the remaining cone-off/low-friction failure arise from an incorrect
geometric no-interaction mean, from missing low-friction contact support, or
from both?

## New source evidence

- Acquire fresh source-only simulator rows at friction `{0.15, 0.25}` across all
  six solver settings, twelve geometries, two reflected signs, and fifteen
  programs.
- Preserve the Round 135-139 population as immutable evidence. Do not relabel
  previously opened friction `0.20` transfer outcomes as training data.
- Materialize the new rows with generator, configuration, and artifact hashes.
- Execute no controller and fit no new outcome or uncertainty model in this
  diagnostic round.

## Pre-execution partition

Compute a reflection-invariant conservative reachability certificate from
initial gap, pusher/object radii, planned longitudinal action displacement, and
fixed duration. Partition cases into certified noninteraction, possible
contact, and indeterminate. The certificate may not read realized contact,
impulse, solver identity, or target state.

After freezing that partition, reveal telemetry and report:

- certificate precision/recall against realized contact;
- point impulse bias and interval miss rate in certified noninteraction cases;
- residual and interval coverage by friction, solver formulation, contact
  partition, program, and support distance;
- whether target impulse is exactly zero whenever noninteraction is certified;
- reflection, initialization, order, and fresh-process reproducibility.

## Frozen diagnostic gates

- `100%` certificate precision for noninteraction (false certification is
  forbidden; abstaining as indeterminate is allowed);
- exact zero target impulse in every certified noninteraction row;
- exact reflection of certificate decisions and point inputs;
- complete factorial population and effective initialization acknowledgements;
- immutable lineage and independent-process reproduction;
- zero training, transfer selection, goal, and controller reads.

If certified noninteraction contains systematic positive point impulse, the
next intervention must compose the existing geometric no-interaction physical
invariant into the mean before recalibrating uncertainty. If failures remain
inside possible-contact rows, the next training round must add the new
low-friction source evidence while sealing newly generated interpolation
frictions not used in model selection.

