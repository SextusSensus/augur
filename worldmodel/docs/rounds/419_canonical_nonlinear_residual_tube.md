# Round 419: canonical nonlinear residual-tube layer

## Result

**PASS.** Logical ABI v63 was corrected to retain all fifteen residual-source terms,
their presence/contact membership, and inactive-zero storage. Canonical ABI v83 now
serializes and verifies the five-source augmented tube over canonical ABI v82.

## Representation and verification

The variable `WMNR` schema-1 record has a 160-byte base and 200 bytes per active
channel. Each tuple retains channel identity, source presence, contact-mode membership,
four domain radii, fifteen residual components, and three recomputed maxima. The typed
child is

`(kind=13 closed_loop_error_tube, logical_abi=62, canonical_abi=82, child_digest)`.

The resolver binds the exact child, recomputes each five-term outward-rounded residual
sum, propagates the coupled position/rate/force recurrence through the child's horizon,
checks residual domains and child physical margins, and reproduces valid/abstained state.

## Evidence

- nominal, joint-order/residual-order permuted, domain-escape, margin-escape, and child
  abstention receipts replay byte-for-byte;
- all five source families, derived maxima, and contradictory domain tampering reject;
- wrong child, malformed framing, and insufficient capacity fail atomically;
- two-axis records are 560 bytes; abstention is 160 bytes;
- the complete canonical graph through ABI v70 is 3,740 bytes;
- package 0.83 exposes ABI v83; the strict native/C17 suite passes 86/86.

Verifier: `experiments/419_canonical_nonlinear_residual_tube_harness.py`. Receipt:
`data/round-419-canonical-nonlinear-residual-tube.json`. Logical correction evidence:
`data/round-419-abi63-witness-correction.json`.

## Claim boundary

Portable composition reaches logical ABI v63. This verifies supplied bounded residual
evidence under the declared additive model; it does not estimate residuals, recognize
contact modes, prove global nonlinear stability, control hardware, or authorize execution.

