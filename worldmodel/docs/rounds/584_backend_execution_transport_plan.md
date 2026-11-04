# Round 584 backend execution transport: plan

Status: preregistered

## Objective

Define the bounded process transport through which a future company trainer will
receive phase-envelope bytes and return events plus a content-addressed artifact.
Exercise it only in `protocol-conformance-only` mode because the current backend
binding declares execution unavailable.

## Gates

- Hash executable identity before a no-shell, isolated, time-bounded process launch.
- Verify the complete phase-envelope manifest and payload/checkpoint commitments.
- Send one canonical framed command; accept exactly `accepted` then `completed` JSON
  events with matching invocation, phase, mode, and false authority.
- Bound stdin payload, checkpoint, stdout, timeout, artifact size, and finite metrics.
- Verify returned base64, artifact length/hash/format, zero examples consumed, and
  zero model updates before atomically publishing a receipt package.
- Fit, selection, and calibration envelopes traverse the same transport.
- Relocation is deterministic; executable/request/response/artifact substitution,
  malformed/extra output, timeout, stderr, nonzero exit, oversized data, unsafe path,
  and existing output fail closed.

## Claim boundary

This proves transport conformance, not backend execution availability, optimization,
training, useful checkpoints, evaluation, performance, or deployment.
