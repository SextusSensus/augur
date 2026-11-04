# Round 207 Plan: Bounded Publication and Consistency Receipts

## Contract

A publication receipt signs the journal identity, tree size, epoch, head entry
hash, canonical snapshot hash, predecessor receipt hash, publication time, and
expiry. For request time `t_r`, receipt time `t_p`, receive time `t_a`, and
maximum delay `Delta`, acceptance requires

`t_r <= t_p <= t_a <= t_r + Delta < valid_until`.

The requested entry hash must occur exactly at the claimed index in a fully
verified Round 205 journal. A successor publication must contain the previous
entry-hash sequence as an exact prefix, increment tree size, and bind the exact
hash of the previous signed receipt.

## Gates

Accept an on-time included publication and one valid successor, then compose the
two client histories with Round 206. Reject late, pre-request, expired, omitted,
misindexed, truncated, forked, skipped-size, wrong-predecessor, forged, and
tampered receipts. Outputs remain nongranting.

## Boundary

Timing and delivery are deterministic inputs, not a running network service or
trusted clock. Full snapshots are verified rather than compact Merkle proofs.
The result does not establish real availability, production custody, physical
truth, model quality, activation, or deployment authority.
