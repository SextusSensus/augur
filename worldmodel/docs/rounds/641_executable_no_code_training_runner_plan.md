# Round 641 — Executable No-Code Training Runner Plan

Status: frozen before implementation  
Predecessor: sealed Round 640  
Overall completion at entry: 94.40%

## Motivation

Round 640 owns the architecture, tensors, model, objective, optimizer policy,
checkpoint format, evaluation lifecycle, device routing, and declarative job. Its
one-command artifact still stops at compile/preflight and names a runner that does not
exist. “Platform owns the optimizer loop” therefore remains an architectural contract,
not yet a runnable user experience.

Round 641 closes that gap without training on behalf of this repository. It builds the
executable control and data plane, proves bounded behavior with non-training probes,
and requires an external user to attach content-bound data and explicitly authorize
any authentic optimizer execution.

## Ten gates

1. Require explicit, content-bound external execution authorization.
2. Validate and bind an externally supplied dataset without treating fixtures as external.
3. Create deterministic disjoint role splits and a resumable streaming sampler.
4. Implement the bounded projected-gradient optimizer-step executor.
5. Atomically checkpoint every accepted step and restore exact model/optimizer/RNG/sampler state.
6. Select checkpoints on validation only and enforce preregistered early stopping.
7. Freeze the selected checkpoint before calibration and one-time blind testing.
8. Produce a signed, non-executable model package and honest readiness status.
9. Independently test the zero-code journey, interruptions, tampering, and refusal paths.
10. Replay focused evidence, verify installation parity, strict build, and full regression.

## Boundaries

Repository fixtures may exercise validation, state transitions, serialization, and
mathematical probes, but they may not be labeled external data or evidence of learned
quality. This round does not authorize network access, robot/hardware dispatch,
deployment, or physical actuation. An optimizer step over authentic data requires a
separate explicit external-user authorization record.
