# Round 421: canonical ordered hybrid-sequence layer

## Result

**PASS.** Canonical ABI v85 serializes bounded logical ABI v65 sequences as ordered ABI
v84 transition digests and independently reconstructs all sequence invariants.

## Representation and verification

The variable `WMHS` schema-1 record has a 152-byte base plus 40 bytes per active
transition. Each tuple retains transition ID, source mode, target mode, event time, and
typed ABI v84 digest. The resolver binds children in exact order and recomputes strict
event ordering, transition/event uniqueness, adjacent mode and exact certificate
continuity, cycle policy, common identities, first/last times, total horizon, and
component abstention propagation.

Abstention deliberately clears the parent candidate while retaining candidate identity
inside child evidence. The resolver derives and checks that common child identity without
restoring recommendation authority to the parent.

## Evidence

- valid and component-abstaining two-transition sequences replay byte-for-byte;
- ordered summary and child-digest tampering reject;
- swapped or omitted children, malformed framing, and capacity failure reject atomically;
- the two-transition parent is 232 bytes;
- its fully expanded two-transition proof tree is 16,024 bytes;
- package 0.85 exposes ABI v85; the strict native/C17 suite passes 88/88.

Verifier: `experiments/421_canonical_hybrid_sequence_harness.py`. Receipt:
`data/round-421-canonical-hybrid-sequence.json`.

## Claim boundary

Portable composition reaches logical ABI v65 for at most eight supplied ordered resets.
This does not explore branches, prove branch coverage, detect events, control hardware,
or authorize execution.

