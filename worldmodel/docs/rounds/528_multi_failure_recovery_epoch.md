# Round 528: multi-failure recovery epochs and circuit reset

## Result

**PASS on the tested local Windows configuration.** ABI v192 binds six process-failure
boundaries, enforces finite recovery budgets and commit-before-publication, rejects
same-epoch reset, and authenticates exactly one successful half-open probe in a
strictly newer epoch. All focused gates and **195/195** native tests pass.

## Process evidence

Direct worker fixtures fail before commit, after commit, during restore, during replay,
during terminal-checkpoint export, and during shutdown. Their nonzero exit codes are
111, 112, 108, 113, 109, and 110 respectively. The last acknowledged protocol state
proves zero publication before commit, one committed publication through the middle
failure boundaries, and two only after the terminal checkpoint exists.

The composed history performs two real consecutive failures: exit 112 after checkpoint
1, then exit 113 during replay in the replacement. ABI v192 rejects a same-epoch reset
atomically. A normal half-open worker in epoch 528223 restores checkpoint 1, completes
the replay, commits a distinct checkpoint 2, shuts down cleanly, and closes the circuit.

## Adversarial controls

Pre-commit publication, duplicate checkpoint, duplicate request, reordered boundary,
second half-open probe, epoch-attempt excess, capacity shortage, same-epoch reset, and
reserved-field misuse fail closed or explicitly abstain. Equivalent valid histories
produce byte-identical native certificates.

## Verification

- final evidence: `data/round-528-multi-failure-recovery-epoch.json`;
- structural evidence: `data/round-528-recovery-epoch-structural-construction.json`;
- boundary evidence: `data/round-528-worker-failure-boundary-construction.json`;
- composed evidence: `data/round-528-two-failure-epoch-half-open-construction.json`;
- complete native suite: 195/195;
- installed external C consumer includes and reports ABI v192;
- package version: 1.92.0;
- source/installed ABI v192 header SHA-256:
  `49D64772AD719F0A28E9F8746EDC96DA424318223AD0533B02243B123D6D3594`.

## Claim boundary

This is finite offline recovery evidence for supplied local worker fixtures and one
tested two-failure history. It proves neither arbitrary crash consistency nor
distributed consensus, production availability, physical-world correctness, learned
quality, hard real-time behavior, safety, deployment authorization, controller
authority, or permission to execute physical actions.
