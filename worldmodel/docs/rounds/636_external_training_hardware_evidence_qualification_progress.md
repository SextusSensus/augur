# Round 636 External Training and Hardware Evidence Qualification Progress

Status: sealed; 10/10 gates pass; no score awarded  
Overall completion: 94.40% (94% shorthand)  
Actual training: 2%  
Repository hardware dispatch: false  
Physical execution authority: false

## Gate 1 — external run submission intake — passed

- A development Ed25519 signature authenticates company, run, model family,
  checkpoint, two embodiments, nine required artifact roles, claims, and authority.
  The initialized checkpoint manifest and recipe are receipted; training, validation,
  calibration, test, simulator, hardware, and stop/braking evidence remain explicitly
  missing.
- Initialized-training forgery, self-promotion, self-certification, artifact hash,
  path traversal, duplicate role, dispatch request, trust substitution, and package
  attacks fail closed. The fixture remains non-production trust and returns
  `additional_evidence_required`. Sixteen checks pass. Evidence identity:
  `ee53fd027be339c00f2e6556187042e5666b4cce38c8261ff02da9511d187fce`.

## Gate 2 — checkpoint and training lineage — passed

- The authoritative checkpoint inspector recomputes the SafeTensors, normalization,
  optimizer, sampler, metrics, recipe, bundle, run, parent, sequence, and state
  receipts. Sequence 0, zero optimizer/scheduler steps, zero training rows/backward
  calls, and the empty metrics receipt classify the fixture as `initialized_fixture`.
- Trained relabeling, contradictory claims, checkpoint substitution, metadata/model/
  metrics/status mutation, and qualification package attacks fail closed. The result
  remains `additional_training_evidence_required`. Sixteen checks pass. Evidence
  identity: `1ae5ac4a73dd45aea9bb04af0c65a9584874c8d6bfa043359c09e1e2f10bd86a`.

## Gate 3 — held-out role isolation — passed

- Seven roles are explicit: train, validation, calibration, test, simulator,
  hardware, and safety. Only train may expose targets and update weights; only
  validation may select a checkpoint. Every held-out role hides targets.
- Causal group, episode, environment, session, intervention, and source identities
  are pairwise disjoint. The existing four-role dataset is honestly marked as an
  internal fixture; simulator, hardware, and safety evidence remain missing. Leakage,
  role duplication, authority mutation, missing-role claims, and package tampering
  fail closed. Eighteen checks pass. Evidence identity:
  `f416f6dbc2d56eb1b918867dbe2d17476e9a49af018f401bfcaa70dafc1f0ce3`.

## Gate 4 — held-out dynamics evaluation — passed

- Five metric families and thirteen thresholds are preregistered. The evaluator
  independently recomputes the available test-fixture state, event, and constraint
  metrics from the target-hidden request, prediction submission, and evaluator-owned
  targets, then matches the immutable published report.
- Counterfactual and long-horizon evidence remains explicitly missing, and the
  initialized analytic fixture fails its constraint threshold. Threshold changes,
  metric omission, target disclosure, aggregate-only acceptance, missing-evidence
  relabeling, report forgery, cross-role use, and package tampering fail closed.
  Nineteen checks pass. Evidence identity:
  `5ec46ed58a707378b77242e6ae956f3a0fd34d24bc4c4a06e7b48fdaae24fa82`.

## Gate 5 — calibration and support evidence — passed

- Seven statistical methods and eight immutable thresholds cover epistemic and
  aleatoric uncertainty, split-conformal coverage, reliability, distribution shift,
  neighborhood support, and one-sided constraint risk. Evidence is required globally
  and by embodiment, horizon, contact regime, and event type.
- The initialized, incomplete lifecycle correctly exposes no measurements. The same
  contract accepts a complete synthetic contract probe only when every external
  stratum is present and blocks progression when one stratum fails. Threshold/method,
  stratum, missingness, lifecycle, authority, numeric-domain, and package attacks fail
  closed. Seventeen checks pass. Evidence identity:
  `ef850c6a317d7f2e03ac1f7645811b5b0426ba3fe68be8965255fdea96e34f60`.

## Gate 6 — paired simulator/hardware traces — passed

- A reusable pair contract aligns simulator and hardware samples by episode, action
  receipt, sample index, common monotonic clock, canonical world frame, and SI units.
  It independently computes position/velocity RMSE and maxima, contact mismatch, and
  maximum clock skew against five preregistered thresholds.
- The repository accepts zero hardware pairs today. A ten-sample synthetic contract
  probe proves the evaluator can recompute a future pair without counting that probe
  as hardware evidence. Upstream lifecycle, source-receipt, clock, frame, unit, order,
  episode, sample-count, numeric, residual, and package attacks fail closed. Sixteen
  checks pass. Evidence identity:
  `e42ee85d4b11ec054b7ea32280cea6be0600ee8ddf9d72851a2bbea6270762db`.

## Gate 7 — independent stop/braking evidence — passed

- A model/controller-external recorder contract requires nine ordered cases spanning
  stale state, communication, sensor, obstacle, human, limit, drive, protective stop,
  and emergency stop. It independently derives stop latency and braking distance,
  retains initial/residual kinetic energy, and verifies latch, no-self-clear, and
  independent reset behavior against preregistered thresholds.
- No physical stop trials are accepted today. A nine-case synthetic contract probe
  verifies future recomputation without becoming hardware evidence. Upstream lineage,
  recorder identity, category, stop type, event order, energy, receipt, latch/reset,
  threshold, and package attacks fail closed. Sixteen checks pass. Evidence identity:
  `ca0b72e5021cdd32963aec6bae991a373dd2ef9c8f5a822bc6671f843c79126a`.

## Gate 8 — qualification verdict — passed

- A model-external auditor binds all six checkpoint-through-braking qualification
  identities and returns only `reject`, `request_more_evidence`,
  `qualify_simulation_only`, or `recommend_hardware_review`. Simulation-only requires
  the four learned/evaluation gates; hardware review additionally requires paired
  hardware and independent braking evidence.
- The current verdict is `request_more_evidence`, with all six evidence gates open.
  Synthetic contract probes prove the two progressive outcomes, while neither can
  grant deployment or actuation authority. Owner, requirement, verdict injection,
  self-promotion, authority, evidence-domain, and package attacks fail closed. Fifteen
  checks pass. Evidence identity:
  `4ffe8537f69fe81eada11659c78a922a5f54f6f3db769757e9b506899e7f83aa`.

## Gate 9 — no-code company workflow — passed

- One company JSON selects all eight evidence packages and requests validation,
  packaging, offline submission preparation, and gap reporting. The compiler verifies
  every inner receipt/content identity and all parent/evidence joins, embeds the full
  chain, and creates a byte-deterministic relocatable bundle.
- The offline envelope is explicitly prepared but not sent; its report preserves the
  `request_more_evidence` verdict and all six open gaps. Missing inputs, network/endpoint
  escalation, training/hardware/deployment requests, operation omission, cross-lineage
  forgery, content/report tampering, and relocation attacks fail closed. Sixteen checks
  pass. Evidence identity:
  `f48b0e2a050950d394138b641498eec5937f2af7373c36eeab9c48a277f98426`.

## Gate 10 — packaging, installed parity, predecessor, and regression — passed

- The final seal binds the exact evidence identities from Gates 1–9 and independently
  replays all nine focused harnesses. The authoritative focused total remains 149/149.
- Eleven installed Python files and nine installed CLIs match their source bytes; the
  installed company-workflow inspector matches source behavior. Python compilation,
  a strict native build, and exact sealed Round 635 predecessor continuity pass.
- The complete registered regression passes 393/393 tests with zero failures, errors,
  or skips in 823 seconds. Evidence identity:
  `ad16d2fd390b06b7567de3e0da229665e8e716acfd0a505b320e7977654260ef`.

Round 636 is sealed at 10/10 gates. No score is awarded: no external trained
checkpoint, held-out report, calibration report, paired hardware trace, or independent
braking evidence has been accepted, and the current verdict remains
`request_more_evidence`.
