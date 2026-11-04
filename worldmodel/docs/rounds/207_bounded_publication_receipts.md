# Round 207: Bounded Publication and Consistency Receipts

Result: **PASS**, 11/11 gates.

Two Ed25519-signed full-snapshot receipts arrive 80 and 70 seconds after their
requests, within the preregistered 120-second bound. Each binds its request-time
fresh publication, validity interval, exact requested entry and index, complete
snapshot hash, journal head, and size. The size-3 receipt is an exact one-entry
extension of size 2 and hashes the previous receipt. Its head agrees with Round
206's selected epoch-3 head.

Late, pre-request, expired, omitted, misindexed, truncated, forked, skipped,
wrong-predecessor, forged, and tampered cases fail. All results are nongranting.

The harness supplies timestamps, messages, and full snapshots directly. It does
not demonstrate a running publication network, trusted clocks, compact Merkle
proofs, availability under faults, production custody, physical validity,
activation, or deployment authority.
