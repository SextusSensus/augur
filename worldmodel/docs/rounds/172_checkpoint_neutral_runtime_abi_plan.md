# Round 172 Plan: Checkpoint-Neutral Runtime ABI

Date: 2026-08-10  
Status: preregistered; implementation in progress  
Training calls permitted: 0

Use a file-based request/response boundary so PyTorch, JAX, ONNX, remote, or
proprietary models can participate without execution inside the core runtime.
Requests bind canonical state, goal, embodiment, candidate actions, units,
frames, limits, and frozen selection/abstention policy. Responses bind adapter,
checkpoint, training-run lineage, complete nine-step causal rollouts, support,
confidence, uncertainty, contact, impulse, and hard-constraint results.

The runtime validates kinematic/contact consistency, ranks only admissible
actions, and emits a proposal or abstention. It never executes a command and
always requires an independent safety controller.
