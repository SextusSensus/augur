# Round 578 resumable training-worker protocol: plan

Status: preregistered

## Product gap

Round 577 creates immutable jobs but there is no common execution lifecycle. A user
cannot safely hand a job to a local, GPU, or remote backend, recover after interruption,
or prove which checkpoint belongs to which job without backend-specific orchestration.

## Objective

Implement a backend-neutral worker protocol that validates a compiled job, establishes
exclusive renewable ownership, records an append-only hash-chained event ledger, and
stores content-addressed checkpoints atomically. The protocol must support pause,
resume, and stale-lease takeover without claiming that fixture checkpoints are trained
models.

## State machine

```text
compiled job -> queued -> leased/running -> checkpointed -> paused
                    ^                              |          |
                    +---- stale lease takeover ----+----------+
```

Completion, evaluation acceptance, provider export, simulation eligibility, and
deployment are deliberately absent until later rounds define and verify those gates.

## Preregistered gates

- Initialize only from a valid Round 577 six-artifact package and verify every hash.
- Bind run identity to the scientific job identity and protocol version, not paths.
- Claim requires a safe worker identity, monotonic logical tick, positive bounded
  lease, and an unowned/paused or expired run.
- Heartbeat extends only the exact active worker lease.
- Checkpoints require exact active ownership, live lease, declared phase, monotonic
  step, finite metric summary, and checksum-matching backend state.
- Copy checkpoint bytes into an immutable sequence-addressed run directory before
  publishing the event; never trust a mutable external path afterward.
- Pause clears ownership; resume is a new claim that preserves checkpoint lineage.
- An unexpired worker cannot be displaced; an expired worker can be replaced with an
  explicit takeover event.
- Every event includes prior-event hash and its own canonical hash; inspection verifies
  the complete chain, state projection, checkpoint bytes, and run manifest.
- Wrong job hash, altered job artifact, invalid worker ID, stale/non-owner heartbeat,
  nonmonotonic tick/step, invalid phase, NaN metric, checkpoint hash mismatch, existing
  run, path escape, event tampering, and checkpoint tampering fail closed.
- `trained`, `evaluated`, `simulation_eligible`, `hardware_approved`, and
  `execution_authorized` remain false throughout.

## Claim boundary

Passing proves durable orchestration mechanics, not model fitting, useful checkpoints,
training recovery semantics inside a particular framework, distributed consensus,
security against a hostile host, learned performance, or deployment readiness.
