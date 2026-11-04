# Round 479: multicycle deficit-trajectory audit

## Result

PASS. ABI v143 validates and content-binds three or more ordered ABI v140 gates and
replays every adjacent ABI v142 closure certificate. One immutable policy and one
evidence-derived regime-key set are required across the complete sequence.

The focused three-cycle history produces:

| Regime | Qualification trace | Classification | Key metrics |
|---|---|---|---|
| benign/sticking | unqualified -> qualified -> unqualified | oscillating | two transitions, one reopening, longest qualified run 1 |
| adverse/sliding | unqualified -> unqualified -> unqualified | regressed | improvement followed by regression, never qualified |

Additional sealed histories exercise monotonically closed, improved-but-open,
stalled, and reopened behavior, so all six frozen trajectory classes are tested.

## Verification

- Native C/C++ suite: 146/146 passed.
- Focused ABI v143 verifier: all nine gates passed.
- Every gate, prior manifest, and adjacent closure is independently content-bound;
  every closure is reconstructed byte-for-byte from gates `k` and `k+1`.
- Per-cycle qualification, source-deficit sums, coverage-failure counts, adjacent
  classifications, first qualification, reopening/regression counts, transitions,
  and longest qualified run are preserved per regime.
- Malformed cycle counts, changed identities, crossed closures, policy drift, key
  drift, hidden cycles, altered closure content, reserved fields, and output aliases
  reject atomically.
- Repeated evaluation is byte-deterministic.
- Installed package version 1.43.0 exposes ABI v143.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v143 headers are byte-identical (SHA-256
  `71BCC790F0D9E277185322CB27A12AD72E20E8404BA6BAE74DA1A76EEA940D0E`).

Machine-readable evidence is in
`data/round-479-multicycle-deficit-trajectory-audit.json`.

## Claim boundary

This round describes trajectories only across the supplied observations. A
monotonically closed trace is not a proof of convergence or permanent closure, and
an improvement or regression is not causally attributed. Independence,
representativeness, future stability, model adequacy, safety, collection authority,
hardware approval, and execution authority remain denied.

