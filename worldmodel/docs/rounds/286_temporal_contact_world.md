# Round 286: temporal changing-contact world

## Result

**FAIL — 9/10 sealed gates. Temporal promotion is withheld.**

## Positive evidence

- A 50-step changing-normal/point rollout certifies.
- Contact lifecycle events are births `A, B, A` and releases `A, B`.
- Retained age is exact and memory tangency residual is `1.73e-18`.
- Released stored energy (`0.164639`) is explicit lifecycle dissipation.
- Maximum temporal combined-energy increase and minimum dissipation are zero.
- Five complete-separation steps use free dynamics.
- Replay error is zero; rotated/reordered error is `5.55e-16`.
- Pose-manifold residual is `2.00e-15`.

## Failed gate

The intended atomic-failure injection used an extremely small cross-check
tolerance, but the two solvers agreed sufficiently on that fixture and the
transition legitimately accepted. Therefore the harness did not actually create
a routing failure and cannot prove atomic failure handling.

This is a test-design failure, not evidence of temporal-state corruption. The
result remains negative. A new hash-frozen round must force a guaranteed router
refusal through its explicit bounded-mode resource contract and verify that no
world state advances.
