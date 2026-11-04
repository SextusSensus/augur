# Round 153: Out-of-Envelope Physical Data Policy

Date: 2026-08-10  
Decision: accepted, 8/8 gates  
Training calls: 0

## Question

Should physically valid simulator transitions be removed when the realized
object outcome exceeds a target embodiment's deployment envelope?

## Record-derived answer

All 260,280 records are classified without modifying values or roles:

- 253,470 deployment-supported transitions,
- 6,810 extreme-outcome training-only transitions,
- zero extreme-input recovery transitions,
- zero invalid command transitions,
- zero workspace-invalid transitions.

The largest commanded robot speed is `1.35 m/s`, below the declared `1.5 m/s`
command limit. The largest pre-state object speed is `1.481058 m/s`, also inside
the deployment state envelope. All 6,810 exceptions start inside the envelope
and produce a post-contact object speed above `1.5 m/s`; the maximum is
`5.204218 m/s`. They are consequences of valid interventions, not excessive
commands.

All extreme outcomes occur in the Round 149 on-policy fit role. Every Round 144
observational fit and calibration transition is deployment-supported under the
fixture envelope.

## Accepted policy

1. Retain extreme realized outcomes unchanged for physical-dynamics learning.
2. Label them `extreme_outcome_training_only` in derived metadata; never rewrite
   their physical targets.
3. Preserve the original fit/calibration role assignment.
4. Report deployment-supported calibration as a subset without moving records
   between roles.
5. Require the current runtime input state to be inside the deployment envelope
   before granting model authority.
6. On an out-of-envelope runtime input, abstain and defer to the independent
   safe controller.
7. Reject policies that permit clipping or relabeling.

The reproduced policy manifest has SHA-256
`989f543c13abf59fdcfd2689459106185f99ffec7cdb31071aeb4f7e7d8d082b`.

## Boundary

This policy preserves causal training evidence while preventing training support
from becoming an unsupported deployment claim. The `1.5 m/s` envelope belongs
to a reference fixture and is not hardware certification. No model was trained,
and the retained extremes have not yet been shown to improve recursive
prediction.

## Next step

Integrate the policy classes into the Round 150 resolved recipe and Round 151
onboarding package. The dry run should become compatible when it distinguishes
training support from runtime authority, while the exported status must remain
noneligible. Then test the unified guided CLI lifecycle without fitting.

