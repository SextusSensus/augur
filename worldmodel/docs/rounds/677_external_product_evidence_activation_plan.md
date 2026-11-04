# Round 677 External Product-Evidence Activation Plan

Status: target contract frozen; awaiting a named external robot/HIL source and independent safety owner  
Entry completion: **97.34%**  
Round 676 scientific predecessor: accepted 12/12, independently verified 20/20

## Target declaration intake status

The no-code target declaration intake is implemented and adversarially preflighted. A laboratory or robotics company fills
`examples/round677_external_target/target-declaration.template.json` and runs:

```text
python declare_round677_external_target.py <completed-declaration.json>
```

The declaration and campaign-scaffold path passed 29/29 checks (`79c22b83d741d6e741c36c6407f4aeb4d442cc07de73a3a70b0b1ddb6b54c0cc`). It rejects simulator-only sources, incomplete source ownership or stable identities, unsupported perception sources, missing uncertainty or occlusion commitments, non-independent safety ownership, shared auditor/custodian identity, and any declaration that attempts to grant dispatch, deployment, or physical-execution authority.

After validation, create the campaign workspace without editing code:

```text
python scaffold_round677_external_campaign.py <completed-declaration.json> <new-campaign-directory>
python manage_round670_external_hil_campaign.py <new-campaign-directory>/campaign.json
```

The scaffold maps the declaration into the established Round 670 protected external-campaign state machine, writes a clearly incomplete `submission.template.json`, and creates declaration-bound controller-semantics, clock-evidence, safety-boundary, and external-attestation templates. It refuses to overwrite an existing directory and stops at the authentic-submission gate. Measurement results, timestamps, raw commitments, witness statements, and signatures remain explicit external placeholders. It never creates telemetry, outcomes, approvals, or evidence.

This is intake-tool assurance only. It does not declare an external target, accept external evidence, authorize hardware motion, or earn research-to-product percentage.

## Feasibility-response intake

An external laboratory's first response can now be recorded without code changes using `examples/round677_external_target/feasibility-response.template.json` and `validate_round677_external_feasibility.py`. The original response remains a content-addressed source artifact. The structured record must confirm nondispatching access, exportable logs, the frozen seven-joint target, controller timing, required telemetry, uncertainty-aware perception, and availability of distinct safety, audit, and custody roles.

The feasibility validator passed 26/26 adversarial checks with byte-stable assurance identity `953fd585c95420b0b207c644e721ef3b750937c4ea8fbb3cdf0f09203f2df9c5`. The CLI recomputes SHA-256 from the preserved reply bytes, requires a safe relative path, and rejects missing, tampered, self-referential, or path-escaping sources. A passing response remains `pending_reply_authenticity_and_target_declaration`; byte integrity does not authenticate the correspondent, and the response cannot grant evidence, dispatch, deployment, or physical-execution authority.

Feasibility correspondence does not introduce a new trust root. Source authenticity remains the responsibility of the established Round 670 Ed25519 external-auditor qualification gate and its content-addressed registry. The repository registry currently contains only a deterministic test key with `external_evidence_eligible: false` and `eligible_external_key_count: 0`; therefore no local signer can convert correspondence, a declaration, or generated fixtures into external evidence. A real campaign requires an independently governed external key to be registered through a new auditable registry revision.

## Why this round exists

Round 676 establishes a bounded learned action-conditioned structured dynamics claim
for three ManiSkill Panda tasks. More training on that simulator cannot close the
remaining product gaps. Round 677 therefore activates external evidence rather than
creating another synthetic benchmark.

The repository already contains a complete nondispatching shadow campaign through
external operator readiness in Round 670. Its local components include typed telemetry,
proposal-only inference, a model-external supervisor, fault injection, latency testing,
signed trace intake, deterministic role assignment, optional HIL branching, outcome
custody, protected evaluation, and replay sealing. The missing input is genuine
external evidence.

## First target

The first target is one named seven-joint manipulation system executing a bounded
push/reach scene through either:

1. a hardware-in-the-loop controller connected to the exact target controller; or
2. a real robot used initially in nondispatching shadow mode.

Franka Panda plus a documented ROS 2/control or vendor controller is the reference
shape because the current contract already requires seven joint positions,
velocities, and efforts. This is not a claim that such hardware is present. An xArm,
UR, or another system may be selected only through a declared embodiment mapping;
coordinates and action semantics may not be silently equated.

## Three evidence tracks

### A. Perception and environment understanding

The core model remains nonvisual. An external perception system—RGB-D, motion capture,
fiducials, calibrated depth, or another independently documented source—must publish
the structured object state consumed by the model:

- object identity and observation status;
- position and sign-normalized orientation in the declared robot-base frame;
- linear/angular velocity with covariance;
- support/contact hypothesis and confidence;
- source timestamp, sequence, frame transform, calibration identity, and freshness;
- explicit missing/occluded state and bounded propagation uncertainty.

The evidence must include raw-source commitments and calibration receipts so a
precomputed pose JSON cannot masquerade as a maintained sensor integration. At least
256 synchronized four-frame input batches are required by the existing shadow intake.

### B. Real/HIL shadow and outcome evidence

Use the existing Round 670 no-code operator and frozen contracts. A qualified external
submission must provide:

- robot and controller identity;
- controller and receive clocks with offset/drift evidence;
- at least 256 typed telemetry batches;
- an unopened task-outcome commitment held by a named custodian;
- detached external-auditor signature from an eligible key;
- zero command, transport, dispatch, or physical authority during live shadow capture.

Optional causal outcome comparison requires HIL—not an unexecuted real-robot shadow.
It additionally requires 32 reset scenes, four independent reset observations per
scene, the committed 4,096-branch schedule, choice-before-outcome ordering, and a
separately eligible outcome custodian.

### C. Independent physical safety

The safety owner must be organizationally and technically separate from the learned
model process. Before any physical actuation, it must own and attest:

- emergency stop and protective stop paths;
- deadman/enable semantics and independent operator reset;
- workspace, velocity, acceleration, effort, contact-force, and energy limits;
- watchdog and controller-disconnect behavior;
- measured stop latency and braking distance under preregistered loads/speeds;
- fault-injection outcomes for stale sensors, clock faults, process failures, and
  transport loss;
- the final authorization boundary and named approving authority.

The repository's independent software supervisor is necessary but cannot self-award
functional-safety or physical-braking evidence.

## Frozen progression

1. External partner declares the exact robot, controller, middleware, task, sensor
   source, safety owner, and outcome custodian.
2. Validate the submission with the existing input-only Round 670 intake; preserve
   invalid evidence as rejection.
3. Qualify the detached auditor signature and assign calibration/nominal/shift/stress
   roles before any outcome opens.
4. Run nondispatching shadow calibration and protected evaluation.
5. If HIL is available, qualify reset repeatability, execute the precommitted branch
   schedule, freeze choices, release outcomes once, and replay independently.
6. Only after independent physical-safety evidence exists may a new, separately
   authorized low-energy physical execution campaign be proposed.

## Completion and scoring boundary

No percentage changes at plan freeze. Genuine passing evidence may close portions of
the 0.90 perception, 0.70 simulator/hardware, 0.60 independent-safety, 0.05 embodiment,
and 0.08 continuous-feedback gaps. Exact credit must be awarded only after the
corresponding external result and independent replay are sealed.

Local fixtures, Gazebo, PyBullet, ManiSkill, self-signed development keys, generated
telemetry, or repository-owned attestations cannot satisfy the external requirement.
Deployment approval and physical execution authority remain false.
