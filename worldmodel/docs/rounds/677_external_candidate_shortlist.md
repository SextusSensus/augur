# Round 677 External Candidate Shortlist

Status: researched candidates only; no organization has agreed, no target is declared, and no external evidence is accepted.  
Research date: 2026-08-22  
Product completion: 97.34% (unchanged)

## Decision

Pursue the **KIT KUKA Robot Learning Lab** first for the protected external campaign. In parallel, use a small DROID state/action sample only to test the data adapter. Contact CloudGripper as the second hardware option if KIT cannot support our push/reach scene or export the required structured telemetry.

This ordering is based on interface fit, not institutional prestige.

## Candidate 1 — KIT KUKA Robot Learning Lab (recommended)

Official sources:

- https://rll-doc.ipr.iar.kit.edu/about.html
- https://rll-doc.ipr.iar.kit.edu/getting_started.html
- https://rll-doc.ipr.iar.kit.edu/project_robot_playground.html
- https://rll-doc.ipr.iar.kit.edu/rll_move_client.html

Verified fit:

- Remotely accessible to students and researchers worldwide.
- Ten cells with KUKA LBR iiwa robots.
- Seven robot joints, matching the current Round 670 telemetry shape.
- Joint force/torque sensing, stereo 3D sensors, grippers, experiment logs, and ROS-based joint/pose commands.
- Registration and remote job submission are documented.
- Jobs are checked in simulation before real-robot execution and execute within the lab's safety pipeline.

Must be confirmed before declaration:

- Whether external research access is currently accepting this project.
- Exact robot stable identity, firmware/controller revision, ROS message contract, and clock source.
- Whether joint position, velocity, torque/load, end-effector state, gripper state, controller timestamps, sequence numbers, and stereo-derived object/contact state can be exported at the required rate.
- Whether a bounded push or reach experiment with at least 256 four-frame input batches is permitted.
- Whether KIT can nominate parties independent from our model team for safety ownership, source attestation, and outcome custody.
- Whether nondispatching shadow proposals can be logged without controlling the robot. This is the safest first request.

Round 677 classification: **best target candidate; outreach required**.

## Candidate 2 — CloudGripper at KTH

Official sources:

- https://cloudgripper.org/
- https://cloudgripper.org/icra2026/
- https://github.com/cloudgripper

Verified fit:

- Remote manipulation testbed designed for research, benchmarking, and data collection.
- Thirty-two small robot cells plus developing industrial-arm capacity.
- A Python remote API and a directly relevant planar-pushing task.
- Public contact: `info@cloudgripper.org`.
- The platform reports more than 1,000 hours of robot-object pushing interactions and invites research users/collaborators.

Limitations:

- The public material does not establish that the small-arm cells expose the exact seven-joint state required by the frozen Round 670 contract.
- The competition interface mentions commands and video; our campaign also requires structured joint/controller timestamps, uncertainty-aware object state, custody, and independent source attestation.
- Use would therefore require either access to a compatible industrial arm or an explicitly reviewed embodiment adapter. We must not silently coerce a lower-dimensional arm into the seven-joint contract.

Round 677 classification: **strong pushing partner; conditional interface fit**.

## Candidate 3 — DROID dataset (adapter development, not final external proof)

Official sources:

- https://droid-dataset.github.io/
- https://droid-dataset.github.io/droid/the-droid-dataset
- https://github.com/droid-dataset/droid_policy_learning

Verified fit:

- 76,000 real-robot trajectories and approximately 350 hours across many real scenes and tasks.
- Franka Panda seven-degree-of-freedom platform.
- Low-dimensional proprioception and action trajectories are available without requiring our model to process images.
- A 100-episode debugging subset is approximately 2 GB; the complete RLDS release is approximately 1.7 TB.
- Official loaders and calibration information are available.

Limitations:

- A public historical dataset cannot satisfy our protected prospective custody protocol by itself.
- We cannot establish a new unopened outcome commitment, independent safety owner, prospective auditor signature, or protected model-choice-before-outcome ordering from the released data.
- Use it to exercise and improve ingestion/generalization, not to award the remaining hardware, safety, or independent-audit percentage.

Round 677 classification: **usable immediately for adapter validation; not final product evidence**.

## Independent safety candidates

Commercial options with official robotics practices:

- UL Solutions robotics safety, testing, inspection, and certification: https://www.ul.com/services/robotic-safety-security-and-performance
- TÜV Rheinland robotics and functional-safety services: https://www.tuv.com/world/en/robotics.html

Relevant safety baseline:

- ISO 10218-1:2025 covers safety requirements for industrial robots: https://www.iso.org/standard/73933.html
- A complete robot application/cell also requires integrator-level analysis; robot certification alone is not approval of our learned model or a particular experiment.

For the research campaign, the host laboratory's safety officer may be a more proportionate first safety owner than paid product certification. UL or TÜV becomes more appropriate when the system moves from nondispatching research evidence toward deployment or certification. Independence from the model team must still be documented.

## Outcome custodian

No public source found a ready-made service that automatically satisfies our custom cryptographic outcome-custody role. This role should be negotiated with the host institution: a research-integrity office, separate laboratory group, institutional data steward, or named investigator who is independent from both model selection and source auditing.

The custodian must:

1. hold protected outcome bytes outside the repository;
2. publish only their SHA-256 commitment before choices are frozen;
3. use a registered signing key;
4. release the exact bytes only after the execution and choice-freeze authorization;
5. remain distinct from the external auditor under the Round 677 contract.

## Outreach questions

Send these questions before filling a declaration:

1. Can the lab host a nondispatching shadow evaluation on a named seven-joint robot or exact-controller HIL setup?
2. Can it export structured state with controller timestamps and sequence numbers, including joints, end-effector, gripper, object state, uncertainty/occlusion, contacts or force, and safety state?
3. Can it support a bounded push or reach task and at least 256 four-frame telemetry batches?
4. Can a safety owner independent from our model team own emergency stop, protective stop, and braking-test authority?
5. Can a separate source auditor sign provenance and authenticity records?
6. Can a third independent party hold outcomes unopened and release them only after model choices are frozen?
7. Are logs and signatures exportable for an open scientific artifact, subject to appropriate privacy redaction?

## Authority boundary

Candidate discovery does not establish partnership, target declaration, source authenticity, safety approval, deployment approval, or physical execution authority. No percentage is awarded until eligible external artifacts pass the existing validators.
