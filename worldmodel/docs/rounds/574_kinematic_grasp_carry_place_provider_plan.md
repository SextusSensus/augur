# Round 574 kinematic grasp/carry/place provider: plan

Status: preregistered  
Target ABI: v235

## Product gap

The unified world state can represent support, contact, and attachment, and the
embodiment manifest can declare gripper actions. No public model currently gives a
gripper-close command physical transition semantics, transports an attached object
with its carrier, or converts attachment back to observed support at placement.
Moving an object beside the robot without an attachment relation would not be a
grasp model.

## Exact reference domain

ABI v235 is an analytic, proposal-only provider for one robot, one rigid object, a
source surface, and a target surface in an exact canonical frame. It supports three
explicit operations:

1. **Close/grasp:** require exact robot/object positions within the declared grasp
   distance, an active exact source-support relation, no active attachment, and an
   exact dimensionless close command. Publish removal of source support and creation
   of an object-to-robot attachment.
2. **Carry:** require exactly one active object-to-robot attachment and exact
   metre-per-second translation channels. Move robot and object by the same declared
   displacement while preserving their relative transform and attachment.
3. **Open/place:** require the attachment, exact object/robot proximity to the
   declared placement point, and an exact dimensionless open command. Publish
   removal of attachment and creation of exact target support without moving either
   entity during the release operation.

Every successful operation returns one ABI v226 analytic external-provider result
with exact probability one, exact zero uncertainty, causal effects for every changed
entity/relation, and an immutable input world/action/timing binding.

## Preregistered acceptance gates

- Close creates exactly one attachment and deactivates source support.
- Carry translates robot and object equally and preserves attachment and relative
  pose exactly.
- Open at the placement point deactivates attachment and creates target support.
- The sequence composes through ABI v228 memory-conditioned transition without
  committing its prediction to persistent memory.
- Open away from target, close outside grasp distance, carry without attachment,
  wrong action units/axis identities, stale lineage, duplicate/malformed relations,
  moving entities during release, and output aliasing fail atomically.
- Input world, action, timing, and specification remain byte-identical; repeated
  operations are byte-identical.
- Strict Windows/Linux, ASan+UBSan, installed-SDK, and full regression gates pass.

## Explicit non-claims

This exact kinematic relation-state provider does not prove force closure, frictional
grasp stability, finger/object geometry, inverse kinematics, collision freedom,
dynamic feasibility, controller tracking, safe release, perception, hardware
execution, task completion, learned competence, or generalization. Round 574 earns
no grasp/place benchmark credit; that requires a later observation-backed closed
loop using these transitions.
