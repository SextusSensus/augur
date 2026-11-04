# Round 528 construction: authenticated recovery-epoch history

## Current result

**Structural phase PASS; process-injection phase pending.** ABI v192 now defines and
verifies a content-addressed six-boundary recovery history above the sealed ABI v191
certificate. The strict C layout test is test 195 and passes. This is not the final
Round 528 result.

## Implemented contract

- binds the prior ABI v191 certificate, provider, session, fault schedule, epoch
  authority, reset decision, supervisor, toolchain, clock, and OS policy;
- requires six ordered boundary receipts: precommit, postcommit, restore, replay,
  terminal checkpoint, and shutdown;
- enforces publication count no greater than committed-step count;
- requires terminate-and-reap evidence at every injected boundary;
- enforces per-receipt epoch budgets and a cumulative lifetime-attempt budget;
- requires an observed open circuit, an authenticated strictly newer epoch, exactly
  one half-open probe, a committed probe checkpoint, and equivalent probe result;
- rejects checkpoint and logical-request identity reuse;
- keeps network, device, actuator, controller, hardware, and execution access absent.

## Passing structural controls

Pre-commit publication, duplicate checkpoint, duplicate request, reordered boundary,
second half-open probe, and attempt-budget excess produce explicit abstention. Capacity
abstains separately. Same-epoch reset and nonzero reserved fields reject atomically.

## Evidence

- `native/worldmodel_multi_failure_recovery_epoch.h`;
- `native/worldmodel_multi_failure_recovery_epoch.cpp`;
- `native/worldmodel_multi_failure_recovery_epoch_c_consumer.c`;
- `experiments/528_multi_failure_recovery_epoch_harness.py`;
- `data/round-528-recovery-epoch-structural-construction.json`.

## Remaining proof obligation

The current harness supplies authenticated structural receipts; it does not yet obtain
all six receipts from actual worker-process fault injection. Round 528 remains open
until failure fixtures exercise every boundary, a bounded two-failure process history,
same-epoch rejection after a real circuit opening, and a real half-open probe in the
new epoch. No production availability, physical correctness, safety, deployment, or
execution claim follows from this construction phase.

The worker fixtures for precommit failure, postcommit crash, restore failure, replay
failure, terminal-checkpoint failure, and shutdown failure now compile in
`build-round528/Release`. Their receipt collection and cross-epoch composition are the
next active implementation step; fixture existence alone is not counted as evidence.

## Process-boundary evidence update

`experiments/528_worker_failure_boundary_harness.py` now drives all six binaries over
the real fixed ABI v190/191 pipe protocol. All six controls pass:

- precommit exits 111 after READY with zero committed or published outputs;
- postcommit exits 112 after checkpoint 1 with one committed publication;
- restore exits 108 before acknowledging restore;
- replay exits 113 after restore but before a replay result;
- terminal checkpoint exits 109 after the replay result but before checkpoint 2; and
- shutdown exits 110 only after checkpoint 2, with two committed publications.

The seed checkpoint is a real worker export with SHA-256
`9CB760E8D212361BA60682FE4A458054AECA9C2848D0C6937F5374D7C0AA3A69`, matching the
Round 527 checkpoint. Evidence is stored in
`data/round-528-worker-failure-boundary-construction.json`. Cross-epoch composition of
two failures and the authenticated half-open probe remains pending.
