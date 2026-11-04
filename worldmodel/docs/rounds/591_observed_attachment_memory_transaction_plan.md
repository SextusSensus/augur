# Round 591 plan: observed attachment memory transaction

Status: preregistered before implementation

## Question

Can the Round 590 force-aware reconciliation update persistent relation memory
atomically, while making it impossible for a proposal, stale writer, duplicate event,
tampered reconciliation, or quarantined observation to become accepted world state?

## Contract

The reference store begins from one observed robot-object `source_support` relation.
An update must receive the original proposal, its later structured observation, the
derived reconciliation, and the exact current revision. The store independently
recomputes reconciliation and checks every identity before mutation.

An accepted attachment or observed non-attachment advances the observation tick,
revision, and tamper-evident event chain. A quarantined unjustified attachment returns
a quarantine receipt and leaves all memory bytes, revision, event history, and chain
head unchanged. Predicted proposals never call the mutation path directly.

## Acceptance gates

1. A fresh, justified observed attachment commits exactly once.
2. A missed close commits the newer observed `source_support` relation and preserves
   retry intent without inventing attachment.
3. A rejected close followed by support commits support without retry.
4. An unjustified attachment is quarantined with byte-identical memory before/after.
5. Stale revisions and duplicate reconciliations fail atomically.
6. Proposal, observation, reconciliation, relation, actor, object, and tick tampering
   fail atomically.
7. The event hash chain verifies and detects mutation.
8. Replay is deterministic and no output aliases internal memory.
9. No transaction grants prediction, execution, hardware, or safety authority.

## Claim boundary

Passing proves an in-process reference transaction for explicitly identified observed
relations. It does not prove the public C ABI integration, concurrent distributed
storage, sensor authenticity, perception, collision freedom, dynamic grasp stability,
hardware operation, or deployment readiness.
