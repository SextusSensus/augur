# Round 438 result: unique robust proposal receipt

## Result

PASS. ABI v102 issues a content-bound proposal receipt exactly when a valid ABI v101
frontier has one member. Empty and multi-member frontiers return an accepted abstention
receipt with zero candidate and context identities.

The implementation does not trust the frontier hash alone. Before binding it, ABI v102
checks the certificate's counts, status, canonical candidate order, identity fields,
admissibility/frontier flags, zeroed unused capacity, inverse pairwise relation matrix,
and named domination witnesses. It then hashes the complete fixed-layout ABI v101
certificate and compares that value with the caller's expected identity.

## Verified gates

- the unique survivor's candidate and context identities are preserved exactly;
- empty and non-unique frontiers abstain without an implicit tie-breaker;
- repeated calls produce byte-identical content-bound receipts;
- stale identities, malformed counts/status/semantics, noncanonical order, inconsistent
  matrices or witnesses, nonzero hidden tails, and aliases reject atomically;
- nonfinite values cannot enter through ABI v101 because its exposed frontier receipt is
  integer-only;
- deterministic C17 ABI v102, package 1.2.0 metadata, and 105/105 native tests.

## Claim boundary

`proposed` means only that one candidate uniquely survived the declared finite robust
comparison. It is not action-selection permission. The receipt does not establish
live-state freshness, empirical calibration, candidate completeness, controller safety,
runtime activation, hardware approval, or execution authority. Every such authority
field remains false.

Evidence: `data/round-438-unique-robust-proposal.json`.

