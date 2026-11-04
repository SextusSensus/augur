# Round 641 Executable No-Code Training Runner Progress

Status: sealed; 10/10 gates passed; no score awarded  
Overall completion: 94.40% (94% shorthand)  
Actual training: 2%  
Repository external training executed: false  
Hardware dispatch: false

The opening audit confirms that Round 640's job package is compile-and-preflight-only:
its `RUN.txt` names `run_platform_owned_training_job.py`, but no executable runner is
installed. Round 641 will implement that missing platform-owned runtime while keeping
external data, explicit authorization, blind evaluation, hardware, and deployment
claims separate.

## Gate 1 — explicit external execution authorization — passed

- A platform-owned request binds the exact Round 640 seal, runner identity, external
  dataset path/content hash/byte count, optimizer-step ceiling, microbatch and
  accumulation bounds, deterministic seed, device, and safe relative output path.
- Optimizer steps, checkpoint writes, and blind-test access require an exact explicit
  consent phrase, identified requester, and UTC acceptance time. Authorization never
  grants network, hardware dispatch, deployment, or physical actuation authority.
- The repository template stops with three actionable blockers: missing dataset,
  missing external declaration, and missing explicit authorization. A temporary
  content-bound external probe reaches `authorized_for_bounded_external_execution`
  but deliberately performs zero optimizer steps.
- Dataset substitution, fixture-as-external claims, changed consent, excess steps,
  output traversal, hardware escalation, and package tampering fail closed. CLI and
  deep relocation pass.
- All 16/16 checks pass. Authorization identity:
  `ef1328391932d72b90075df8ddb8444f87ef5b3aa29a84197d7d0f06ecbbdd8d`.
  Evidence identity:
  `a0b205561d15a3051805072ea358f75e638f309f9c0498003ce95165f437efc9`.

Gate 1 proves the start boundary only. It consumes no dataset rows for training,
executes no backward or optimizer call, writes no checkpoint, and performs no external
evaluation or hardware action.

## Gate 2 — external dataset intake and content binding — passed

- The platform validates a complete paired-intervention trajectory document with exact
  SI semantics, finite histories/actions/targets, horizons 1/4/8, two distinct causal
  branches per group, and explicit masks.
- Train, validation, calibration, and test roles must all exist. Causal-group, episode,
  environment, session, and source identities are pairwise disjoint across roles.
- Test targets are removed from the training-visible intake and replaced by exact
  per-branch commitments. Non-test targets remain available only to their declared
  lifecycle roles.
- The intake is bound to Gate 1's exact authorization and dataset bytes. Role leakage,
  causal collapse, nonfinite values, unit changes, authorization substitution, and
  package tampering fail closed. CLI and relocation pass.
- All 16/16 checks pass. Intake identity:
  `db7e8e1ba4ec4c6a4d19938d654bc5fc84d5360f0093dec71d39bf16a71dd277`.
  Evidence identity:
  `dc02cb5609fc5d30273cd0199e5cbafec99bcc6401839223f8a780efb946457a`.

The successful dataset is an isolated contract probe and is explicitly not claimed as
authentic external evidence. Gates 1–2 pass 32/32 checks with zero training rows,
optimizer steps, checkpoint writes, external evaluation, or hardware action.

## Gate 3 — deterministic role split and streaming sampler — passed

- Exact train, validation, calibration, and test partitions are materialized from the
  validated intake. Only whole two-branch causal groups are optimization sampling
  units; no branch can cross a lifecycle boundary.
- Epoch permutations are deterministically derived from the signed job seed. The
  microbatch group capacity and gradient-accumulation count come from the exact Gate 1
  authorization rather than user sampler code.
- The hash-bound sampler state records epoch, cursor, draw count, epoch-order digest,
  and last group. Interrupted-plus-resumed draws are byte-identical to uninterrupted
  draws.
- Validation/calibration/test draws, exposed test targets, state or authorization
  substitution, and package tampering fail closed. CLI and relocation pass.
- All 16/16 checks pass. Sampler plan:
  `5a1058f4c8efc84695032c86179284ab8a1d22ebb98c65a0cd2d466428d2e3e2`.
  Evidence identity:
  `4c0d3f055093056c229a54e45e264f2ec02341a27b5fe3140439cdcc15297a61`.

The authorization identity was corrected to depend on dataset content rather than its
temporary absolute path; two complete Gate 1–3 replays now produce identical evidence
bytes. Gates 1–3 pass 48/48 checks with zero training draws or optimizer steps.

## Gate 4 — bounded optimizer-step executor — passed

- The actual 539,698-parameter recurrent model consumes the two sampler-authorized
  causal groups, computes all seven frozen losses, and produces finite full-model and
  protected-objective gradients.
- The 64-sweep cyclic half-space projection preserves nonnegative directional dots for
  state accuracy, horizon drift, uncertainty, and counterfactual effect. Gradients are
  assigned back to exact parameter shapes, clipped, and passed through AdamW at the
  exact first warmup learning rate `3e-7`.
- One disposable contract-probe step changes the full parameter digest, materializes
  optimizer state, and advances the sampler by exactly two whole causal groups. The
  resulting weights are deliberately discarded and no checkpoint is written.
- Missing authorization, tampered sampler state, tensor/draw mismatch, package
  tampering, and relocation errors fail closed. CLI parity and byte-identical replay
  pass.
- All 16/16 checks pass. Step probe:
  `72491014361edb12bc8ada423183a27836d03d9ce025a6200c176aa861d9e168`.
  Evidence identity:
  `9ae7a17d6b66239b97b768024119312a664ecf96f7aca9233d6bdcd95a5c9596`.

The probe counter is one and the authentic external optimizer-step counter remains
zero. Gates 1–4 pass 64/64 checks; actual external training, learned-quality evidence,
checkpoint promotion, evaluation, and hardware action remain absent.

## Gate 5 — atomic post-step checkpoint and exact resume — passed

- After the first bounded probe step, model and AdamW tensors are written as
  SafeTensors. Optimizer hyperparameters, sampler cursor, scheduler position, and CPU
  RNG state are stored as non-executable JSON under temporary-directory atomic commit.
- The checkpoint binds the Round 640 initialized checkpoint as parent, sequence one,
  optimizer step one, Gate 1 authorization, Gate 3 sampler plan, Gate 4 step identity,
  every payload hash, and exact model/optimizer digests.
- A two-step uninterrupted path and a step-checkpoint-restore-step path end with exact
  equality of model digest, optimizer digest, sampler state, and before/after losses.
- Rollback, authorization substitution, payload tampering, nonfinite tensors, and
  incomplete manifests fail closed. Rebuilding the checkpoint produces identical
  bytes for all seven files.
- All 16/16 checks pass. Checkpoint:
  `2d88be9bc3d0d086c92794547ea7a53e384c74b1e4797e613b4b800e985e18f6`.
  Final resumed parameter digest:
  `ca6af46afc8fa1d6165d28fdb018e3110d6a1c5043768a400c1ab2c22a1e9576`.
  Evidence identity:
  `7db14490b41c5787f9205caace2b2670109af904a0063ae52609c135ce79f286`.

The checkpoint and two optimizer steps are disposable contract probes. Authentic
external optimizer/checkpoint counters remain zero. Gates 1–5 pass 80/80 checks with
no learned-quality, external-evaluation, deployment, or hardware claim.

## Gate 6 — validation selection and early stopping — passed

- The Round 641 loss now supports arbitrary positive causal-group counts rather than
  inheriting Round 640's fixed two-group fixture shape. Exact two-group behavior and
  checkpoint replay are preserved; one-group validation and four-group optimization
  loss probes are finite.
- Frozen checkpoint candidates are evaluated only on the exact validation partition.
  Train, calibration, and test metrics are forbidden for selection, and blind-test
  targets remain unopened.
- A preregistered minimum-loss policy applies `1e-9` minimum improvement, two-evaluation
  patience, and earliest-sequence tie breaking. The probe correctly selects sequence
  one and stops after two later non-improvements.
- Role/group substitution, nonfinite metrics, mutable candidates, reordered sequences,
  policy changes, and package tampering fail closed. CLI and relocation pass.
- All 16/16 checks pass. Selection identity:
  `916eac60346004deac8e4ec7309f0cb29272440e563796ef6c91fcafbb898667`.
  Evidence identity:
  `f0f10873bd79873846f6d704182f965174075c9cab1578a778d13c311194a5fd`.

Gates 1–6 pass 96/96 checks. Candidate metrics remain contract probes rather than
authentic external learned-quality evidence; test targets, hardware, and deployment
remain untouched.

## Gate 7 — post-freeze calibration and blind test — passed

- The evaluator enforces six ordered events: selected-checkpoint freeze, calibration
  evaluation, calibration freeze, blind prediction commitment, one-time test target
  opening, and final metric computation.
- Six calibration branch/horizon rows fit a frozen multiplicative uncertainty factor
  of `1.25` using only the calibration partition.
- Both test branches commit state, event-probability, and uncertainty predictions
  before their exact target commitments are opened. The test opens once and produces
  finite state RMSE, event Brier, and calibrated coverage.
- Lifecycle reordering, calibration/test role leakage, post-commit prediction changes,
  target substitution, repeated opening, post-selection model updates, and package
  tampering fail closed. CLI and relocation pass.
- All 16/16 checks pass. Evaluation identity:
  `b4ee75b3469d1cc9d70da51e63e9305db30a1ed3576d9edd017b6391ada59485`.
  Evidence identity:
  `dc5386578ec51d09ef1eda490e02c6cd7d62b03cbf4880f102ccc1f0aa76d5a1`.

Gates 1–7 pass 112/112 checks. The lifecycle and metrics are contract probes; no
authentic external evaluation, learned-quality claim, deployment, or hardware action
is recorded.

## Gate 8 — signed non-executable export and status — passed

- The selected probe checkpoint is exported as SafeTensors plus a model card,
  evaluation summary, signed export record, and artifact manifest. No Python, pickle,
  optimizer, scheduler, sampler, or RNG payload enters the inference package.
- The export binds the exact checkpoint and all seven upstream evidence identities.
  A deterministic development Ed25519 signer covers the canonical export record and
  the public key verifies independently.
- Model/evidence/checkpoint/signature substitution and artifact tampering fail closed.
  Source CLI, relocation, and byte-identical rebuilds pass.
- The model card and signed record both force readiness status
  `contract_probe_not_deployable`; prohibited claims include authentic external
  training/evaluation, hardware validation, deployment, and physical actuation.
- All 16/16 checks pass. Export identity:
  `1de25164c03ea684771180be12aacf31af7051a3b9292cb9fccf50c8d7386f49`.
  Evidence identity:
  `85464995d4f679eeab1284702db729281ba20f65558e103384349754c67cf9c0`.

Gates 1–8 pass 128/128 checks. This proves signed inference packaging and honest
status propagation, not trained quality or deployment eligibility.

## Gate 9 — independent executable-runner acceptance — passed

- The audit independently verifies all eight upstream evidence identities and the
  signed export package.
- All eleven implementation requirements pass: authorization, external intake,
  deterministic sampler, bounded projected-gradient execution, exact checkpoint
  resume, arbitrary microbatches, validation selection, post-freeze blind lifecycle,
  signed non-executable export, zero user callbacks, and non-escalating probe status.
- All eight external-journey requirements remain false: authentic independent data,
  independent non-developer completion, authentic optimizer execution and checkpoint
  selection, authentic blind evaluation, production signing/release review,
  deployable readiness, and hardware validation.
- Evidence, status, verdict, export, and package tampering fail closed. CLI,
  relocation, and byte-identical replay pass.
- All 16/16 checks pass. Acceptance identity:
  `40e5b9782978e47c3178af08e943993f30a7d5c6bd1021029c9ba14c9d278333`.
  Evidence identity:
  `a19ebd35b43f340034f7b9d99ce9cba180504197660bb2052bfd268355dd32c4`.

Gates 1–9 pass 144/144 focused checks. The implementation verdict is
`executable_no_code_runner_ready_external_execution_required`; the full journey remains
`not_accepted_external_execution_missing`.

## Gate 10 — packaging and complete regression seal — passed

- The seal revalidates all nine upstream canonical evidence identities and replays all
  144/144 focused checks.
- Eleven installed Python source files and eight installed CLIs match their repository
  bytes. Source and installed functional digests agree, every installed CLI compiles,
  and a fresh warnings-as-errors native build passes.
- The exact sealed Round 640 predecessor remains valid. The complete registered suite
  passes 438/438 tests with zero failures, errors, or skips in 1,825.40 seconds.
- The seal distinguishes two disposable contract-probe optimizer steps and one probe
  checkpoint write from zero authentic external optimizer steps, zero authentic
  external checkpoint writes, and zero authentic external evaluation.
- Hardware dispatch, deployment, actuation, and physical execution authority remain
  false. The implementation is executable, but the external training journey remains
  unaccepted.
- Gate 10 evidence identity:
  `a32c3010ede3c46d08778b0178e5cda59bed6c29cfe4e9126d33da2b1dd85396`.

Round 641 seals at 10/10 gates. Overall research-to-product completion remains 94.40%
and actual training remains 2% because no authentic external dataset has been trained,
blindly evaluated, promoted with production signing, or validated on physical hardware.
