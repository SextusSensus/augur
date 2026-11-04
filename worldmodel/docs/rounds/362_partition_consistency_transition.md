# Round 362: cross-cell Taylor consistency transitions

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-362-partition-consistency-transition.json`; package 0.32.0 passes
**35/35** native tests.

## Conservative transition rule

For cell width $w$, ABI v32 encloses the terminal residual and derivative as

$$
Q^+=Q+Jw+\tfrac12Kw^2,\qquad J^+=J+Kw.
$$

The next cell's declared $Q,J$ boxes must contain the complete propagated boxes.
Nonempty intersection was rejected during the preregistration audit because it can
retain one compatible value while discarding other admissible predecessor states.
ABI v32 byte-replays ABI v31, validates transitions, and publishes the unchanged ABI
v31 result only after every boundary passes.

## Evidence

One-cell input has zero transitions and preserves the nested ABI-v31 certificate
byte-for-byte. Exact singleton quadratic cells meet every propagated boundary with
equality. Signed-curvature interval boxes contain independently recomputed propagated
endpoints; widening successor declarations preserves acceptance. Narrowing either
lower or upper $Q$ or $J$ boundary rejects atomically.

Hybrid ambiguity, identity, provenance, frame, partition, nonfinite, capacity,
top-level alias, and deep alias controls pass. The verifier exposed and repaired a
native validation-order defect where a hostile aliased nested pointer was dereferenced
before rejection. Identity-group permutation, common-basis covariance, 32 byte
replays, allocation/package/C17 checks, five downstream rollback injections, and 35
native tests pass.

## Claim boundary

Full componentwise containment prevents interval states from being discarded, but it
does not preserve correlation between $Q$ and $J$, prove existence or uniqueness of a
global smooth trajectory, or establish derivative truth, optimal refinement,
convergence, event localization, WCET, hardware safety, deployment, or execution
authority. The overall project remains open.
