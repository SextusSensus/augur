# Round 677 KIT outreach package

Status: draft only; not sent.  
Target: KUKA Robot Learning Lab at Karlsruhe Institute of Technology.  
Official access route: https://rll.ipr.iar.kit.edu/  
Registration instructions: https://rll-doc.ipr.iar.kit.edu/getting_started.html

## Initial message

Subject: Research access question: nondispatching world-model evaluation on KUKA LBR iiwa

Hello Robot Learning Lab team,

My name is [NAME], and I am developing an open research system for physical-world reasoning in robotics. The model works on structured state and action data rather than images or generated video. It predicts action-conditioned physical transitions and ranks possible actions, with the aim of making the reasoning layer usable across different robot platforms.

I would like to ask whether the Robot Learning Lab could support a small research evaluation on a KUKA LBR iiwa. Your seven-joint platform, force/torque sensing, stereo sensors, ROS interface, and experiment logs appear close to the interface we have already implemented.

Our proposed first phase is nondispatching: the lab's normal controller performs the experiment, while our model receives recorded state and produces shadow proposals that are never sent to the robot. We would begin with a bounded reach or planar-push task. This lets us test prediction and action ranking without giving the model control authority.

The main data we need are timestamped joint state, end-effector and gripper state, task-object state, force/contact or safety state, and the action issued by the lab controller. If object state is produced from the stereo system, we would also need calibration identity, uncertainty or covariance, and an occlusion indicator. We do not require image or video input for the model.

Could you tell me:

- whether an external research project of this kind can currently use the lab;
- whether these structured logs can be exported from a job;
- whether a push or reach scene can be configured within the lab's existing safety rules; and
- who we should speak with about a small pilot and its research-data conditions?

We already have a fail-closed telemetry validator and protected evaluation pipeline. It does not authorize robot motion, and it keeps evaluation outcomes hidden until model choices are frozen. I can send the short technical protocol if the project sounds suitable.

Thank you,

[NAME]  
[PROJECT OR ORGANIZATION]  
[EMAIL]  
[REPOSITORY OR PROJECT PAGE, IF PUBLIC]

## Technical annex to send after interest is confirmed

### Proposed pilot

- Platform: one named KUKA LBR iiwa cell.
- Mode: recorded real-robot trace or exact-controller HIL; model proposals remain nondispatching.
- Task: bounded reach or planar push.
- Population: at least 256 sequential four-frame telemetry batches.
- Model input: structured numeric state only.
- Model output: ranked Cartesian-delta or compatible shadow action proposals, uncertainty, and abstention state.
- Robot authority: none. The host controller and host safety system remain authoritative.

### Requested state fields

- Stable robot, embodiment, controller, and experiment identifiers.
- Monotonic sequence number and controller timestamp.
- Seven joint positions and velocities; joint torque/load where available.
- End-effector pose and twist.
- Gripper position and state.
- Task-object pose and velocity in a declared frame.
- Contact/force observation or an explicit unobserved value.
- Emergency-stop and protective-stop state.
- Perception covariance/uncertainty and occlusion state where object tracking is used.
- The action issued by the authoritative lab controller.

The final field mapping would be reviewed with the lab. Missing quantities would not be inferred silently.

### Safety boundary

- Simulation or the lab's existing pre-execution checks run first.
- The model has no actuator connection during the initial campaign.
- Emergency stop, protective stop, braking tests, workspace limits, and execution approval remain with the lab.
- Stale, reordered, incomplete, nonfinite, or identity-changing telemetry is rejected.
- No passing evaluation constitutes deployment or physical-execution approval.

### Scientific custody

To make the result independently auditable, we would ask whether the host institution can nominate three distinct roles:

1. a safety owner independent from our model team;
2. a source auditor who attests that the trace came from the named setup; and
3. a separate outcome custodian who holds protected outcomes until model choices are frozen.

These roles can be discussed after technical feasibility is established. The initial request does not ask anyone to sign or approve evidence.

### Questions requiring written confirmation

1. Exact iiwa model, stable cell identity, controller/firmware, ROS version, and command interface.
2. Available logging rate, clock source, sequence semantics, and timestamp precision.
3. Exportable joint, force, end-effector, gripper, safety, and stereo-derived object-state fields.
4. Calibration and uncertainty information available for object tracking.
5. Permitted push/reach scene, objects, reset method, and number of runs.
6. Rules for publishing derived numeric traces, hashes, and evaluation receipts.
7. Whether the lab can support independent safety, source-audit, and outcome-custody roles.

## Before sending

- Replace every bracketed sender field.
- Add a public repository link only if the repository is ready for external review.
- Do not attach the entire repository in the first message.
- Do not claim collaboration, access, safety approval, or external validation.
- If KIT replies positively, record the response and named contacts before completing the Round 677 declaration.

## Evidence status

This draft is an outreach aid. It is not proof of contact, agreement, hardware access, independent oversight, or external evidence, and it earns no research-to-product percentage.
