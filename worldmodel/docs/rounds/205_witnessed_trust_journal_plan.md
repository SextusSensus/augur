# Round 205 Plan: Witnessed Append-Only Trust Journal

## Failure model

After restart, a caller may be shown a truncated, corrupted, extended, or forked
local trust history. A locally valid hash chain alone cannot distinguish the
latest chain from an older valid prefix.

## Preregistered construction

For journal entry `i`, define

`h_i = SHA256(canonical(entry_i without entry_hash))`.

Every non-genesis entry must satisfy `epoch_i = epoch_(i-1) + 1` and
`previous_entry_hash_i = h_(i-1)`. The genesis state hash is pinned externally.
A witness checkpoint binds the journal identifier, latest epoch, latest entry
hash, latest state hash, and witness time. Recovery requires at least two valid
signatures from three exactly pinned witness keys and requires the checkpoint to
match the journal head exactly.

## Gates

Accept genesis plus the Round 204 rotated state and recover it after a simulated
restart. Reject truncation, corruption, epoch gaps, altered predecessor links,
forked states, uncheckpointed extensions, stale checkpoints, one witness,
unknown witnesses, and forged signatures. Recovered state remains nongranting.

## Boundary

The journal and witness keys are deterministic files. The protocol detects the
tested history attacks when a correct witnessed checkpoint is available; it
does not provide physical write-once media, remote availability, production key
custody, trusted time, physical truth, or deployment authority.
