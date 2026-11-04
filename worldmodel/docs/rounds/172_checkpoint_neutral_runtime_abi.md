# Round 172 — Checkpoint-Neutral Runtime ABI

## Outcome

Round 172 introduces the first deployment-facing boundary for the reasoning system. A model implemented in PyTorch, JAX, ONNX, another framework, or a proprietary service can consume a canonical request and return the same causal-rollout response contract. The core runtime validates the response and produces either an action proposal or an abstention; it never sends a robot command.

The physical and virtual examples use the same state, action, unit, goal, rollout, uncertainty, and decision semantics. Their only input differences are observation identity and environment kind. Both select `push_positive_x` under the deterministic reference adapter.

## Scientific boundary

The included analytical adapter exists only to exercise the ABI. It is not a learned world model and establishes no empirical physical validity. Real deployments must supply a trained checkpoint, calibrated uncertainty, independent perception/state estimation, an embodiment adapter, and an independent safety controller. Image and video generation remain outside the system.

## Verified properties

- complete nine-step counterfactual rollouts for every candidate action;
- SI-dimensional kinematic and contact-consistency validation;
- checkpoint and training-run lineage in every response;
- fail-closed handling of low support, excess uncertainty, model abstention, malformed output, tampering, and attempted authority promotion;
- proposal-only output with zero training and zero command execution.

Evidence: `data/round-172-checkpoint-neutral-runtime-abi.json`.
