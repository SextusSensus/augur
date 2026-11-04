# Round 637 Independent Blind Evidence Collection Progress

Status: sealed; 10/10 gates pass; no score awarded  
Overall completion: 94.40% (94% shorthand)  
Actual training: 2%  
Repository hardware dispatch: false  
Physical execution authority: false

## Gate 1 — evaluator-owned challenge issuance — passed

- A development evaluator Ed25519 signature binds the exact initialized Round 636
  candidate submission, four complete cases, two embodiments, contact/free-motion/
  obstacle strata, issue time, prediction deadline, input receipts, and target
  commitments.
- The issued package contains every receipted input but zero target files and zero
  target paths. Case omission/duplication, input/target substitution, nonfuture
  deadlines, candidate-lineage mutation, disclosure/training authority escalation,
  signature/manifest/challenge/input tampering, and relocation attacks fail closed.
- Sixteen checks pass. Challenge receipt:
  `5fe56b186273f9b0a2bdc1893ba45cca1caab1277617c88e57ee8cb9706e7e21`.
  Evidence identity:
  `7aabe5fbe0f76f04e1e5b032e184097677ed8b69c1f3b4f4cd7cdfbfb8c4927d`.

## Gate 2 — blind prediction commitment — passed

- A development company signature commits exactly one typed, finite state/event
  prediction for every issued case. The commitment binds the exact challenge,
  Round 636 submission, initialized checkpoint, company/run, and an in-window time.
- No target content, opening receipt, or replacement link enters the package.
  Missing, duplicate, unissued, malformed, nonfinite, out-of-domain probability,
  late, checkpoint/challenge substitution, target-access claim, replacement/opening
  request, and package-tampering attacks fail closed.
- Sixteen checks pass. Prediction commitment:
  `52bcb3d0f37b09c9d3c8aba97f1f5d48c40a9bb700c9a556dc58482ccfd4f79a`.
  Evidence identity:
  `f7dd6f33db5a08fafe782cce5aaa9a659a9e7d6537d65aa133722b7ee776e3fc`.

## Gate 3 — controlled target opening — passed

- The evaluator opens all four targets only after the challenge prediction deadline
  and after the signed prediction commitment. Every opened byte matches its Gate 1
  commitment and binds the exact input and Gate 2 prediction digest.
- The original prediction package remains byte-identical. Early opening,
  challenge/prediction/evaluator substitution, purpose or authority escalation,
  target hash/path/coverage mutation, and opening/signature/manifest/target tampering
  fail closed.
- Sixteen checks pass. Target-opening receipt:
  `5eba39da9368808442559b9dc868f44cedc86ea63785718221c00d43b22b222a`.
  Evidence identity:
  `91734994c689aa7c45b37b7ecbe7c7cabfb89ffdc92c53dd0ae9da9b7f16b6b7`.

## Gate 4 — independent metric recomputation — passed

- The evaluator independently joins all four immutable prediction/target pairs and
  recomputes position, velocity, orientation, event-Brier, and observed constraint-
  violation metrics. Available synthetic thresholds pass exactly.
- State, event, and constraint families are available; counterfactual and long-horizon
  families are explicitly missing. Missingness forces `additional_evidence_required`
  and blocks simulation and hardware-review qualification.
- Lineage, metric-family omission, threshold-domain, fixture-promotion, training,
  post-hoc threshold, prediction/target, report/signature/manifest, and relocation
  attacks fail closed. Sixteen checks pass. Metric report:
  `7c0462f865bcffba2dd2d4bb73a4a19c576e68677b18bc631d10604f7d271657`.
  Evidence identity:
  `31aaebef58993334da275f6f645e961d6bea58532b7ebcea71c691f60f832d10`.

## Gate 5 — calibration/test lifecycle — passed

- Four cases are frozen into two disjoint calibration and two disjoint test cases.
  Calibration may create only a state-error quantile and event-Brier mean and records
  zero test reads, model updates, checkpoint selections, threshold updates, or recipe
  updates.
- Test opens exactly once after calibration finalization and cannot update the model,
  checkpoint, thresholds, recipe, roles, or calibration object. A five-event receipt
  chain reaches `test_evaluated` without mutation.
- Role overlap/omission/order, undeclared output, quantile, repeated opening, tuning,
  lineage, authority, post-open role, upstream, package, and relocation attacks fail
  closed. Sixteen checks pass. Lifecycle:
  `3c9d726f3d3c9dab6d6738c134812287a7a8a308bedf9844de7bc8b25478b0a8`.
  Evidence identity:
  `738031f2da239aade78fa6d7a762e37ffd545aef3ceec7bfc582719c9a2fcf85`.

## Gate 6 — physical-trial challenge schedule — passed

- The evaluator preregisters four complete simulator/hardware scenario pairs and all
  nine stale-state, communication, sensor, obstacle, human, limit, drive, protective-
  stop, and emergency-stop categories across both embodiments: seventeen trials total.
- A committed seed defines one deterministic non-author-selected execution order.
  Four evaluator-owned motion/safety recorders have no controller or model access.
- Population, recorder, seed, window, lineage, device/dispatch authority, upstream,
  package, and relocation attacks fail closed. Every execution artifact remains
  missing and every trial remains undispatched. Sixteen checks pass. Schedule:
  `dfb1135f00c0e80c26474dae3b55b90b173857b85cc220a4938206cf06e052c6`.
  Evidence identity:
  `60f9aaa9757342a7b7afa14ce0a7dda2316f7c752c6b1b04f278181a84e24ace`.

## Gate 7 — recorder and clock provenance — passed

- All seventeen trials receive immutable expected device, evaluator-owned recorder,
  monotonic nanosecond clock, embodiment frame, SI-unit, calibration, action, reset,
  and raw-log bindings. Every actual capture remains missing and unaccepted.
- A simulator-only synthetic probe proves strict future-capture validation. It cannot
  claim hardware; synthetic probes against hardware contracts fail closed.
- Policy, device/dispatch authority, device/clock/frame/unit/calibration, raw-log,
  timestamp, receipt, model-generation, recorder-independence, hardware-class,
  package, and relocation attacks fail closed. Sixteen checks pass. Contract set:
  `1caa4731cd3b456a5f7aebdec0fce0431b74c9a3e4fe78af6e65613b4d2b1aa9`.
  Evidence identity:
  `298ac9fe17c68f09a90666e1e53cb664c6832ef7b3bfa02915c9e6873cd46592`.

## Gate 8 — independent evidence verdict — passed

- A model-external evaluator binds the exact seven preceding evidence identities and
  independently derives trained-checkpoint, external-evaluation, metric-family,
  lifecycle, paired-hardware, stop/braking, and recorder-completeness facts.
- The current verdict is `request_more_evidence`, with trained checkpoint, external
  evaluation, complete metric families, paired hardware captures, stop/braking
  captures, and verified independent recorders still open.
- Progressive probes can reach only `qualify_simulation_only` or
  `recommend_hardware_review`; deployment or actuation requests force `reject`, and
  no verdict grants authority. Identity, requirement, verdict, fact, authority,
  package, and relocation attacks fail closed. Sixteen checks pass. Verdict:
  `6b60413826d83e4d1fbc1245355bc28894c2db4f00ee8a89fe81c4897750cd2f`.
  Evidence identity:
  `16b5d56d088015e47e183277a7876de80b28a5621855844047e4544299e8f526`.

## Gate 9 — no-code collection workflow — passed

- One JSON binds all eight stage packages, their eight evidence identities, and ten
  verification/package/report operations into a self-contained offline bundle.
- Nested receipts and exact cross-stage lineage are rechecked after deep relocation.
  The bundle reproduces the current `request_more_evidence` verdict and six open gaps
  and remains `prepared_not_sent`.
- Stage population/order/path/identity, evidence, operation, training/network/device
  authority, nested-stage, embedded-evidence, gap/status/manifest, and relocation
  attacks fail closed. No source edits, network, devices, training, or dispatch occur.
  Sixteen checks pass. Workflow bundle:
  `474076dd2ee540e99edbb4740498f8f0201bc181fb86f028bc81f4e2534e5543`.
  Evidence identity:
  `45f3856a0f29e3253d1ddd6f8cefdcb31ba8caf1f22043eccfc274ab8b73fc47`.

## Gate 10 — packaging and regression seal — passed

- The frozen seal binds all nine preceding evidence identities and replays all
  144/144 focused checks.
- Eleven installed Python files and nine installed CLIs match source; installed
  behavior, strict Python compilation, functional parity, and the strict native build
  pass while preserving the exact Round 636 predecessor.
- The complete regression passes 402/402 tests in 837 seconds. Seal evidence identity:
  `7f0e6e19b24cad9896262fb7e7f360e9680d8cb2550703c8f8dbe4736f1f05d2`.

Round 637 is sealed at 10/10 gates with 144/144 focused checks and 402/402 regression
tests. Overall completion remains 94.40% because these are internal protocol fixtures,
not actual external evaluation, trained-checkpoint quality, hardware measurement, or
authority.
