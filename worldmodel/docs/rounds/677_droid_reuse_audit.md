# Round 677 DROID reuse audit

Status: reuse existing adapter; do not repeat Round 661.  
Product completion: 97.34% (unchanged)

## Finding

The proposed DROID adapter-development step is already complete. Round 661 used the immutable public `lerobot/droid_100` revision, processed structured Cartesian/gripper state and action data without visual features, and preserved the source as offline real-Franka data.

Verified repository evidence:

- Source evidence: `7226324fb472250bfd50baa9a14c5beaad2b8df89d989ca6c6a71e41695bfb68`.
- Semantic/trajectory audit: `cf5be1b260ba439430b698a334d90739adf2500c5608b6ef2ee80c6cbceda24f`.
- Population: 100 episodes and 32,112 transitions.
- Typed provider packaging: `8d8d69a9c82ae4ac77bf197b89c6f14d5b0b5d86257d93457b341c8d4706510e`.
- Visual processing: false.
- Hardware dispatch: false.

The adapter represents DROID as seven structured coordinates: end-effector Cartesian position, wrapped Euler orientation, and gripper position, with a seven-coordinate Cartesian-velocity/gripper action. It is not a seven-joint telemetry adapter. The publisher conversion also leaves physical controller scaling and the Euler convention unresolved.

## Scientific result that must remain visible

The packaged cross-embodiment candidate recorded:

- `heldout_accepted: false`;
- `negative_transfer_detected: true`; and
- proposal-only, nondispatching authority.

Repeating the same 100-episode campaign would not create new evidence. The existing adapter can be reused for compatibility regression and representation research, but its rejected held-out result cannot be presented as successful real-robot generalization.

## Why DROID cannot close Round 677

DROID is historical public data. It cannot provide a new prospective chain in which:

1. the exact target and protocol are frozen before collection;
2. source authenticity is signed by a newly named independent auditor;
3. safety ownership and stop/braking authority are observed for this experiment;
4. outcomes remain with a separate custodian while model choices are frozen; and
5. the protected outcome bytes are opened exactly once afterward.

It also lacks the full Round 670 telemetry contract: stable controller identity, controller timestamps and sequence lineage, seven joint positions/velocities/loads, explicit safety states, and experiment-specific uncertainty/occlusion commitments.

## Decision

- Reuse the Round 661 DROID adapter and frozen evidence as an offline regression source.
- Do not download, retrain, or reopen DROID targets merely to show activity.
- Do not award perception, hardware/HIL, independent-safety, or product percentage from DROID reuse.
- Direct Round 677 effort to the KIT KUKA candidate, where a seven-joint prospective trace and independent custody may be possible.

## Next evidence

The next legitimate evidence is a positive access/feasibility response from KIT or another named laboratory, followed by a completed Round 677 declaration. Candidate research and outreach drafts are not external confirmation.
