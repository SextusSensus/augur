# Round 578 resumable training-worker protocol: progress

Status: sealed

## Result

Compiled Round 577 jobs now enter a common backend-neutral lifecycle. A local CPU
trainer, GPU process, cluster job, or future remote worker can use the same ownership,
heartbeat, checkpoint, pause, resume, and recovery contract without changing the
scientific recipe or job identity.

## Verified behavior

- Initialization verifies all six compiled-job artifacts and binds the run to the
  scientific job and protocol version, not its path.
- Safe worker identities claim exclusive bounded leases at monotonic logical ticks.
- Only the active live owner may heartbeat, checkpoint, or pause.
- Checkpoints require monotonic phase/step, finite metrics, and exact source SHA-256;
  bytes are copied into immutable sequence-addressed storage before publication.
- Pause clears ownership and a later worker resumes without losing checkpoint lineage.
- Active worker B cannot be displaced; worker C takes over only after B's lease expiry
  and the ledger records the replaced owner.
- Nine canonical events form a complete prior-hash chain and deterministically project
  to the current run state.
- Inspection rehashes the ledger, state, manifest, and every checkpoint.
- Event and checkpoint tampering, plus nine other malformed/ownership controls, fail
  closed.

## Verification

- Hermetic lifecycle: **passed**, three checkpoints and nine events.
- Relocated runs have identical run ID `fd31faec6c9ae55e`, last-event hash, and
  checkpoint identities.
- Refusal/tamper controls: **11/11 passed**.
- Round 577 compiler regression remains passing.
- Python bytecode compilation passes.
- Training calls: **0**.
- `trained`, `evaluated`, `simulation_eligible`, `hardware_approved`, and
  `execution_authorized`: **false**.

## Progress effect

- No-code training/data pipeline: 35% -> 43% (+0.24 weighted points).
- Product packaging/onboarding: 30% -> 35% (+0.10).
- Overall: 52.71% -> **53.05%** (+0.34; public shorthand **53%**).

Actual model training and learned validation remain at 2% completion. The next honest
boundary is a backend adapter that executes one recipe phase and produces a semantically
validated checkpoint through this protocol; fixture bytes are not trained weights.

## Claim boundary

This proves orchestration and durable recovery mechanics, not fitting, useful model
state, framework-specific optimizer recovery, distributed consensus, hostile-host
security, learned performance, simulation eligibility, or deployment readiness.

Machine-readable evidence is in
`data/round-578-resumable-training-worker-protocol.json`.
