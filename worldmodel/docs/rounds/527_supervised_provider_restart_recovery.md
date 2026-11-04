# Round 527: supervised provider restart and state recovery

## Result

**PASS on the tested Windows configuration.** ABI v191 supervises an ABI v190
company-provider worker, commits authenticated provider-state checkpoints, publishes
only after commit, observes an injected crash, terminates and reaps the failed worker,
starts a fresh worker, restores the last committed state, replays one uncommitted
logical request, and reproduces the uninterrupted terminal transcript. The complete
native suite passes **194/194**.

## Recovery contract

- Exact predecessor, process, provider, worker, schema, policy, supervisor, toolchain,
  clock, and OS identities are bound.
- Checkpoints bind provider-state bytes and SHA-256, completed step, request, worker,
  provider, session, recovery epoch, predecessor checkpoint, and sealing identity.
- Output publishes only after validation and checkpoint commit.
- A failed worker is terminated and reaped before its replacement starts.
- The replacement restores 64 bytes of provider state and performs one bounded replay.
- Sixteen receipts cover launch through close; equivalent runs have byte-identical
  semantic receipts, excluding wall-clock duration.

## Controls

- Corrupt-digest, stale-step, future-step, cross-session, and cross-provider
  checkpoints reject atomically without changing either caller output.
- Capacity and unavailable-artifact policies abstain before worker launch.
- Deadline overrun abstains after otherwise-correct recovery.
- Restore failure, duplicate acknowledgement, and reordered receipt streams preserve
  the first committed publication, close the worker, leave the host alive, exhaust the
  finite attempt, and open the circuit.
- Reserved-field and aliased-output requests reject atomically.

## Verification

- report: `data/round-527-supervised-provider-restart-recovery.json`;
- harnesses: `experiments/527_supervised_provider_restart_recovery_harness.py` and
  `experiments/527_checkpoint_restore_wire_harness.py`;
- complete native suite: 194/194 passed;
- installed external C consumer: compiled against ABI v191, linked, and ran;
- package version: 1.91.0;
- ABI v191 source/installed header SHA-256:
  `763E41BD0EEBDC9814C4ABA81438BB3261C67511519252F25DDB7FCDC1386F05`.

## Claim boundary

Passing proves a finite, offline, one-crash recovery schedule for the supplied test
provider on the tested Windows configuration. It does not prove arbitrary-provider
recovery, multiple consecutive failures, distributed exactly-once delivery, production
availability, semantic physical correctness, learned-model quality, hard real-time
behavior, safety, deployment, controller authority, or physical execution permission.
