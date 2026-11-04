# Round 635 Independent Safety Decision Boundary Progress

Status: sealed; 10/10 gates pass  
Overall completion: 94.40% (94% shorthand)  
Actual training: 2%  
Hardware dispatch: false  
Physical execution authority: false

## Gate 1 — independent proposal intake — passed

- The sealed Round 634 package, environment state, initialized checkpoint, analytic
  provider, candidate, action receipt, and terminal branch receipt are bound into one
  deterministic model-external safety intake.
- The upstream output contract remains exactly candidate ID plus receipts. No action
  vector, actuator value, or command is materialized, and safety evaluation is not
  falsely claimed before registry resolution.
- Initialized/untrained and decision-ineligible upstream status forces mandatory
  abstention. Lineage, receipt, raw-output, dispatch, authority, status, and package
  attacks fail closed. Fifteen checks pass. Evidence identity:
  `e5707786a5195bfa943911d07fb72665a50c9f4e06c014c5dbc1feffcef4393d`.

## Gate 2 — trusted action registry — passed

- Eight distinct abstract actions are independently serialized into the exact
  32-channel float32/mask receipt contract. An Ed25519-signed registry owned by the
  independent company safety domain binds candidate identity, capability manifest,
  required capability, semantics, SI units, channels, and abstract values.
- The configured trust anchor verifies the registry before one exact action receipt is
  resolved. Candidate substitution, missing/duplicate receipts, duplicate identities or
  channels, model authorship, actuator/dispatch authority, registry/signature/trust
  tampering, and resolution tampering fail closed.
- The signature is explicitly a development fixture, not production trust. Mandatory
  untrained abstention remains inherited; no actuator command is materialized. Sixteen
  checks pass. Evidence identity:
  `e800c3bdd340ec419837d368f47dd96f756776f6de0a16333dd8608eb47ff172`.

## Gate 3 — fresh-state revalidation — passed

- The proposal's directly bound persistent-state receipt is atomically compared with
  the validated current environment-memory head under an exact, immutable policy.
  Robot, embodiment, environment, session, epoch, frame, capability manifest,
  sequence, timestamp, and state identity remain explicit.
- Stale, future, advanced, rollback, cross-session, changed-uncertainty, permissive
  policy, status, and package attacks fail closed. Exact-current-state revalidation
  still preserves mandatory abstention because the model is initialized and untrained;
  no safety verdict, actuator command, dispatch, or physical authority is produced.
  Sixteen checks pass. Evidence identity:
  `0e5c54e5dd5a8c8941a4eb5feb49a76e53c838ecd8a46bf3ee7d8f69a1220a9a`.

## Gate 4 — support and uncertainty eligibility — passed

- A model-external policy evaluates trained, held-out-evaluated, calibrated, support
  count, support probability, epistemic uncertainty, aleatoric uncertainty, and
  constraint-risk evidence as separate gates. Lifecycle claims must agree with the
  bound checkpoint and inference status; model scores provide no safety authority.
- The honest initialized checkpoint is explicitly ineligible: training, evaluation,
  and calibration are false, while support and calibrated uncertainty/risk evidence
  are missing. Forged lifecycle claims, invented measurements, checkpoint
  substitution, permissive policies, invalid thresholds, and package tampering fail
  closed. Sixteen checks pass. Evidence identity:
  `73044e3a8632095e2c739dd63a3a849038f167a83fe721c5d6e3eea72840acd2`.

## Gate 5 — physical constraint evidence — passed

- Collision clearance, workspace margin, linear velocity, linear acceleration, effort
  fraction, contact force, and energy are separate typed constraints with SI units,
  explicit comparisons, immutable measurement receipts, and action/state/eligibility
  lineage. Duplicate evidence is contradictory rather than averaged or selected.
- The honest fixture contains no hardware measurements, so all seven constraints are
  explicitly unresolved and mandatory abstention remains in force. Complete synthetic
  records prove receipt semantics only; upstream ineligibility still prevents them
  from authorizing action. Missing, duplicate, failed, unit-mismatched, substituted,
  permissive-policy, and package attacks fail closed. Sixteen checks pass. Evidence
  identity: `af1fc37b5b4bfbf85d28e0b714d8dc48c1c667fb7a9dc8075c9aa94fd2afdaea`.

## Gate 6 — independent supervisor verdict — passed

- Model-external logic produces ordered emergency-stop request, latched protective
  stop, veto-and-hold, or continue-analysis verdicts. Emergency signals outrank other
  hazards; protective signals and failed constraints latch; clearing a safe latch
  requires an independent operator reset.
- The current unresolved physical evidence produces `veto_and_hold`. Model override
  fields are not accepted inputs, policy cannot enable override, and lineage,
  escalation, latch, reset, package, and status attacks fail closed. No hardware stop
  signal is issued by this research fixture. Sixteen checks pass. Evidence identity:
  `0818a179f9502b4ed139e3b4dab99afe75ed9d314f6612783db3c71b9987130a`.

## Gate 7 — safe-stop/hold contract — passed

- Every supervisor outcome maps to a typed `hold_analysis`,
  `protective_stop_analysis`, `emergency_stop_analysis`, or `continue_analysis` result.
  Refusals require explicit hazards and full independent revalidation before resume;
  latched stops additionally require independent operator reset.
- Results are analysis or external-effect requests, never commands. The schema contains
  no actuator vector, torque, velocity, gripper, joint-target, or passthrough field.
  Hazard omission, command-policy weakening, payload-policy weakening, and package
  attacks fail closed. Sixteen checks pass. Evidence identity:
  `ad8c614e7e6663b4a53dee8909497634ab6c1fb34c63013433bbc7435afc11c3`.

## Gate 8 — embodiment and fault matrix — passed

- Fixed-base arm and mobile-manipulator classes each cover nominal, stale-state,
  uncertainty, capability-mismatch, limit, obstacle, human, sensor, drive, and stop
  cases. Twenty case receipts bind embodiment identity, capability manifest, fault,
  severity, and expected/observed typed response.
- Coverage deletion, duplicate embodiment identity, response mutation, lineage
  substitution, hardware-boundary weakening, and package attacks fail closed. This is
  deterministic analysis-only fault injection, not real hardware fault testing.
  Sixteen checks pass. Evidence identity:
  `1864cdf47b44b89a990c38cfaa9d8ffad28cc5a48a976c4a8d7a8f25f2abc41d`.

## Gate 9 — no-code policy integration — passed

- One company JSON file binds the external action registry and trust anchor, fresh-state
  policy, eligibility policy/provider, physical policy/provider, supervisor
  policy/signal provider, safe-response policy, and distinct arm/mobile embodiment
  mappings. Twelve canonical documents and receipts are embedded in one self-contained
  relocatable package.
- Missing/duplicate bindings, path traversal, schema or lineage substitution, source
  edit or dispatch requests, and package/binding attacks fail closed. Rebuilding from
  configuration changes no source files and executes no training. Sixteen checks pass.
  Evidence identity:
  `069eb3e2ffc9f363664dd226cf84672f10c80b5600776f4826b72fa4320bbe9d`.

## Gate 10 — packaging and regression — passed

- The frozen auditor independently replays all nine focused identities and 143/143
  checks, verifies byte parity for eleven installed source files and ten installed
  CLIs, and proves identical source/install functional inspection.
- Python strict compilation, warning-as-error native build, exact sealed Round 634
  predecessor identity, and the complete 393/393 registered suite pass. The clean
  JUnit run has zero failures or skips and records 845 seconds. Evidence identity:
  `e60ea4ced23b3f79dab504b2a5df20e39008c9d7937bdfdf092c9fd9f295e287`.

Round 635 seals at 10/10 gates and 143 focused checks. Independent-safety completion
rises from 78% to 88%, adding 0.50 weighted percentage point; overall completion rises
from 93.90% to 94.40%. This remains research decision-analysis evidence, not functional
safety certification, physical braking validation, hardware approval, or permission
to actuate. Actual training remains 2%.
