# Round 85: Closed Post-Probe Rollout

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-85-closed-post-probe-rollout.json`

## Audit

Round 85 freezes the complete Round 84 checkpoint and performs no training or
selection. One observed calibration transition initializes each context and
its episode latent. The model then predicts all seven first actions and all 49
two-action continuations. Second-step inference receives the model's own object
position and velocity. The pusher follows declared commanded kinematics, which
matches the simulator states exactly on this substrate.

The audit contains 2,688 branches: 1,680 source and 1,008 untouched. Recorded
child object states, sibling outcomes, mechanism metadata, and external
selection reads are prohibited.

## Results

- source depth-2 improvement over observable fallback: `21.33%`;
- untouched depth-2 improvement over observable fallback: `19.41%`;
- source depth-2 improvement over persistence: `55.77%`;
- untouched depth-2 improvement over persistence: `57.70%`;
- source/untouched depth-2 contact balanced accuracy: `0.771` / `0.771`;
- source/untouched depth-1-to-2 aggregate growth: `1.284x` / `1.238x`;
- maximum commanded robot-kinematic mismatch: `0.0 m`.

The candidate beats the observable fallback at both depths in both roles. All
construction, causal isolation, first-step, kinematic, depth-2, preservation,
growth, contact, refusal, lineage, and reproducibility gates pass.

## Accepted claim and boundary

Round 85 accepts **two-step simulated closed post-probe rollout authority**.
This is the first accepted recursive use of the project model: it constructs a
child physical state from its own prediction and remains useful on untouched
mechanisms. The horizon is only two post-probe transitions, robot motion uses a
declared commanded-kinematics rule, and normalized lateral-position error is
still substantial. No longer-horizon stability, planning, policy, real-probe
safety, hardware, or deployment authority follows.

## Next falsifiable step

Build a longer independent sequential substrate rather than reusing the
three-transition tree. Audit uncertainty and error growth over at least 10
post-probe transitions, include stopping/abstention when uncertainty exits
support, and only then test model-based action selection.
