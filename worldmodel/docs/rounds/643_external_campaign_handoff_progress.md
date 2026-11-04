# Round 643 External Training Campaign Handoff Progress

Status: sealed at 10/10 gates  
Date: 2026-08-19  
Entry completion: 94.40%  
Current completion: 94.40%  
Actual training: 2%

## Gate 1 — campaign declaration and readiness receipt — passed

- A strict campaign declaration binds the exact Round 642 seal, campaign owner,
  independent evaluation owner, exact dataset path/hash/bytes, license, provenance,
  bounded compute settings, explicit training/checkpoint/blind-test consent, and a
  zero-physical-authority envelope.
- The checked-in template is blocked by default and reports actionable gaps. The
  compiler performs zero optimizer steps, checkpoint writes, blind-target openings,
  network operations, hardware dispatch, deployment, or physical authorization.
- A structurally complete declaration becomes `handoff_ready_unverified`. It cannot
  self-label its run or weights as authentic evidence; external execution and
  independent receipts remain required.
- Seal substitution, traversal, hash mismatch, repository-fixture promotion,
  identical campaign/evaluation ownership, authority escalation, and unknown fields
  fail closed. The readiness receipt is deterministic and content-bound.
- All 16/16 focused checks pass. Registered test #448 passes. Evidence identity:
  `e600d386d38594b0c02a0efa9024bec09b1d51affa33caddbf14c75a8ea8860a`.

No percentage is awarded. This gate makes the external handoff precise but does not
provide an external dataset owner, execute training, evaluate learned quality, or
validate hardware.

## Gate 2 — dataset provenance and physical-semantic qualification — passed

- A second strict declaration binds the Gate 1 readiness receipt to the exact causal
  trajectory dataset, license evidence, collection method and interval, legal basis,
  coordinate frame, monotonic timebase, SI units, normalized action semantics,
  embodiment manifest, and independent blind-test custody.
- The live Round 641 dataset validator recomputes four-role coverage, five-key
  train/validation/calibration/test isolation, paired interventions, finite states and
  actions, masks, horizons, and fixed state/action semantics.
- License and embodiment support files are content-addressed. Dataset, campaign, and
  qualification hashes must agree exactly; relative paths cannot escape the campaign
  workspace.
- A passing record is only `qualified_for_external_execution_handoff_unverified`.
  It performs zero optimizer steps, checkpoint writes, target openings, hardware
  dispatch, or evidence promotion.
- Lineage, license, embodiment, frame, custody, and path attacks fail closed. All
  16/16 focused checks and registered tests #448–449 pass 2/2. The CLI imports and
  launches from a fresh install with no caller `PYTHONPATH`.
- Qualification identity:
  `20ae72247436d16830d20f78e3ce07d59c1585aa6df1988fb48bdbfa05d8af88`.
  Evidence identity:
  `854003c991cbedd3b16ead71415cd94cc6f6b7ff6dabf157eb875b951589fb56`.

Gates 1–2 pass 32/32 focused checks. Overall completion and actual training remain
94.40% and 2% respectively.

## Gate 3 — compute and resource execution envelope — passed

- Gate 2 now commits the exact campaign owner, independent evaluator, and requested
  maximum steps, microbatch size, accumulation, and device so downstream resource
  declarations cannot silently substitute execution settings.
- A strict compute envelope binds that qualification receipt, an owner-attested
  CPU/CUDA device, count and memory, resource provider, content-addressed software
  lock, wall-time/storage/thread caps, deterministic seed/algorithms, and precision.
- Transparent lower bounds are recomputed from 539,698 model parameters: parameter
  bytes, four-state training storage, activation reserve, checkpoint storage, and a
  conservative device-specific wall-time estimate. Insufficient declarations block.
- The compiler does not probe, reserve, allocate, or execute the declared device.
  Owner attestation therefore remains `resource_envelope_ready_unverified`, not
  verified compute, authentic training, deployment, or hardware evidence.
- Gate 2/qualification/software/owner/device/authority substitutions fail closed.
  All 16/16 Gate 3 checks pass; tests #448–450 pass 3/3 and the installed CLI launches
  without caller `PYTHONPATH`.
- Compute envelope identity:
  `d4131abf42fc5c6e800e858da8d79170073015fafd971f077eb661a4220fd74c`.
  Evidence identity:
  `6dabe80bb215a09c711973e5797d69527032a924bed8d37e8271a7c562a3c5f7`.

Gates 1–3 pass 48/48 focused checks. No product percentage or authentic-training
percentage is awarded.

## Gate 4 — evaluator-owned blind reservation and target custody — passed

- An evaluator-owned reservation binds the exact Gate 3 compute envelope and names an
  evaluation owner/custodian that must differ from the campaign training owner.
- Sorted unique cases cover both reference embodiments and free-motion, contact, and
  obstacle regimes. Each exposes only an input digest and target commitment; target
  values, files, and paths are forbidden from the reservation and receipt.
- The evaluator reserves exactly one future target opening after the prediction
  deadline. Training, network, hardware, deployment, and physical authority remain
  false.
- An arbitrary evaluator-provided Ed25519 key verifies the exact reservation bytes.
  Because no production trust anchor has accepted that key, the receipt honestly says
  `blind_reservation_verified_untrusted_external_signer`.
- Lineage substitution, same-owner custody, target disclosure, unknown target paths,
  and signature tampering fail closed. All 16/16 Gate 4 checks pass; tests #448–451
  pass 4/4 and the installed CLI launches without caller `PYTHONPATH`.
- Blind reservation receipt:
  `0106df44f48dcc5d86996e978bb390da9070a6b27bfb39725935ce266ca005a5`.
  Evidence identity:
  `baa8449357881485794b79a22f87cdf9cd8145aaaf1f05b95335ba13afe1bd1f`.

Gates 1–4 pass 64/64 focused checks. Zero targets have been opened and no external
evaluation, training, allocation, or hardware action has occurred.

## Gate 5 — signed external execution authorization handoff — passed

- The campaign owner signs exact authorization bytes with Ed25519. The record binds
  Gate 4, the qualified compute envelope, evaluator reservation, distinct owner roles,
  bounded execution limits, authorization/expiration times, and exact external-
  candidate job bytes.
- The referenced job must pass the live Round 642 job validator and use
  `external_candidate`; a contract probe cannot be authorized through this handoff.
- Optimizer steps, checkpoint writes, and blind prediction submission may be approved
  only within the exact qualified limits. Target access remains false, as do network,
  hardware dispatch, deployment, and physical execution authority.
- The arbitrary owner key verifies cryptographically but remains non-production-
  trusted. The receipt is therefore `external_execution_authorized_untrusted_owner_key`
  and cannot count as an executed or authentic run.
- Lineage, limit, target-access, job, ownership, and signature substitutions fail
  closed. All 16/16 Gate 5 checks pass; tests #448–452 pass 5/5 and the installed CLI
  launches without caller `PYTHONPATH`.
- Execution authorization receipt:
  `466830591d185cd06aa86b8bcdd0a416a92e8230f37eac164653e00fc59081da`.
  Evidence identity:
  `8d73aec7f6aa37fcb12ee7b68fa4d599d80ffca075eef747e862b0348852e49f`.

Gates 1–5 pass 80/80 focused checks. Authorization has become exact and inspectable;
execution counters remain zero.

## Gate 6 — external-run receipt and checkpoint-lineage intake — passed

- A returned run receipt binds Gate 5 authorization, campaign owner, lifecycle times,
  completed steps, consumed examples, checkpoint parent/sequence, optimizer state,
  run log, evidence origin, and zero physical authority.
- The intake parses SafeTensors directly: header length and JSON, dtype, shapes,
  byte offsets, non-overlap, tensor byte sizes, and total parameter count are checked.
  The accepted structural fixture contains all 539,698 model parameters.
- Optimizer state must be non-executable JSON and its completed-step counter must
  equal the signed receipt. The JSONL run log must terminate at the same step.
- Job authorization limits cap the returned step count. Checkpoint, optimizer, and log
  hashes/byte sizes are recomputed from workspace-confined relative paths.
- The owner Ed25519 signature verifies, but the repository fixture origin and
  non-production key force `external_run_structurally_valid_unverified` and
  `authentic_external_training_accepted: false`.
- Step escalation, missing parent lineage, checkpoint mutation, and signature mutation
  fail closed. All 16/16 Gate 6 checks pass; tests #448–453 pass 6/6 and the installed
  CLI launches without caller `PYTHONPATH`.
- External run intake identity:
  `9bb0101e147f8f27cd4f522b87b7a398613b807ce9f9cf267b10f2f253cea586`.
  Evidence identity:
  `c19cea7d4f54c02c400846351dd2d5992ca06c0610c9042622da73043c94afc2`.

Gates 1–6 pass 96/96 focused checks. This gate proves intake mechanics with a complete
fixture checkpoint; it does not prove that an external party trained the model.

## Gate 7 — independent learned-quality evaluation request — passed

- The request binds the exact Gate 6 external-run intake, Gate 4 evaluator-owned blind
  reservation, checkpoint digest, sorted blind cases, independent evaluator, request
  time, and prediction deadline.
- The prediction surface is frozen before any target opening: six physical-state
  components, horizons 1/4/8, contact and constraint probabilities, and epistemic and
  aleatoric uncertainty outputs.
- Six metric families and five acceptance thresholds are fixed before evaluation:
  state RMSE, event Brier score, long-horizon drift, uncertainty calibration,
  counterfactual direction agreement, and shift robustness.
- Predictions must be committed before the sole permitted target opening. Model
  updates after opening are forbidden. Training, deployment, hardware dispatch, and
  physical execution authority remain false.
- The evaluator's Ed25519 signature verifies, but the development key has no production
  trust anchor. The receipt therefore remains
  `independent_evaluation_requested_untrusted_evaluator_key`.
- Threshold escalation, post-opening update permission, lineage substitution, and
  signature tampering fail closed. All 16/16 Gate 7 checks pass; tests #448–454 pass
  7/7, the strict MSVC build passes, all 454/454 registered tests pass, and the fresh
  installed CLI launches without caller `PYTHONPATH`.
- Evaluation request receipt:
  `de29e091e06c2b672e8772241929ce916c790b5b715494fa88377149ec5c41df`.
  Evidence identity:
  `cba51756a44aee166f88b50518b1737375f0d3da2617917cd2c2d3527d216dac`.

Gates 1–7 pass 112/112 focused checks. No prediction commitment has been submitted,
zero targets have opened, no metrics have been computed, and no authentic independent
evaluation has occurred. Overall completion remains 94.40% and actual training remains
2%.

## Gate 8 — simulator/hardware evidence request and authority separation — passed

- A campaign-owner-signed request binds the exact Gate 7 evidence and evaluation
  request receipt while naming separate campaign, evaluation, hardware-operation, and
  safety-approval roles.
- The simulator track freezes engine identity/version, sorted scenarios, deterministic
  seeds, timestep, configuration, state/action inputs, predictions, observed rollouts,
  metrics, and execution logs.
- The hardware track freezes robot identities, a minimum trial count, adapter manifest,
  sensor calibration, independent safety supervisor, emergency-stop test, state/action
  inputs, predictions, observed telemetry, and incident log requirements.
- Gate 7 has requested but not performed learned-quality evaluation. Therefore hardware
  eligibility remains false. Simulator execution requires separate authorization;
  hardware requires both a learned-quality pass and independent safety approval.
- The verified development Ed25519 key has no production trust anchor. This is a
  request-only receipt: simulator execution, hardware dispatch, deployment, actuation,
  and physical execution all remain unauthorized.
- Collapsed safety ownership, missing simulation evidence, unsafe timestep, zero-trial
  hardware evidence, fabricated quality approval, authority escalation, lineage
  substitution, and signature tampering fail closed. All 16/16 Gate 8 checks pass;
  tests #448–455 pass 8/8, the strict MSVC build passes, and the freshly installed CLI
  launches without caller `PYTHONPATH`.
- Evidence request receipt:
  `17ce9b033f6c857b0670ffef2e29940595aa08e1362230485738aef0c3de7b85`.
  Evidence identity:
  `0fc09af2bd20b5f4c0931a8e4490b3fe0e18dcffbbd889f746ca8cce2045ae54`.

Gates 1–8 pass 128/128 focused checks. Zero simulator runs and zero hardware trials
have occurred; learned quality, safety approval, hardware eligibility, deployment, and
physical execution remain false. Overall completion remains 94.40% and actual training
remains 2%.

## Gate 9 — zero-code external campaign acceptance journey — passed

- One declarative workflow binds the exact evidence identity and primary receipt for
  Gates 1–8 in strict order, then issues a fixture-only acceptance handoff.
- Nine operations are frozen: verify campaign readiness, dataset qualification,
  compute envelope, blind reservation, execution authorization, run/checkpoint intake,
  independent evaluation request, simulator/hardware evidence request, and finally
  issue the constrained handoff receipt.
- Users supply no code files and no callbacks. The verifier performs no network or
  device access, training, simulator execution, or hardware execution.
- Both established evidence canonicalizations are verified explicitly: canonical JSON
  and the historical canonical-JSON-plus-newline form used by Gate 2. No unconstrained
  or heuristic identity matching is permitted.
- Stage reorder, evidence or receipt substitution, path traversal, operation reorder,
  callback requirement, training escalation, and upstream evidence mutation fail
  closed. All 16/16 Gate 9 checks pass; tests #448–456 pass 9/9, the strict MSVC build
  passes, and the fresh installed CLI launches without caller `PYTHONPATH`.
- Zero-code journey receipt:
  `4645edd1e0b836da973b9d3ea83fa497bf4141a88ee4491a4e94a7c6f533db01`.
  Evidence identity:
  `c5311de074c75d9bafdfbde95bab86df794efde8e11414c66af8b06ba00b5aa1`.

Gates 1–9 pass 144/144 focused checks. The journey proves a no-code, relocatable,
fail-closed handoff over repository fixtures. It does not accept authentic training,
external evaluation, simulator results, hardware evidence, deployment, or physical
execution. Overall completion remains 94.40% and actual training remains 2%.

## Gate 10 — packaging, predecessor preservation, and complete regression — passed

- The frozen seal contract verifies all nine prior evidence identities and replays all
  nine focused harnesses for 144/144 unchanged checks.
- A clean installed tree contains byte-identical copies of nine Round 643 Python
  modules, nine user-facing CLIs, and fourteen declarative templates. Source and
  installed functional digests are identical:
  `015919afc590c338ef8f5a7cda81e4c8e956bf8510452bbf81a37e5bf2e31445`.
- Strict Python compilation and the strict MSVC Release build pass. The complete JUnit
  regression passes 456/456 tests with zero failures, errors, or skips in 539 seconds.
- The sealed Round 642 predecessor remains self-consistent at
  `bc25facffcfafc24d692b9c6472298c40bdfce9e151e7d73da2e9f271d365310`.
- The implementation verdict is
  `external_campaign_handoff_infrastructure_sealed`. The full-product evidence verdict
  remains `not_accepted_authentic_external_training_evaluation_and_hardware_evidence_missing`.
- Gate 10 passes 16/16 seal checks. Evidence identity:
  `f399c0d471c07ca9f56e188e6e699fb846844bff14e9bfdbc0b5d08e7059e94c`.

Round 643 is sealed at 10/10 gates and 160/160 total focused/seal checks. This closes
the external campaign handoff infrastructure, not the complete research-to-product
goal. Overall completion remains 94.40%, actual training remains 2%, and authentic
external training/evaluation, simulator results, calibrated hardware trials, safety
approval, deployment, and physical execution evidence remain absent.
