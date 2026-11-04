# Round 591 observed attachment memory transaction: sealed progress

Status: sealed on 2026-08-17

Round 590 reconciliation now composes with a revisioned persistent relation store.
Before mutation, the store independently re-derives the reconciliation from the
proposal and later observation, checks exact entity/relation/time lineage, rejects
stale revisions and duplicate reconciliation IDs, and preserves atomicity on every
refusal.

A justified observed attachment commits exactly once. A missed close commits the
newer observed `source_support` relation and retry intent. A rejected close followed
by observed support commits support without retry. An attachment observed after an
inadmissible proposal produces a quarantine receipt while state, revision, event
history, and chain head remain byte-identical.

The nominal transaction receipt is `b1d957c30f0197ca`; its first event hash begins
`f0d387b54e0b8156`. Deterministic replay, output non-aliasing, event-chain verification,
and hash-tamper detection pass. Six stale, duplicate, mismatched, or tampered controls
fail atomically. Prediction, execution, and hardware authority remain false.

Score change: persistent environment state 56% -> 59% (+0.30 weighted),
multi-object/contact dynamics 39% -> 40% (+0.10), and verification 91% -> 92%
(+0.07). Overall moves from 58.73% to **59.20%** (public shorthand 59%). Actual
training remains 2%.

This is an in-process reference store, not yet the public C ABI or a distributed
database. Sensor authenticity, concurrent multi-process durability, perception,
dynamic stability, collision freedom, realtime control, and hardware remain open.
