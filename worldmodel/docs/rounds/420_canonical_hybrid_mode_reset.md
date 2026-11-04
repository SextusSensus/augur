# Round 420: canonical hybrid mode-reset layer

## Result

**PASS.** Logical ABI v64 was corrected to retain guards, the complete active interval
reset matrix, additive reset residuals, and derived reset radii. Canonical ABI v84 now
verifies a single hybrid transition over distinct source and target ABI v83 children.

## Representation and verification

The variable `WMHR` schema-1 record has size `192 + 80d + 16d²` bytes. It retains event,
transition, clock, mode, embodiment, state, candidate, and action-space identities; every
guard and reset witness; derived reset radii; and two typed child tuples

`(kind=14 nonlinear_residual_tube, logical_abi=63, canonical_abi=83, digest)`.

The resolver independently binds source and target, rejects swapping, checks guards,
recomputes interval reset propagation with outward rounding, verifies target domains and
physical margins, and requires exact equality with the target child's initial radii.

## Evidence

- valid and guard-abstention receipts replay byte-for-byte;
- guard, matrix, residual, and derived-radius inconsistencies reject;
- wrong or swapped children, malformed framing, and capacity failure reject atomically;
- the two-axis parent is 416 bytes;
- the fully expanded two-child proof tree is 7,896 bytes; no deduplicated DAG size is
  claimed without checking descendant digest equality;
- package 0.84 exposes ABI v84; the strict native/C17 suite passes 87/87.

Verifier: `experiments/420_canonical_hybrid_mode_reset_harness.py`. Receipt:
`data/round-420-canonical-hybrid-mode-reset.json`. Logical correction receipt:
`data/round-420-abi64-witness-correction.json`.

## Claim boundary

Portable composition reaches logical ABI v64 for one supplied reset. This does not detect
events, identify reset maps, certify arbitrary hybrid sequences, control hardware, or
authorize execution.

