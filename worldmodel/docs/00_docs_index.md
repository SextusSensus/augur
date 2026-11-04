# Documentation Index

## Current experimental frontier — sealed Round 671 negative result

- Active redesign plan: `rounds/672_calibrated_generalization_redesign_plan.md`.
  Round 672 starts from the sealed failures and redesigns multi-step training,
  hierarchical body/task adapters, support-only normalization, horizon-conditional
  uncertainty, bounded task adaptation, and value-free protected schema proofs.
- Round 672 Gate 1 binds the sealed Round 671 failures into nine testable requirements
  with exact mathematical, implementation, acceptance, ownership, and forbidden-
  shortcut fields. All six failures and two retained signals are traceable. It passes
  16/16 with evidence
  `80c6889e32cb79cda82b3e086427e556e29b3b6beae26efd289c01dbf2b6a222`.
  Gate 2 passes 17/17. Public BridgeData/WidowX is support-only because it predates
  the freeze and retains unresolved converted-state semantics. The pinned
  `Isaac-Reach-UR10-v0` source supplies the new task/embodiment route, but protected
  targets do not yet exist: the complete model/policy must freeze before an external
  seed commitment and one-time release. Evidence:
  `d134322341751730ac1fe4ff5a00f16dda257a3f688ba6eabbc01a3fca8ba9ce`.
  Gate 3 freezes the hierarchical shared/native representation contract next.
- Round 672 Gate 3 passes 21/21. It preserves a lossless typed native carrier but
  forbids the shared core from using native slot position as a transfer coordinate.
  Body encoders, task adapters, shared relational dynamics, native decoders, physics
  proposals, support normalization, and controller delay are explicit and separately
  attributable. The new UR10 interface round-trips 25 state/context and six action
  channels exactly. Franka lift adds a 32-state/eight-action task-transfer carrier;
  WidowX remains provisional support-only. Evidence:
  `c429ce3cbc8d92a7de80505531be8f727204c827d90125cbade7ef28a8281d7f`.
- Round 672 Gate 4 passes 21/21. Franka lift isolates fresh-task transfer and UR10
  reach isolates fresh-embodiment transfer. Nine roles commit 224 external slots, but
  no seeds or targets exist. Fourteen value-free source-role witnesses compose into
  one atomic transaction witness; missing target commitments, bad shapes/hashes, and
  partial metric promotion fail before import. Evidence:
  `574a8c81b40b03d5b338e68a864a20786bb5fd9ec855311890f65dec395e6a73`.
  Gate 5 freezes architecture, losses, budgets, ablations, and retry rules next.
- Round 672 Gate 5 passes 24/24. The executable model has 545,540 parameters per
  member and 1,636,620 across the three-member primary ensemble. Its 128-wide
  relational core has no native-slot position embedding; a disposable probe produces
  finite outputs and token/edge permutation equivariance error `2.38e-7`. Multi-horizon
  teacher-forced/closed-loop losses, 46,000 maximum campaign steps, five causal
  ablations, specialists, physics/controller baselines, horizon-axis calibration,
  conjunctive acceptance, and zero retry are immutable. Evidence:
  `ac338f70d5cd2589c408a691bde9eb5f1ff226903d835ed0d726755599515561`.
  Gate 6 may tensorize development roles and execute only the frozen development runs.

- Plan and scientific record: `rounds/669_history_conditioned_decision_learning_campaign_plan.md`
- Progress ledger: `../data/research-to-product-progress.json`
- Gate 11 result: accepted at 12/12 preregistered protected criteria. The hybrid
  selector succeeds on 59.38% of nominal scenes versus 29.17% analytic, and 55.21%
  of latent-physics-shift scenes versus 28.13% analytic, with zero constraint
  violations. It delegates every stress scene to the analytic fallback.
- Evaluation receipt:
  `5a46ea9ea93cc50dd0a8522dd447d30d3f928ef7231d4cc78536475bbccf6ea6`.
- Full simulator replay evidence:
  `129c4ad6659179cf51e74323a109208225ed67b399a5cca7bbeab1af793d5637`.
- Completion seal identity:
  `213fbfc50a82468f38c72411560cbf2076b7bc9542279494a806447bfb8e424a`.
- Overall completion is 97.34% (public shorthand 97%). Real hardware, independent
  physical safety, broader task/robot generalization, and deployment approval remain
  open. Round 670 Gates 1–3 pass 48/48: strict telemetry canonicalization now feeds
  the sealed trained ensemble through a nondispatching proposal boundary, and a
  model-external supervisor independently accepts or vetoes it. Protected evaluation
  remains closed until a named live/HIL stream exists. Gate 5 independently replays
  thirteen process scenarios: nominal accepts, emergency stop holds, and all eleven
  injected faults veto. Gate 6 measures 256 full loops at p50/p95/p99
  `8.27/9.17/10.85 ms`, `119.63 Hz`, exact decision receipts, and full overload veto;
  an independent measurement campaign also passes. The external real/HIL trace
  intake and no-code template now pass 16/16 readiness checks, but no externally
  authenticated submission exists. Ed25519 auditor qualification and deterministic
  role tooling also pass 16/16, while the repository test key is explicitly
  ineligible; protected roles remain unopened. Gates 8–9 are preregistered before
  external data and forbid counterfactual outcome claims for unexecuted live-shadow
  actions. Optional HIL branch qualification also passes 16/16 readiness checks over
  reset repeatability and a precommitted 4,096-branch schedule, but no external HIL
  evidence exists and no outcomes execute. HIL execution/custody tooling additionally
  passes 16/16: private outcomes release only after choices freeze and an eligible
  custodian signs the exact artifact commitment. The protected HIL decision policy is
  now frozen and its simulator-free evaluator passes 16/16 readiness checks, including
  artifact-lineage and unsafe-mode adversarial cases. The complete registered Round
  670 evaluator suite passes 15/15. Gate 10 adds byte-exact, failure-preserving
  protected-evaluation replay readiness and requires the upstream authorization chain
  before external sealing. At the replay checkpoint the Round 670 suite passes 16/16;
  no external
  protected evaluation has run and the round is not sealed. A read-only no-code
  campaign operator now reports the first missing artifact and next command across
  the complete ten-stage external workflow. Its readiness passes 16/16. A new
  one-command protected choice freezer deterministically runs all 256 role-bound
  inputs through the exact ensemble and independent supervisor before outcome release;
  its readiness also passes 16/16. Full raw-chain replay now independently recomputes
  nine signed stages, including all decisions and 4,096 custodied outcomes, with exact
  recorded-byte equality. Its readiness passes 16/16, and the registered Round 670
  local-readiness suite passes 19/19. No genuine external experiment has run.
- Round 671 Gate 1 now binds 622 episodes and 99,880 transitions across six structured
  task families and five domains for protected multi-task/environment generalization.
  Gazebo is benchmark-only; DROID uncertainty and xArm masks remain explicit. Gate 1
  passes 16/16 with evidence identity
  `a158b134a0633c340958c70cd67d028141d783a0379ae1d6e5e3846116b55459`.
  No split or training has opened, and progress remains 97.34%.

# Round 675 fresh nonvisual source freeze

- `rounds/675_fresh_calibration_recovery_plan.md` preserves Round 674's no-retry
  boundary and requires fresh roles before fresh training.
- `rounds/675_maniskill_fresh_source_freeze.md` selects pinned ManiSkill `v3.0.1`
  state/action demonstrations for pick, push, and insertion without visual inputs.
- `../specs/round675_fresh_source_selection.json` freezes 120 task-episode ranks across
  train, calibration, within-domain, stress, and decision roles using an outcome-blind
  SHA-256 assignment.
- The 17/17 pre-value audit evidence identity is
  `ed3398d89d46fc0ab95d3392762c8b6b382599ef8b4a857b474f42528c21246b`.
  No trajectory values have opened; progress remains 97.34%.
- Round 671 Gate 2 freezes seven honest task/goal contracts. Only three expose observed
  physical success and only Panda push permits protected decision evaluation; four
  sources remain prediction-only rather than receiving invented object goals. Gate 2
  passes 16/16 with evidence identity
  `5d0a5788e3377d6f0e96a202c86e8fa9346ae500a752280ad5361059d6565c48`.
  Combined Round 670–671 tests pass 21/21.
- Round 671 Gate 3 adds four reversible typed adapters in a shared 28-value envelope
  without equating coordinates. Task/body descriptors, units, frames, topology, xArm
  masks, DROID uncertainties, and Panda discrete contact survive exact round trips.
  Gate 3 passes 16/16 with evidence identity
  `9378c9024ff20defddda51609b718292364d214d4bf8d076dca64e43f4e8773a`;
  combined tests pass 22/22.
- Round 671 Gate 4 assigns all 622 episodes once across development, calibration,
  whole-task insertion, whole-embodiment xArm, replay, and stress. It distinguishes
  99,880 raw transitions from 99,676 horizon-eligible examples and explicitly disclaims
  historical novelty and cryptographic blindness. Gate 4 passes 16/16 with evidence
  `c91ebc68b5e489eef806fd0205e81c96bee7c57e07e498ec44dbaa3772dd33f1`.
- Round 671 Gate 5 freezes one 17,697-parameter typed-token architecture, a three-member
  primary ensemble, physics-residual and discrete-contact losses, matched baselines, and
  exactly 14,200 maximum optimizer steps. Explicit semantic masks replace descriptor-ID
  assumptions. Gate 5 passes 16/16 with evidence
  `7953be24a398fc2e67683341fba0e0e042ab330de755c146bf02c093e8c967a9`;
  no campaign training or target opening occurs.
- Round 671 Gate 6 binds 36,084 development-only examples in 39 artifacts and trains
  three primary members, one state-only ablation, and three specialists for exactly
  14,200 optimizer steps. All seven checkpoints pass independent inventory, metadata,
  loss, inference, and no-retry checks. Training evidence:
  `26d17254deeb28afa009645d1b05099faab81614b4356eda1004bd2756c28644`.
  Calibration and protected targets remain unopened; progress stays 97.34%.
- Round 671 Gate 7 opens 63 development-calibration episodes once, verifies all three
  historical target commitments, and freezes task-specific conformal and epistemic
  thresholds without changing weights or selecting a checkpoint. All three calibration
  diagnostics beat persistence; Panda contact balanced accuracy is 96.38%. Gate 7 passes
  16/16 with evidence `bdb5d68cf930f7449258752f7bae17f41ae4fe1dcecd7772cdcaeaef43ac132b`.
- Round 671 Gate 8 is rejected without retry. Within-domain prediction beats
  persistence on all three development tasks, but ALOHA and Panda miss uncertainty
  coverage. Zero-shot insertion is slightly worse than persistence and lacks the
  frozen action effect; zero-shot xArm is much worse than persistence and likewise
  lacks action effect. The sole stress opening then fails after target access because
  of a frozen-policy/loader contract mismatch, so partial metrics are not promoted
  and rerun is forbidden. Evidence identities are
  `8ce7947991d7386d143d9c051a89aa95ab258184021c98e4747e0c38574f7a28`,
  `9b765b273547a54c663c356c25c49179c504728b9772b1214951f20dd45c4850`,
  `08d0315883a17b013250fe747e6f7a2132610c748fedc6e2d88fff6712ea5fb6`,
  and `23c26e75dd599a9e0602c49007db040106e55b0834b979be1f30388bc61c8d39`.
  Progress remains 97.34%; only the task-bounded Panda decision gate remains eligible.
- Round 671 Gate 9 is rejected at 5/7. Choices freeze before outcomes across 256 Panda
  scenes and 4,096 candidates, but every 80-step learned rollout breaches the frozen
  uncertainty threshold. The hybrid therefore uses analytic fallback on all scenes,
  remains violation-free, and cannot achieve required nominal improvement. Diagnostic
  raw learned choices are not deployed. Verification passes 17/17 with evidence
  `5e89d5dde943c77d6612eff8906cea9403c336f070c80abfdc5004f43408a37b`.
  Gate 10 packaging, complete replay, and an honest negative-result seal remain.
- Round 671 Gate 10 packages a 261,554-byte rejected research provider, replays all
  fourteen evidence stages and 220 recorded checks, and seals the campaign after
  10/10 gates. Package, replay, and seal evidence are
  `d98e24f95357222bd3be02e5538b7f4a9b08fc1bf389aa2b0ca237c7517cc4e9`,
  `1dd2d40db26549e2abf9dfcc40dcd6b6f83fbdaef2111d1c5df9b7e1248de900`,
  and `49259b406431dfb2eff2d0d6812f3597597e3e66e91c953766386f47a67fe3ff`.
  The accepted capability frontier remains the task-bounded Round 669 Panda decision
  model; Round 671 contributes failure evidence and no percentage increase.

## Previous sealed frontier — Round 663

- Plan: `rounds/663_real_xarm_cross_embodiment_plan.md`
- Progress: `../data/round-663-real-xarm-cross-embodiment-progress.json`
- Status: Gates 1–10 pass 160/160. The immutable real-xArm source and exact historical
  conversion are bound; every structured row passes semantic qualification. Six
  measured pose coordinates remain distinct from two explicitly unavailable padding
  coordinates, and absolute pose commands have a unique 0.3-second response alignment.
  Episode roles are frozen and a shared-layout tensor bundle exists. The experiment
  is fully preregistered; zero-shot calibration fails persistence, triggering exactly
  1,224 adaptation/specialist steps. Held-out opens once: adaptation beats persistence,
  scratch, state-only, action permutation, and horizon-5 persistence, but loses to the
  train-only proportional servo, so the conjunctive claim is rejected without retry.
  An 84,809-byte proposal-only package exposes that rejection and has no dispatch path.
- Gate 1 evidence identity:
  `1518653f21af0b276f9e6a8c33fa11dfe4670225897d80be1a06ed2ace13609d`.
- Gate 2 evidence identity:
  `bcbd2ee5e10d5f38ec909acd33e024c998ce34f80ab9dab7a598c5175648a17f`.
- Gate 3 evidence identity:
  `3ed80c44752f8d011887862a66d01276b7ac2451c432663f78f4f7c21b6d2ae8`.
- Gate 4 evidence identity:
  `e102c9090241e2c0f5c5887989a41bfb8f52b9bcfb21a226223688dae2ba225a`.
- Gate 5 evidence identity:
  `4b56e4999b15129f5dec5c3c1fda61aaebf9daf25ad4f59213a7b3c13ed2caa8`.
- Gate 6 evidence identity:
  `ec09b63db63ac9665389cc404efc5b3f4374461c9e3832d25f7b2f03172a59e5`.
- Gate 7 evidence identity:
  `7b621df651ff48af1bd6a362b3b24b35279866d1c8a71a43bb83f622b56298f9`.
- Gate 8 evidence identity:
  `2483795776ed02f9329390b35ca2509ee8607173baf8bf8ccd325dd73d937240`.
- Gate 9 evidence identity:
  `85c757470b2e113d283ae83a1a277008c1b8321ed60ce97a65ba72f6a301b54b`.
- Gate 10 seal identity:
  `c809ed1024fa4aaf5259566db0bb1421212a4d57fadeecacec6cd05d4ebe1cfb`.
- Overall completion remains 96.59%.

## Latest stopped frontier — Round 662

- Plan: `rounds/662_real_ur5_cross_robot_dynamics_plan.md`
- Progress: `../data/round-662-real-ur5-cross-robot-progress.json`
- Gate 1 contract: `../specs/round662_gate1_external_ur5_source_contract.json`
- Gate 1 source/CLI: `../src/external_ur5_source.py`, `../verify_external_ur5_source.py`
- Gate 1 harness/evidence: `../experiments/662_external_ur5_source_harness.py`, `../data/round-662-external-ur5-source-evidence.json`
- Gate 2 policy/source/CLI: `../specs/round662_gate2_ur5_semantic_trajectory_audit_policy.json`, `../src/external_ur5_semantic_trajectory_audit.py`, `../audit_external_ur5_semantic_trajectories.py`
- Gate 2 harness/evidence: `../experiments/662_external_ur5_semantic_trajectory_audit_harness.py`, `../data/round-662-ur5-semantic-trajectory-audit-evidence.json`
- Current result: Gates 1–2 pass 32/32 and registered tests #631–632. Gate 1 pins a distinct
  real-UR5 source with 1,000 episodes and 97,939 structured frames while excluding all
  video. The original 15-D to converted 8-D state mapping remains unqualified, so the
  gate prohibits split, inference, and training. Gate 2 traces the exact state/action
  conversion and audits all rows, but detects an unexplained signed axis permutation
  contradicting the documented shared base frame. The empirical repair is forbidden;
  semantic training and continuation are false. Gate 1 evidence:
  `f4ce5d9f5aacd74e3c0fa5e7a93eb5774ed0953616790af09aa57f096c527025`.
  Gate 2 evidence:
  `cde709ae006b397efeb94f6f1ec92ea18938ace68c715e66da3014c7f08479e5`.
  Overall completion remains 96.59%.

## Previous sealed frontier — Round 661

- Plan: `rounds/661_real_franka_cross_embodiment_dynamics_plan.md`
- Progress: `../data/round-661-real-franka-cross-embodiment-progress.json`
- Gate 1 contract: `../specs/round661_gate1_external_droid_source_contract.json`
- Gate 1 source/CLI: `../src/external_droid_source.py`, `../verify_external_droid_source.py`
- Gate 1 harness/evidence: `../experiments/661_external_droid_source_harness.py`, `../data/round-661-external-droid-source-evidence.json`
- Gate 2 policy/source/CLI: `../specs/round661_gate2_droid_semantic_trajectory_audit_policy.json`, `../src/external_droid_semantic_trajectory_audit.py`, `../audit_external_droid_semantic_trajectories.py`
- Gate 2 harness/evidence: `../experiments/661_external_droid_semantic_trajectory_audit_harness.py`, `../data/round-661-droid-semantic-trajectory-audit-evidence.json`
- Gate 3 policy/source/CLI: `../specs/round661_gate3_droid_task_role_commitment_policy.json`, `../src/external_droid_task_role_commitment.py`, `../commit_external_droid_task_roles.py`
- Gate 3 harness/evidence: `../experiments/661_external_droid_task_role_commitment_harness.py`, `../data/round-661-droid-task-role-commitment-evidence.json`
- Gate 4 policy/source/CLI: `../specs/round661_gate4_shared_typed_transition_tensorization_policy.json`, `../src/shared_typed_transition_tensorization.py`, `../tensorize_shared_typed_transitions.py`
- Gate 4 harness/evidence: `../experiments/661_shared_typed_transition_tensorization_harness.py`, `../data/round-661-shared-typed-transition-tensorization-evidence.json`
- Gate 5 policy/model/compiler: `../specs/round661_gate5_cross_embodiment_evaluation_policy.json`, `../src/typed_token_dynamics.py`, `../src/cross_embodiment_evaluation_preregistration.py`, `../compile_cross_embodiment_evaluation_preregistration.py`
- Gate 5 harness/evidence: `../experiments/661_cross_embodiment_evaluation_preregistration_harness.py`, `../data/round-661-cross-embodiment-evaluation-preregistration-evidence.json`
- Gate 6 source/CLI: `../src/cross_embodiment_source_training.py`, `../train_cross_embodiment_source.py`
- Gate 6 certificate/harness/evidence: `../data/round-661-cross-embodiment-source-training-zero-shot-certificate.json`, `../experiments/661_cross_embodiment_source_training_zero_shot_harness.py`, `../data/round-661-cross-embodiment-source-training-zero-shot-evidence.json`
- Gate 7 source/CLI: `../src/cross_embodiment_target_adaptation.py`, `../adapt_cross_embodiment_target.py`
- Gate 7 certificate/harness/evidence: `../data/round-661-cross-embodiment-target-adaptation-certificate.json`, `../experiments/661_cross_embodiment_target_adaptation_harness.py`, `../data/round-661-cross-embodiment-target-adaptation-evidence.json`
- Gate 8 source/CLI: `../src/cross_embodiment_heldout_evaluation.py`, `../evaluate_cross_embodiment_heldout.py`
- Gate 8 certificate/harness/evidence: `../data/round-661-cross-embodiment-heldout-evaluation-certificate.json`, `../experiments/661_cross_embodiment_heldout_evaluation_harness.py`, `../data/round-661-cross-embodiment-heldout-evaluation-evidence.json`
- Gate 9 runtime/packager/CLIs: `../src/typed_multiembodiment_provider.py`, `../src/typed_multiembodiment_provider_package.py`, `../package_typed_multiembodiment_provider.py`, `../run_typed_multiembodiment_provider.py`
- Gate 9 certificate/harness/evidence: `../data/round-661-typed-multiembodiment-provider-package-certificate.json`, `../experiments/661_typed_multiembodiment_provider_package_harness.py`, `../data/round-661-typed-multiembodiment-provider-package-evidence.json`
- Gate 10 contract/harness/evidence: `../specs/round661_gate10_packaging_regression_contract.json`, `../experiments/661_packaging_regression_seal_harness.py`, `../data/round-661-packaging-regression-seal-evidence.json`
- Current result: Gates 1–10 pass 160/160 and registered tests #621–630. The pinned MIT
  `lerobot/droid_100` subset contributes six nonvisual files, 100 offline real-Franka
  episodes, 32,212 frames, 47 tasks, and 7-D state/action records at 15 Hz. Three
  video streams are excluded. The exact historical conversion qualifies Cartesian
  pose/Euler/gripper state and Cartesian-velocity/inverted-gripper action semantics,
  while retaining unresolved scale/order limitations. All rows, episodes, transitions,
  tasks, timestamps, terminals, and wrapped angles pass. Gate 2 evidence:
  Gate 3 adds complete, task-grouped train/calibration/held-out/stress commitments
  without materializing targets. Its evidence identity is
  `0d2c2ecaa76be32160a03f09fa54dbcc6d4385b94b6646baf6aa7d5ce91e5a93`.
  Gate 4 compiles 46,077 transitions into a shared typed representation without
  equating unlike coordinates or emitting DROID held-out targets. Evidence:
  `9effec988c3141fab0ed7b0cb7fb3a2ea4e2f7f0cbc7cd36e70cc168ff304f35`.
  Gate 5 freezes the complete falsifiable source-training, zero-shot, calibration,
  adaptation, specialist, ablation, held-out, stress, and negative-transfer protocol.
  Evidence: `ec42729b964846f9c305c13c56a9be059314d075549cc3cd014c5a33fa44f289`.
  Gate 10 replays 144/144 focused checks, passes the complete 629/629 pre-seal
  regression and registered seal #630, and preserves the rejected held-out result.
  Seal: `2e7397211c6cc9defdd625379f48bb2bf31ce7d01fc1a13299095471dcd7886e`.
  Overall completion remains 96.59% because no accepted capability claim was added.

## Previous sealed frontier — Round 660

- Plan: `rounds/660_cross_task_aloha_insertion_transfer_plan.md`
- Progress: `../data/round-660-cross-task-insertion-progress.json`
- Gate contracts/policies: `../specs/round660_gate1_external_insertion_source_contract.json`, `../specs/round660_gate2_insertion_trajectory_audit_policy.json`, `../specs/round660_gate3_cross_task_role_commitment_policy.json`, `../specs/round660_gate4_cross_task_tensorization_policy.json`, `../specs/round660_gate5_cross_task_evaluation_adaptation_policy.json`, `../specs/round660_gate9_task_scoped_provider_package_policy.json`, and `../specs/round660_gate10_packaging_regression_contract.json`
- Scientific modules: `../src/external_aloha_insertion_source.py`, `../src/external_aloha_insertion_trajectory_audit.py`, `../src/external_aloha_insertion_role_commitment.py`, `../src/external_aloha_insertion_tensorization.py`, `../src/cross_task_evaluation_preregistration.py`, `../src/cross_task_episode_conformal_calibration.py`, `../src/cross_task_zero_shot_evaluation.py`, `../src/cross_task_conditional_adaptation.py`, `../src/adapted_aloha_insertion_provider.py`
- Gate harnesses: `../experiments/660_external_aloha_insertion_source_harness.py` through `../experiments/660_packaging_regression_seal_harness.py`
- Package: `../examples/round660_cross_task_insertion/package/`
- Seal evidence: `../data/round-660-packaging-regression-seal-evidence.json`
- Current result: Round 660 seals at 10/10 gates, 160/160 checks, 619/619
  pre-seal tests, and registered seal #620. A distinct insertion task independently
  calibrates the frozen transfer model, exposes negative zero-shot transfer, and then
  accepts one preregistered 380-step adaptation on eight untouched episodes. The
  installed 103,032-byte provider is nonvisual, proposal-only, and task-scoped. Seal:
  `0a97273f849d883b6b174f2b87e3ed48874480423a8f481c11a6ea4b480b4984`.
  Overall completion is 96.59% (public shorthand 97%); cross-robot, real-hardware,
  independent-safety, deployment, and long-horizon superiority remain open.

## Previous sealed frontier — Round 659

- Plan: `rounds/659_external_aloha_joint_dynamics_training_plan.md`
- Progress: `../data/round-659-external-aloha-training-progress.json`
- Gate 1 contract: `../specs/round659_gate1_external_aloha_source_contract.json`
- Gate 1 source/CLI: `../src/external_aloha_source.py`, `../verify_external_aloha_source.py`
- Gate 1 harness/evidence: `../experiments/659_external_aloha_source_harness.py`, `../data/round-659-external-aloha-source-evidence.json`
- Gate 2 policy: `../specs/round659_gate2_aloha_trajectory_audit_policy.json`
- Gate 2 source/CLI: `../src/external_aloha_trajectory_audit.py`, `../audit_external_aloha_trajectories.py`
- Gate 2 harness/evidence: `../experiments/659_external_aloha_trajectory_audit_harness.py`, `../data/round-659-external-aloha-trajectory-audit-evidence.json`
- Gate 3 policy: `../specs/round659_gate3_episode_split_commitment_policy.json`
- Gate 3 source/CLI: `../src/external_aloha_episode_split.py`, `../materialize_external_aloha_episode_split.py`
- Gate 3 harness/evidence: `../experiments/659_external_aloha_episode_split_harness.py`, `../data/round-659-external-aloha-episode-split-evidence.json`
- Gate 4 policy/source/CLI: `../specs/round659_gate4_causal_transition_tensorization_policy.json`, `../src/external_aloha_tensorization.py`, `../tensorize_external_aloha_transitions.py`
- Gate 4 harness/evidence: `../experiments/659_external_aloha_tensorization_harness.py`, `../data/round-659-external-aloha-tensorization-evidence.json`
- Gate 5 policy/source/CLI: `../specs/round659_gate5_training_objective_policy.json`, `../src/external_aloha_training_objective.py`, `../compile_external_aloha_training_objective.py`
- Gate 5 harness/evidence: `../experiments/659_external_aloha_training_objective_harness.py`, `../data/round-659-external-aloha-training-objective-evidence.json`
- Gate 6 source/CLI: `../src/external_aloha_neural_training.py`, `../train_external_aloha_neural_dynamics.py`
- Gate 6 harness/evidence: `../experiments/659_external_aloha_neural_training_harness.py`, `../data/round-659-external-aloha-neural-training-evidence.json`
- Gate 7 policy/source/CLI: `../specs/round659_gate7_checkpoint_calibration_policy.json`, `../src/external_aloha_checkpoint_calibration.py`, `../calibrate_external_aloha_checkpoint.py`
- Gate 7 harness/evidence: `../experiments/659_external_aloha_checkpoint_calibration_harness.py`, `../data/round-659-external-aloha-checkpoint-calibration-evidence.json`
- Gate 8 policy/source/CLI: `../specs/round659_gate8_blind_test_policy.json`, `../src/external_aloha_blind_evaluation.py`, `../evaluate_external_aloha_blind_test.py`
- Gate 8 harness/evidence: `../experiments/659_external_aloha_blind_evaluation_harness.py`, `../data/round-659-external-aloha-blind-evaluation-evidence.json`
- Gate 9 policy/source/CLIs: `../specs/round659_gate9_learned_provider_package_policy.json`, `../src/external_aloha_learned_provider.py`, `../build_external_aloha_provider_package.py`, `../run_external_aloha_learned_provider.py`
- Gate 9 harness/evidence/package: `../experiments/659_external_aloha_learned_provider_harness.py`, `../data/round-659-external-aloha-learned-provider-evidence.json`, `../examples/round659_external_aloha_training/package/`
- Gate 10 contract/harness/seal: `../specs/round659_gate10_packaging_regression_contract.json`, `../experiments/659_packaging_regression_seal_harness.py`, `../data/round-659-packaging-regression-seal-evidence.json`
- Current result: Round 659 seals at 10/10, 160/160, and tests #601–610. The exact
  external simulated ALOHA source is content-bound without video; all structured
  trajectories pass schema and continuity audit; and episode-disjoint 35/7/8 roles
  plus blind test-target commitments are frozen. Six external-data neural models
  completed 19,800 optimizer steps; the selected action-conditioned checkpoint
  beats persistence, the train-only servo baseline, and the matched state-only
  ablation on calibration and on all eight held-out episodes. The content-addressed
  learned checkpoint runs through the existing nonvisual transition-provider
  interface with clean-install parity. The 609/609 pre-seal regression passes. Seal:
  `d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e`.
  Overall completion is 96.29%; real hardware, independent safety, broader learned
  generalization, independent calibration, and deployment remain open.

## Previous sealed frontier — Round 658

- Plan: `rounds/658_evidence_bound_physical_law_identification_plan.md`
- Progress: `../data/round-658-evidence-bound-physical-law-identification-progress.json`
- Gate 1 contract: `../specs/round658_gate1_physical_law_identification_contract.json`
- Gate 1 source: `../src/physical_law_identification_contract.py`
- Gate 1 zero-code CLI: `../build_physical_law_identification_contract.py`
- Gate 1 harness: `../experiments/658_physical_law_identification_contract_harness.py`
- Gate 1 evidence: `../data/round-658-physical-law-identification-contract-evidence.json`
- Gate 2 policy: `../specs/round658_gate2_trajectory_evidence_ingestion_policy.json`
- Gate 2 dataset: `../examples/round658_physical_law_identification/structured-trajectory-evidence.json`
- Gate 2 source: `../src/trajectory_evidence_ingestion.py`
- Gate 2 zero-code CLI: `../build_trajectory_evidence_ingestion.py`
- Gate 2 harness: `../experiments/658_trajectory_evidence_ingestion_harness.py`
- Gate 2 result: `../data/round-658-trajectory-evidence-ingestion-certificate.json`
- Gate 2 evidence: `../data/round-658-trajectory-evidence-ingestion-evidence.json`
- Gate 3 policy: `../specs/round658_gate3_interval_residual_construction_policy.json`
- Gate 3 request: `../examples/round658_physical_law_identification/damped-oscillator-residual-request.json`
- Gate 3 source: `../src/interval_residual_construction.py`
- Gate 3 zero-code CLI: `../build_interval_residual_constraints.py`
- Gate 3 harness: `../experiments/658_interval_residual_construction_harness.py`
- Gate 3 result: `../data/round-658-interval-residual-construction-certificate.json`
- Gate 3 evidence: `../data/round-658-interval-residual-construction-evidence.json`
- Gate 4 policy: `../specs/round658_gate4_identifiability_analysis_policy.json`
- Gate 4 source: `../src/identifiability_analysis.py`
- Gate 4 zero-code CLI: `../build_identifiability_analysis.py`
- Gate 4 harness: `../experiments/658_identifiability_analysis_harness.py`
- Gate 4 result: `../data/round-658-identifiability-analysis-certificate.json`
- Gate 4 evidence: `../data/round-658-identifiability-analysis-evidence.json`
- Gate 5 policy: `../specs/round658_gate5_feasible_parameter_contraction_policy.json`
- Gate 5 request: `../examples/round658_physical_law_identification/smooth-parameter-contraction-request.json`
- Gate 5 source: `../src/feasible_parameter_contraction.py`
- Gate 5 zero-code CLI: `../build_feasible_parameter_contraction.py`
- Gate 5 harness: `../experiments/658_feasible_parameter_contraction_harness.py`
- Gate 5 result: `../data/round-658-feasible-parameter-contraction-certificate.json`
- Gate 5 evidence: `../data/round-658-feasible-parameter-contraction-evidence.json`
- Gate 6 policy: `../specs/round658_gate6_hybrid_contact_identification_policy.json`
- Gate 6 evidence fixture: `../examples/round658_physical_law_identification/hybrid-contact-evidence.json`
- Gate 6 request: `../examples/round658_physical_law_identification/hybrid-contact-identification-request.json`
- Gate 6 source: `../src/hybrid_contact_identification.py`
- Gate 6 zero-code CLI: `../build_hybrid_contact_identification.py`
- Gate 6 harness: `../experiments/658_hybrid_contact_identification_harness.py`
- Gate 6 result: `../data/round-658-hybrid-contact-identification-certificate.json`
- Gate 6 evidence: `../data/round-658-hybrid-contact-identification-evidence.json`
- Gate 7 policy: `../specs/round658_gate7_heldout_intervention_validation_policy.json`
- Gate 7 contact cases: `../examples/round658_physical_law_identification/heldout-contact-interventions.json`
- Gate 7 request: `../examples/round658_physical_law_identification/heldout-intervention-validation-request.json`
- Gate 7 source: `../src/heldout_intervention_validation.py`
- Gate 7 zero-code CLI: `../build_heldout_intervention_validation.py`
- Gate 7 harness: `../experiments/658_heldout_intervention_validation_harness.py`
- Gate 7 result: `../data/round-658-heldout-intervention-validation-certificate.json`
- Gate 7 evidence: `../data/round-658-heldout-intervention-validation-evidence.json`
- Gate 8 policy: `../specs/round658_gate8_typed_calibrated_law_revision_policy.json`
- Gate 8 request: `../examples/round658_physical_law_identification/typed-calibrated-law-revision-request.json`
- Gate 8 source: `../src/typed_calibrated_law_revision.py`
- Gate 8 zero-code CLI: `../build_typed_calibrated_law_revision.py`
- Gate 8 harness: `../experiments/658_typed_calibrated_law_revision_harness.py`
- Gate 8 result: `../data/round-658-typed-calibrated-law-revision-certificate.json`
- Gate 8 evidence: `../data/round-658-typed-calibrated-law-revision-evidence.json`
- Gate 9 policy: `../specs/round658_gate9_dynamic_calibrated_law_lifecycle_policy.json`
- Gate 9 sequence: `../examples/round658_physical_law_identification/dynamic-calibrated-law-sequence.json`
- Gate 9 source: `../src/dynamic_calibrated_law_lifecycle.py`
- Gate 9 zero-code CLI: `../run_dynamic_calibrated_law_lifecycle.py`
- Gate 9 harness: `../experiments/658_dynamic_calibrated_law_lifecycle_harness.py`
- Gate 9 result: `../data/round-658-dynamic-calibrated-law-lifecycle-certificate.json`
- Gate 9 evidence: `../data/round-658-dynamic-calibrated-law-lifecycle-evidence.json`
- Gate 10 contract: `../specs/round658_gate10_packaging_regression_contract.json`
- Gate 10 harness: `../experiments/658_packaging_regression_seal_harness.py`
- Gate 10 seal: `../data/round-658-packaging-regression-seal-evidence.json`
- Current result: Gates 1–10 pass 160/160 in registered tests #591–600 with byte-exact
  installed execution. Three trajectories and nine interval transitions carry exact
  units, frames, temporal continuity, provenance, uncertainty, and disjoint
  calibration/validation roles while storage permutations preserve the receipt. Six
  calibration transitions become outward-rounded Newton-law interval constraints;
  the fixture probe is enclosed in all six and validation remains excluded. The
  uncertainty-aware normalized regressor certifies all three parameter directions;
  weak excitation and enlarged uncertainty remain unresolved. Set inversion contracts
  the smooth-parameter prior to 3.61% of its original volume with 83 witnesses while
  preserving outer-enclosure semantics. Six hybrid contact events identify bounded
  friction/restitution while retaining an ambiguous stick/slide mode union. Six
  disjoint held-out smooth/contact interventions are covered at 3.17% of prior
  aggregate prediction width without updating the identified intervals. The typed
  revision then reuses the unchanged Round 657 compiler for five identified
  parameters and contracts five physical consequence widths to 42.59% of the
  declared-prior aggregate. A strict four-event lifecycle freshly loads, updates,
  deletes/abstains, and reloads calibrated revisions. The seal replays 144/144
  scientific checks, verifies installed parity, and passes the 599-test preseal
  regression. Seal identity:
  `ea099195af14bbab682969a4a149fb78eecab8b59803e7b9e779bfa72fd51a40`.

## Previous sealed frontier — Round 657

- Plan: `rounds/657_dimensionally_typed_physical_law_compiler_plan.md`
- Progress: `../data/round-657-dimensionally-typed-physical-law-compiler-progress.json`
- Gate 1 contract: `../specs/round657_gate1_physical_law_compiler_contract.json`
- Gate 1 source: `../src/physical_law_compiler_contract.py`
- Gate 1 zero-code CLI: `../build_physical_law_compiler_contract.py`
- Gate 1 harness: `../experiments/657_physical_law_compiler_contract_harness.py`
- Gate 1 result: `../data/round-657-physical-law-compiler-contract.json`
- Gate 1 evidence: `../data/round-657-physical-law-compiler-contract-evidence.json`
- Gate 2 policy: `../specs/round657_gate2_dimension_dag_validation_policy.json`
- Gate 2 laws: `../examples/round657_physical_law_compiler/seven-family-typed-laws.json`
- Gate 2 source: `../src/dimension_dag_validator.py`
- Gate 2 zero-code CLI: `../build_dimension_dag_validation.py`
- Gate 2 harness: `../experiments/657_dimension_dag_validation_harness.py`
- Gate 2 result: `../data/round-657-dimension-dag-validation.json`
- Gate 2 evidence: `../data/round-657-dimension-dag-validation-evidence.json`
- Gate 3 policy: `../specs/round657_gate3_interval_evaluation_policy.json`
- Gate 3 bindings: `../examples/round657_physical_law_compiler/interval-bindings.json`
- Gate 3 source: `../src/physical_law_interval_evaluator.py`
- Gate 3 zero-code CLI: `../build_physical_law_interval_evaluation.py`
- Gate 3 harness: `../experiments/657_interval_evaluation_harness.py`
- Gate 3 result: `../data/round-657-interval-evaluation.json`
- Gate 3 evidence: `../data/round-657-interval-evaluation-evidence.json`
- Gate 4 policy: `../specs/round657_gate4_energy_derivative_policy.json`
- Gate 4 request: `../examples/round657_physical_law_compiler/energy-derivative-request.json`
- Gate 4 source: `../src/energy_derivative_compiler.py`
- Gate 4 zero-code CLI: `../build_energy_derivatives.py`
- Gate 4 harness: `../experiments/657_energy_derivative_harness.py`
- Gate 4 result: `../data/round-657-energy-derivative-certificate.json`
- Gate 4 evidence: `../data/round-657-energy-derivative-evidence.json`
- Gate 5 policy: `../specs/round657_gate5_constraint_jacobian_policy.json`
- Gate 5 request: `../examples/round657_physical_law_compiler/constraint-jacobian-request.json`
- Gate 5 source: `../src/constraint_jacobian_compiler.py`
- Gate 5 zero-code CLI: `../build_constraint_jacobians.py`
- Gate 5 harness: `../experiments/657_constraint_jacobian_harness.py`
- Gate 5 result: `../data/round-657-constraint-jacobian-certificate.json`
- Gate 5 evidence: `../data/round-657-constraint-jacobian-evidence.json`
- Gate 6 policy: `../specs/round657_gate6_multifamily_hybrid_policy.json`
- Gate 6 request: `../examples/round657_physical_law_compiler/multifamily-hybrid-request.json`
- Gate 6 source: `../src/multifamily_hybrid_compiler.py`
- Gate 6 zero-code CLI: `../build_multifamily_hybrid_operators.py`
- Gate 6 harness: `../experiments/657_multifamily_hybrid_harness.py`
- Gate 6 result: `../data/round-657-multifamily-hybrid-certificate.json`
- Gate 6 evidence: `../data/round-657-multifamily-hybrid-evidence.json`
- Gate 7 policy: `../specs/round657_gate7_heldout_law_composition_policy.json`
- Gate 7 laws: `../examples/round657_physical_law_compiler/heldout-seven-family-laws.json`
- Gate 7 bindings: `../examples/round657_physical_law_compiler/heldout-interval-bindings.json`
- Gate 7 source: `../src/heldout_law_composition.py`
- Gate 7 zero-code CLI: `../build_heldout_law_composition.py`
- Gate 7 harness: `../experiments/657_heldout_law_composition_harness.py`
- Gate 7 result: `../data/round-657-heldout-law-composition-certificate.json`
- Gate 7 evidence: `../data/round-657-heldout-law-composition-evidence.json`
- Gate 8 policy: `../specs/round657_gate8_reachable_embodied_selection_policy.json`
- Gate 8 law: `../examples/round657_physical_law_compiler/embodied-rollout-law.json`
- Gate 8 request: `../examples/round657_physical_law_compiler/embodied-selection-request.json`
- Gate 8 source: `../src/law_compiled_embodied_selection.py`
- Gate 8 zero-code CLI: `../build_law_embodied_selection.py`
- Gate 8 harness: `../experiments/657_law_embodied_selection_harness.py`
- Gate 8 result: `../data/round-657-law-compiled-embodied-selection-certificate.json`
- Gate 8 evidence: `../data/round-657-law-compiled-embodied-selection-evidence.json`
- Gate 9 policy: `../specs/round657_gate9_dynamic_law_provider_policy.json`
- Gate 9 sequence: `../examples/round657_physical_law_compiler/dynamic-law-sequence.json`
- Gate 9 updated law: `../examples/round657_physical_law_compiler/embodied-rollout-law-explicit-euler.json`
- Gate 9 fresh request: `../examples/round657_physical_law_compiler/embodied-selection-request-reverse-goal.json`
- Gate 9 source: `../src/dynamic_law_provider.py`
- Gate 9 zero-code CLI: `../run_dynamic_law_provider.py`
- Gate 9 harness: `../experiments/657_dynamic_law_provider_harness.py`
- Gate 9 result: `../data/round-657-dynamic-law-provider-certificate.json`
- Gate 9 evidence: `../data/round-657-dynamic-law-provider-evidence.json`
- Gate 10 contract: `../specs/round657_gate10_packaging_regression_contract.json`
- Gate 10 harness: `../experiments/657_packaging_regression_seal_harness.py`
- Gate 10 evidence: `../data/round-657-packaging-regression-seal-evidence.json`
- Current result: Round 657 is sealed at 10/10 gates and 160/160 checks in registered tests #581–590. Gate 1 freezes seven SI
  dimensions, typed quantity/law descriptors, seven law families, eight DAG node kinds,
  sixteen operators, ten compiler stages, dimension/frame/differentiation invariants,
  bounded resources, twelve abstentions, and strict truth boundaries. Gate 2 validates
  seven family-spanning laws, exact dimensions/frames, reference resolution, cycles,
  reachability, and storage-order invariance. Gate 3 outwardly encloses all seven laws,
  thirty nodes, seven outputs, and sixty-two scalar intervals with explicit
  domain certificates. Gate 4 derives restoring force, Hessian, and tangent from the
  same elastic-potential DAG. Gate 5 adds equality/inequality residuals, Jacobians,
  and three-valued admissible-set semantics. Gate 6 adds passive damping, uncertain
  contact, bounded actuation, and branch-complete hybrid reset operators. Gate 7
  compiles seven disjoint held-out laws without compiler source changes. Gate 8
  compiles three action-conditioned reachable consequences, excludes a constraint-
  violating candidate, and robustly proposes `gentle-forward` with a certified
  `0.064647007933885` margin. Gate 9 then loads, updates, deletes, abstains on, and
  reloads content-addressed laws; its fresh reverse-goal request selects `reverse`
  after deletion. Gate 10 replays all 144 scientific checks, verifies byte-exact
  installed assets, preserves predecessor lineage, and closes the 589-test preseal
  regression. Seal identity:
  `6086f8d6535516014fcb424f8b8db503ed220718ff6c349c087737a44bf2b8e0`.
  This remains a local, proposal-only fixture; no law is calibrated or trained, and
  nothing is dispatched or executed.

## Prior sealed frontier — Round 656

- Plan: `rounds/656_schema_driven_variable_scene_reasoning_plan.md`
- Progress: `../data/round-656-schema-driven-variable-scene-reasoning-progress.json`
- Gate 1 contract: `../specs/round656_gate1_variable_scene_reasoning_contract.json`
- Gate 1 source: `../src/variable_scene_reasoning_contract.py`
- Gate 1 zero-code CLI: `../build_variable_scene_reasoning_contract.py`
- Gate 1 harness: `../experiments/656_variable_scene_reasoning_contract_harness.py`
- Gate 1 evidence: `../data/round-656-variable-scene-reasoning-contract-evidence.json`
- Gate 2 policy: `../specs/round656_gate2_variable_scene_ingestion_policy.json`
- Gate 2 benchmark: `../examples/round656_variable_scene_reasoning/variable-scene-benchmark.json`
- Gate 2 source: `../src/variable_scene_ingestion.py`
- Gate 2 zero-code CLI: `../build_variable_scene_ingestion.py`
- Gate 2 harness: `../experiments/656_variable_scene_ingestion_harness.py`
- Gate 2 result: `../data/round-656-variable-scene-ingestion.json`
- Gate 2 evidence: `../data/round-656-variable-scene-ingestion-evidence.json`
- Gate 3 policy: `../specs/round656_gate3_physical_relation_operator_policy.json`
- Gate 3 source: `../src/physical_relation_operator_registry.py`
- Gate 3 zero-code CLI: `../build_physical_relation_operator_registry.py`
- Gate 3 harness: `../experiments/656_physical_relation_operator_registry_harness.py`
- Gate 3 result: `../data/round-656-physical-relation-operator-registry.json`
- Gate 3 evidence: `../data/round-656-physical-relation-operator-registry-evidence.json`
- Gate 4 policy: `../specs/round656_gate4_declarative_affordance_compilation_policy.json`
- Gate 4 source: `../src/declarative_affordance_compiler.py`
- Gate 4 zero-code CLI: `../build_declarative_affordances.py`
- Gate 4 harness: `../experiments/656_declarative_affordance_compilation_harness.py`
- Gate 4 result: `../data/round-656-declarative-affordance-compilation.json`
- Gate 4 evidence: `../data/round-656-declarative-affordance-compilation-evidence.json`
- Gate 5 policy: `../specs/round656_gate5_heldout_scene_generalization_policy.json`
- Gate 5 scenes: `../examples/round656_variable_scene_reasoning/heldout-variable-scenes.json`
- Gate 5 source: `../src/heldout_variable_scene_generalization.py`
- Gate 5 zero-code CLI: `../build_heldout_variable_scene_generalization.py`
- Gate 5 harness: `../experiments/656_heldout_variable_scene_generalization_harness.py`
- Gate 5 result: `../data/round-656-heldout-variable-scene-generalization.json`
- Gate 5 evidence: `../data/round-656-heldout-variable-scene-generalization-evidence.json`
- Gate 6 policy: `../specs/round656_gate6_heldout_relation_affordance_composition_policy.json`
- Gate 6 source: `../src/heldout_relation_affordance_composition.py`
- Gate 6 zero-code CLI: `../build_heldout_relation_affordance_composition.py`
- Gate 6 harness: `../experiments/656_heldout_relation_affordance_composition_harness.py`
- Gate 6 result: `../data/round-656-heldout-relation-affordance-composition.json`
- Gate 6 evidence: `../data/round-656-heldout-relation-affordance-composition-evidence.json`
- Gate 7 policy: `../specs/round656_gate7_variable_scene_reachable_constraint_policy.json`
- Gate 7 source: `../src/variable_scene_reachable_constraints.py`
- Gate 7 zero-code CLI: `../build_variable_scene_reachable_constraints.py`
- Gate 7 harness: `../experiments/656_variable_scene_reachable_constraints_harness.py`
- Gate 7 result: `../data/round-656-variable-scene-reachable-constraints.json`
- Gate 7 evidence: `../data/round-656-variable-scene-reachable-constraints-evidence.json`
- Gate 8 policy: `../specs/round656_gate8_robust_goal_embodiment_selection_policy.json`
- Gate 8 source: `../src/robust_goal_embodiment_selection.py`
- Gate 8 zero-code CLI: `../build_robust_goal_embodiment_selection.py`
- Gate 8 harness: `../experiments/656_robust_goal_embodiment_selection_harness.py`
- Gate 8 result: `../data/round-656-robust-goal-embodiment-selection.json`
- Gate 8 evidence: `../data/round-656-robust-goal-embodiment-selection-evidence.json`
- Gate 9 policy: `../specs/round656_gate9_dynamic_variable_scene_provider_policy.json`
- Gate 9 request: `../examples/round656_variable_scene_reasoning/dynamic-sequence-403-add-update-delete.json`
- Gate 9 source: `../src/dynamic_variable_scene_provider.py`
- Gate 9 zero-code CLI: `../run_dynamic_variable_scene_provider.py`
- Gate 9 harness: `../experiments/656_dynamic_variable_scene_provider_harness.py`
- Gate 9 result: `../data/round-656-dynamic-variable-scene-provider.json`
- Gate 9 evidence: `../data/round-656-dynamic-variable-scene-provider-evidence.json`
- Gate 10 contract: `../specs/round656_gate10_packaging_regression_contract.json`
- Gate 10 harness: `../experiments/656_packaging_regression_seal_harness.py`
- Gate 10 seal evidence: `../data/round-656-packaging-regression-seal-evidence.json`
- Final result: Gates 1–10 pass 160/160 and registered tests #571–580. Gate 1 freezes bounded
  variable cardinality, declarative entity/relation/affordance schemas, physical
  quantity invariants, composition invariants, and fail-closed abstention. It performs
  Gate 2 materializes four- and nine-entity scenes with complete dimensioned state,
  physics, geometry, and permutation-invariant identities. Gate 3 produces seven typed
  interval relation certificates: five true, one false, and one unresolved. Gate 4
  compiles five conditional affordances: three available and two unresolved. Gate 5
  materializes unseen six- and twelve-entity compositions under the unchanged registry
  with permutation-invariant identities. Gate 6 composes seven relations and five
  affordances on the held-out twelve-entity scene. Gate 7 retains four action/motion
  branches for the two available affordances, propagates all twelve entities through
  twelve slices and eight tube hulls, and passes 100 universal constraint verdicts
  over 20 domains. Gate 8 robustly selects distinct actions for aisle-progress and
  door-information goals across all retained physical branches and both physical and
  virtual embodiment profiles. Gate 9 dynamically applies add/update/delete, rebuilds
  canonical state and reasoning, invalidates a stale action, selects under a changed
  scene, and abstains on an unsupported goal. It performs no training, proposal,
  dispatch, or execution. Gate 10 verifies exact installed parity, replays 144/144
  scientific checks, preserves the Round 655 seal, passes 579/579 pre-seal tests, and
  closes registered seal #580. Seal identity:
  `c8251d66f2519871db4d33d5c092430d171516cfaa0c1597b3680b18f95c4fa1`.

## Latest sealed frontier — Round 655

- Plan: `rounds/655_compositional_environment_affordance_reasoning_plan.md`
- Progress: `../data/round-655-compositional-environment-affordance-reasoning-progress.json`
- Gate 1 contract: `../specs/round655_gate1_environment_affordance_reasoning_contract.json`
- Gate 1 source: `../src/environment_affordance_reasoning_contract.py`
- Gate 1 zero-code CLI: `../build_environment_affordance_reasoning_contract.py`
- Gate 1 harness: `../experiments/655_environment_affordance_reasoning_contract_harness.py`
- Gate 1 evidence: `../data/round-655-environment-affordance-reasoning-contract-evidence.json`
- Gate 2 policy: `../specs/round655_gate2_persistent_uncertain_scene_graph_policy.json`
- Gate 2 observations: `../examples/round655_environment_affordance_reasoning/six-type-scene-observations.json`
- Gate 2 source: `../src/persistent_uncertain_scene_graph.py`
- Gate 2 zero-code CLI: `../build_persistent_uncertain_scene_graph.py`
- Gate 2 harness: `../experiments/655_persistent_uncertain_scene_graph_harness.py`
- Gate 2 evidence: `../data/round-655-persistent-uncertain-scene-graph-evidence.json`
- Gate 3 policy: `../specs/round655_gate3_physics_grounded_scene_relation_policy.json`
- Gate 3 source: `../src/physics_grounded_scene_relations.py`
- Gate 3 zero-code CLI: `../build_physics_grounded_scene_relations.py`
- Gate 3 harness: `../experiments/655_physics_grounded_scene_relations_harness.py`
- Gate 3 relation set: `../data/round-655-physics-grounded-scene-relations.json`
- Gate 3 evidence: `../data/round-655-physics-grounded-scene-relations-evidence.json`
- Gate 4 policy: `../specs/round655_gate4_capability_conditioned_affordance_policy.json`
- Gate 4 source: `../src/capability_conditioned_affordances.py`
- Gate 4 zero-code CLI: `../build_capability_conditioned_affordances.py`
- Gate 4 harness: `../experiments/655_capability_conditioned_affordances_harness.py`
- Gate 4 certificate set: `../data/round-655-capability-conditioned-affordances.json`
- Gate 4 evidence: `../data/round-655-capability-conditioned-affordances-evidence.json`
- Gate 5 policy: `../specs/round655_gate5_matched_scene_intervention_policy.json`
- Gate 5 source: `../src/matched_scene_affordance_interventions.py`
- Gate 5 zero-code CLI: `../build_matched_scene_affordance_interventions.py`
- Gate 5 harness: `../experiments/655_matched_scene_affordance_interventions_harness.py`
- Gate 5 intervention set: `../data/round-655-matched-scene-affordance-interventions.json`
- Gate 5 evidence: `../data/round-655-matched-scene-affordance-interventions-evidence.json`
- Gate 6 policy: `../specs/round655_gate6_joint_continuous_reachable_scene_policy.json`
- Gate 6 source: `../src/joint_continuous_reachable_scenes.py`
- Gate 6 zero-code CLI: `../build_joint_continuous_reachable_scenes.py`
- Gate 6 harness: `../experiments/655_joint_continuous_reachable_scenes_harness.py`
- Gate 6 reachable scenes: `../data/round-655-joint-continuous-reachable-scenes.json`
- Gate 6 evidence: `../data/round-655-joint-continuous-reachable-scenes-evidence.json`
- Gate 7 policy: `../specs/round655_gate7_universal_reachable_scene_constraint_policy.json`
- Gate 7 source: `../src/universal_reachable_scene_constraints.py`
- Gate 7 zero-code CLI: `../build_universal_reachable_scene_constraints.py`
- Gate 7 harness: `../experiments/655_universal_reachable_scene_constraints_harness.py`
- Gate 7 verdicts: `../data/round-655-universal-reachable-scene-constraints.json`
- Gate 7 evidence: `../data/round-655-universal-reachable-scene-constraints-evidence.json`
- Gate 8 policy: `../specs/round655_gate8_robust_scene_action_selection_policy.json`
- Gate 8 source: `../src/robust_scene_action_selection.py`
- Gate 8 zero-code CLI: `../build_robust_scene_action_selection.py`
- Gate 8 harness: `../experiments/655_robust_scene_action_selection_harness.py`
- Gate 8 selection: `../data/round-655-robust-scene-action-selection.json`
- Gate 8 evidence: `../data/round-655-robust-scene-action-selection-evidence.json`
- Gate 9 policy: `../specs/round655_gate9_dynamic_environment_reasoning_policy.json`
- Gate 9 request: `../examples/round655_environment_affordance_reasoning/dynamic-sequence-202-cube-deletion.json`
- Gate 9 source: `../src/dynamic_environment_reasoning_provider.py`
- Gate 9 zero-code CLI: `../run_dynamic_environment_reasoning_provider.py`
- Gate 9 harness: `../experiments/655_dynamic_environment_reasoning_provider_harness.py`
- Gate 9 result: `../data/round-655-dynamic-environment-reasoning.json`
- Gate 9 evidence: `../data/round-655-dynamic-environment-reasoning-evidence.json`
- Gate 10 contract: `../specs/round655_gate10_packaging_regression_contract.json`
- Gate 10 harness: `../experiments/655_packaging_regression_seal_harness.py`
- Gate 10 seal evidence: `../data/round-655-packaging-regression-seal-evidence.json`
- Final result: Gates 1–10 pass 160/160 and registered tests #561–570. Six scene entity
  types, eight relations, five affordance families, twelve grounding fields, and
  twenty physics requirements are frozen. A persistent six-entity graph contains
  five observations and one bounded occlusion estimate. Eight queries now have
  physics-grounded certificates: six true, two false, and none unresolved. Push,
  grasp, and place are valid capability-conditioned affordances; traverse and open
  are physically invalid. Three matched causal effects are attributed and both invalid
  interventions are refused. Three complete six-entity hybrid reachable scenes contain
  15 slices, 90 states, 12 tubes, and two events. Five constraint families pass all
  27 domains with 135 family verdicts and 162 forbidden-pair checks. Context-filtered
  four-objective minimax selects grasp over push by 0.446771. Fresh sequence 202
  deletes the cube, recomputes the scene and relations, invalidates that stale grasp,
  and abstains `unknown_geometry` with no eligible action. The clean-install seal
  replays 144/144 scientific checks and the complete pre-seal regression passes
  569/569. No independent safety
  approval, hardware dispatch, deployment, or physical execution has occurred.

## Prior sealed frontier — Round 654

- Plan: `rounds/654_continuous_set_embodied_decision_plan.md`
- Progress record: `../data/round-654-continuous-set-embodied-decision-progress.json`
- Gate 1 contract:
  `../specs/round654_gate1_continuous_set_embodied_decision_contract.json`
- Gate 1 source: `../src/continuous_set_embodied_decision_contract.py`
- Gate 1 zero-code CLI: `../build_continuous_set_embodied_decision_contract.py`
- Gate 1 harness:
  `../experiments/654_continuous_set_embodied_decision_contract_harness.py`
- Gate 1 evidence:
  `../data/round-654-continuous-set-embodied-decision-contract-evidence.json`
- Gate 2 policy:
  `../specs/round654_gate2_candidate_action_intervention_policy.json`
- Gate 2 source: `../src/candidate_action_intervention_set.py`
- Gate 2 zero-code CLI: `../build_candidate_action_intervention_set.py`
- Gate 2 harness: `../experiments/654_candidate_action_intervention_set_harness.py`
- Gate 2 evidence: `../data/round-654-candidate-action-intervention-set-evidence.json`
- Gate 3 policy:
  `../specs/round654_gate3_per_action_continuous_reachable_set_policy.json`
- Gate 3 source: `../src/per_action_continuous_reachable_sets.py`
- Gate 3 zero-code CLI: `../build_per_action_continuous_reachable_sets.py`
- Gate 3 harness:
  `../experiments/654_per_action_continuous_reachable_sets_harness.py`
- Gate 3 evidence:
  `../data/round-654-per-action-continuous-reachable-sets-evidence.json`
- Gate 4 policy:
  `../specs/round654_gate4_matched_causal_consequence_policy.json`
- Gate 4 source: `../src/matched_causal_consequence_attribution.py`
- Gate 4 zero-code CLI: `../build_matched_causal_consequence_attribution.py`
- Gate 4 harness:
  `../experiments/654_matched_causal_consequence_attribution_harness.py`
- Gate 4 evidence:
  `../data/round-654-matched-causal-consequence-attribution-evidence.json`
- Gate 5 policy:
  `../specs/round654_gate5_terminal_reachable_cell_constraint_policy.json`
- Gate 5 source: `../src/terminal_reachable_cell_constraint_verdicts.py`
- Gate 5 zero-code CLI: `../build_terminal_reachable_cell_constraint_verdicts.py`
- Gate 5 harness:
  `../experiments/654_terminal_reachable_cell_constraint_verdicts_harness.py`
- Gate 5 evidence:
  `../data/round-654-terminal-reachable-cell-constraint-evidence.json`
- Gate 6 policy: `../specs/round654_gate6_interval_physical_objective_policy.json`
- Gate 6 source: `../src/interval_physical_action_objectives.py`
- Gate 6 zero-code CLI: `../build_interval_physical_action_objectives.py`
- Gate 6 harness: `../experiments/654_interval_physical_action_objectives_harness.py`
- Gate 6 evidence: `../data/round-654-interval-physical-action-objective-evidence.json`
- Gate 7 policy: `../specs/round654_gate7_robust_interval_minimax_selection_policy.json`
- Gate 7 source: `../src/robust_interval_minimax_selection.py`
- Gate 7 zero-code CLI: `../build_robust_interval_minimax_selection.py`
- Gate 7 harness: `../experiments/654_robust_interval_minimax_selection_harness.py`
- Gate 7 evidence: `../data/round-654-robust-interval-minimax-selection-evidence.json`
- Gate 8 request: `../specs/round654_gate8_observation_receding_horizon_revalidation.json`
- Gate 8 source: `../src/observation_receding_horizon_revalidation.py`
- Gate 8 zero-code CLI: `../build_observation_receding_horizon_revalidation.py`
- Gate 8 harness: `../experiments/654_observation_receding_horizon_revalidation_harness.py`
- Gate 8 evidence: `../data/round-654-observation-receding-horizon-revalidation-evidence.json`
- Gate 9 request: `../specs/round654_gate9_dynamic_embodied_decision_request.json`
- Gate 9 source: `../src/dynamic_embodied_decision_provider.py`
- Gate 9 zero-code CLI: `../run_dynamic_embodied_decision_provider.py`
- Gate 9 harness: `../experiments/654_dynamic_embodied_decision_provider_harness.py`
- Gate 9 evidence: `../data/round-654-dynamic-embodied-decision-provider-evidence.json`
- Gate 10 contract: `../specs/round654_gate10_packaging_regression_contract.json`
- Gate 10 harness: `../experiments/654_packaging_regression_seal_harness.py`
- Gate 10 evidence: `../data/round-654-packaging-regression-seal-evidence.json`
- Final result: Gates 1–10 pass 160/160 and registered tests #551–560. All 306 cells
  receive five hard-constraint verdicts and all 435 paths receive interval objectives.
  Robust minimax selects forward, then the dynamic provider rebuilds a changed
  sequence-102 state over 221 paths and selects hold. The 559/559 pre-seal regression
  and installed journey pass. Seal identity:
  `2bd8ce3cf469fed1b40060405e9f6078463f62cdf216fb86de055552cca94ecf`.
  Proposals remain nondispatching.

## Latest sealed frontier — Round 653

- Plan: `rounds/653_continuous_hybrid_reachability_plan.md`
- Frozen Gate 1 contract:
  `../specs/round653_gate1_continuous_hybrid_reachability_contract.json`
- Gate 1 source: `../src/continuous_hybrid_reachability_contract.py`
- Gate 1 zero-code CLI: `../build_continuous_hybrid_reachability_contract.py`
- Gate 1 evidence:
  `../data/round-653-continuous-hybrid-reachability-contract-evidence.json`
- Gate 2 policy:
  `../specs/round653_gate2_validated_interval_dependency_kernel_policy.json`
- Gate 2 source: `../src/validated_interval_dependency_kernel.py`
- Gate 2 zero-code CLI: `../build_validated_interval_dependency_kernel.py`
- Gate 2 evidence:
  `../data/round-653-validated-interval-dependency-kernel-evidence.json`
- Gate 3 policy:
  `../specs/round653_gate3_smooth_separated_taylor_flow_policy.json`
- Gate 3 source: `../src/smooth_separated_taylor_flow.py`
- Gate 3 zero-code CLI: `../build_smooth_separated_taylor_flow.py`
- Gate 3 evidence: `../data/round-653-smooth-separated-taylor-flow-evidence.json`
- Gate 4 policy: `../specs/round653_gate4_environment_guard_reset_policy.json`
- Gate 4 source: `../src/environment_contact_guard_reset.py`
- Gate 4 zero-code CLI: `../build_environment_contact_guard_reset.py`
- Gate 4 evidence: `../data/round-653-environment-contact-guard-reset-evidence.json`
- Gate 5 policy: `../specs/round653_gate5_interbody_guard_reset_policy.json`
- Gate 5 source: `../src/interbody_contact_guard_reset.py`
- Gate 5 zero-code CLI: `../build_interbody_contact_guard_reset.py`
- Gate 5 evidence: `../data/round-653-interbody-contact-guard-reset-evidence.json`
- Gate 6 policy: `../specs/round653_gate6_coupled_friction_mode_subdivision_policy.json`
- Gate 6 source: `../src/coupled_friction_mode_subdivision.py`
- Gate 6 zero-code CLI: `../build_coupled_friction_mode_subdivision.py`
- Gate 6 evidence: `../data/round-653-coupled-friction-mode-subdivision-evidence.json`
- Gate 7 policy: `../specs/round653_gate7_adaptive_cell_subdivision_policy.json`
- Gate 7 source: `../src/adaptive_hybrid_cell_subdivision.py`
- Gate 7 zero-code CLI: `../build_adaptive_hybrid_cell_subdivision.py`
- Gate 7 evidence: `../data/round-653-adaptive-hybrid-cell-subdivision-evidence.json`
- Gate 8 policy: `../specs/round653_gate8_multidepth_reachable_set_policy.json`
- Gate 8 source: `../src/multidepth_continuous_reachable_set.py`
- Gate 8 zero-code CLI: `../build_multidepth_continuous_reachable_set.py`
- Gate 8 evidence: `../data/round-653-multidepth-continuous-reachable-set-evidence.json`
- Gate 9 request: `../specs/round653_gate9_dynamic_reachability_request.json`
- Gate 9 source: `../src/dynamic_continuous_reachability_provider.py`
- Gate 9 zero-code CLI: `../run_dynamic_continuous_reachability_provider.py`
- Gate 9 evidence: `../data/round-653-dynamic-continuous-reachability-provider-evidence.json`
- Gate 10 frozen seal contract:
  `../specs/round653_gate10_packaging_regression_contract.json`
- Gate 10 harness: `../experiments/653_packaging_regression_seal_harness.py`
- Gate 10 evidence: `../data/round-653-packaging-regression-seal-evidence.json`
- Complete pre-seal JUnit transcript:
  `../build-round653-seal/round653-preseal.xml`
- Progress record: `../data/round-653-continuous-hybrid-reachability-progress.json`
- Current result: Round 653 is sealed at 10/10 and 160/160. Gates 1–9 replay
  144/144 checks, the complete pre-seal regression passes 549/549, and registered
  seal test #550 passes with identity
  `92f00ff100af24c955e1749689efa594d041dc6f1347279a522be693867deb67`.

Round 653 replaces endpoint-corner inference with a frozen continuous inclusion
obligation over an uncountable five-axis box. It requires outward-rounded Taylor/
interval enclosures, explicit contact-mode guards and resets, adaptive subdivision,
parent-cover proofs, and abstention for unresolved cells. Gate 1 materializes the
contract and validated numerical kernel. Gate 3 encloses one exact separated-mode
continuous flow over the full box and proves both frozen plane guards remain strictly
separated. Gate 4 then encloses one environment guard crossing and Newton reset for
the complete box. Gate 5 encloses one two-body interbody guard crossing and impulse
reset. Gate 6 certifies coupled-contact stick/slide subdivision with gap-free closed
child union and retains both modes through the boundary band. Gate 7 adds finite
adaptive recursion, exact parent-cover certificates, bounded termination, and forced
budget abstention. Gate 8 propagates all leaf/mode pairs through three depths and
certifies terminal physical bounds. Gate 9 recomputes bounded changed JSON requests
and mandates abstention outside the envelope. Packaging/regression sealing and any
general containment claim remain open.

## Previous sealed frontier — Round 652

- Plan: `rounds/652_multistep_physical_belief_rollout_plan.md`
- Frozen Gate 1 contract:
  `../specs/round652_gate1_multistep_physical_belief_rollout_contract.json`
- Gate 1 source: `../src/multistep_physical_belief_rollout_contract.py`
- Zero-code CLI: `../build_multistep_physical_belief_rollout_contract.py`
- Gate 1 evidence:
  `../data/round-652-multistep-physical-belief-rollout-contract-evidence.json`
- Gate 2 source: `../src/multistep_belief_reconciliation.py`
- Gate 2 zero-code CLI: `../build_multistep_belief_reconciliation.py`
- Gate 2 evidence: `../data/round-652-multistep-belief-reconciliation-evidence.json`
- Gate 3 source: `../src/multistep_geometry_jacobian_relinearization.py`
- Gate 3 zero-code CLI: `../build_multistep_geometry_jacobian.py`
- Gate 3 evidence: `../data/round-652-multistep-geometry-jacobian-evidence.json`
- Gate 4 source: `../src/multistep_coupled_operator_reconstruction.py`
- Gate 4 zero-code CLI: `../build_multistep_coupled_operators.py`
- Gate 4 evidence: `../data/round-652-multistep-coupled-operator-evidence.json`
- Gate 5 source: `../src/recursive_action_contact_transition.py`
- Gate 5 zero-code CLI: `../build_recursive_action_contact_transitions.py`
- Gate 5 evidence:
  `../data/round-652-recursive-action-contact-transition-evidence.json`
- Gate 6 source: `../src/recursive_bounded_uncertainty_pruning.py`
- Gate 6 zero-code CLI: `../build_recursive_bounded_uncertainty_pruning.py`
- Gate 6 evidence:
  `../data/round-652-recursive-bounded-uncertainty-pruning-evidence.json`
- Gate 7 source: `../src/multidepth_causal_path_cost.py`
- Gate 7 zero-code CLI: `../build_multidepth_causal_path_cost.py`
- Gate 7 evidence: `../data/round-652-multidepth-causal-path-cost-evidence.json`
- Gate 8 source: `../src/multistep_robust_minimax_projection.py`
- Gate 8 zero-code CLI: `../build_multistep_robust_minimax_projection.py`
- Gate 8 evidence:
  `../data/round-652-multistep-robust-minimax-projection-evidence.json`
- Gate 9 source: `../src/dynamic_multistep_physical_provider.py`
- Gate 9 zero-code CLI: `../run_dynamic_multistep_physical_provider.py`
- Gate 9 evidence:
  `../data/round-652-dynamic-multistep-physical-provider-evidence.json`
- Gate 10 contract: `../specs/round652_gate10_packaging_regression_contract.json`
- Gate 10 harness: `../experiments/652_packaging_regression_seal_harness.py`
- Gate 10 evidence: `../data/round-652-packaging-regression-seal-evidence.json`
- Current result: Gates 1–10 pass 160/160 checks in registered tests #531–540;
  the complete pre-seal regression passes 539/539 and Round 652 is sealed.

Round 652 extends fresh-state reasoning into a bounded multi-step causal belief tree
with mandatory physical relinearization at every non-root node. Gates 1–5 now define
the tree and belief lineage, rebuild per-node contact geometry/Jacobians and coupled
mechanics, recursively advance every action-conditioned physical state, and propagate
32 declared uncertainty corners with explicit physical pruning and ancestry, then
compute matched multi-depth causal effects and dimensioned costs for all 22 retained
policies, run 704 policy/corner minimax evaluations with normal selection and strict
abstention, then expose the full chain through a bounded dynamic zero-code provider.
Gate 10 confirms clean installed parity, deterministic replay, immutable predecessor
seals, a 539/539 pre-seal regression, and registered seal test #540.

## Previous sealed frontier — Round 651

- Plan and completion record: `rounds/651_fresh_state_physical_revalidation_plan.md`
- Frozen packaging contract: `../specs/round651_gate10_packaging_regression_contract.json`
- Seal harness: `../experiments/651_packaging_regression_seal_harness.py`
- Seal evidence: `../data/round-651-packaging-regression-seal-evidence.json`
- Registered verification: tests #521–530, including 529/529 pre-seal regression
  and registered packaging seal test #530
- Seal identity:
  `f841c8fff987ba6d4dee7504b922e289babd351839941de4c2d3a04888225d43`

Round 651 closes the analytical fresh-state revalidation and dynamic zero-code
provider round. It does not start or prove authentic external-data model training.

Current environment-understanding construction frontier:
`rounds/533_structured_observation_world_state_ingress_plan.md` and
`rounds/533_structured_observation_world_state_ingress_progress.md`, with machine-
readable evidence in
`../data/round-533-structured-observation-world-state-ingress-construction.json`.

Current provider-input construction frontier:
`rounds/534_canonical_provider_state_tensor_materialization_plan.md` and
`rounds/534_canonical_provider_state_tensor_materialization_progress.md`, with
machine-readable evidence in
`../data/round-534-canonical-provider-state-tensor-materialization.json`.

This is the reading order for the worldmodel foundation.

## Start Here

1. `01_project_foundation.md`

Defines what we are building, what the gauntlet means, why mathematics and
physics matter, and what completion requires.

2. `03_reference_bar.md`

Records the frontier systems and benchmark ideas we use to set the bar. These
references shape expectations; they do not define the product.

3. `04_evaluation_matrix.md`

Turns the ambition into proof obligations. Every future harness should map to
this matrix.

4. `12_model_requirements.md`

Defines the model's required capabilities across physical tasks, virtual tasks,
collaboration, optimization, grounding, evidence, and completion.

5. `05_core_contracts.md`

Defines the stable concepts future implementation must respect.

6. `07_first_implementation_plan.md`

Specifies the first coding round: implement and verify contracts only.

## Supporting Docs By Purpose

### Project Control

- `02_build_roadmap.md`: phased path from specification to frontier-style
  evaluation.
- `08_milestone_checklist.md`: current readiness and completion tracker.
- `09_architecture_decisions.md`: accepted decisions that should not be casually
  reversed.
- `10_glossary.md`: precise meanings for recurring project terms.
- `18_design_risk_register.md`: known failure modes, warning signs, and
  mitigations for keeping the model aligned with the real objective.
- `23_current_state_audit.md`: timestamped audit of what exists, what is
  missing, and why the goal remains active.

### Reference And Comparison

- `11_source_provenance.md`: source links behind the current reference bar.
- `22_frontier_comparison_protocol.md`: rules for refreshing top-bar
  references and making honest frontier-comparison claims.

### Requirements, Evidence, And Measurement

- `12_model_requirements.md`: explicit requirements the model must eventually
  satisfy.
- `13_traceability_map.md`: maps requirements to evaluation rows and future
  evidence.
- `14_canonical_scenarios.md`: reusable physical, virtual, collaborative, and
  mixed reasoning scenarios for future harnesses.
- `15_metrics_and_baselines.md`: measurement rules for optimization,
  performance, baselines, and claim strength.
- `17_evidence_ledger.md`: standard template for recording proof, limitations,
  and accepted gauntlet round evidence.

### Architecture And Round Execution

- `06_gauntlet_protocol.md`: how prompting, harnessing, criticism, and
  acceptance should work.
- `16_minimum_viable_model_slice.md`: the exact first implementation slice and
  its honest capability boundary.
- `19_architecture_blueprint.md`: intended system layers, data flow, ownership
  boundaries, and architecture invariants.
- `20_ready_to_code_checklist.md`: gate for restarting Round 1 implementation
  safely.
- `21_round_01_gauntlet_prompt.md`: exact gauntlet prompt template for the
  first implementation round.

### Staged Implementation Plans

- `24_round_02_math_physics_plan.md`: preview of the second implementation
  round for grounded quantities, constraints, and simple transitions.
- `25_round_03_planning_counterfactual_plan.md`: preview of the third
  implementation round for candidate futures, counterfactuals, and plan
  revision.
- `26_round_04_physical_virtual_transfer_plan.md`: preview of the fourth
  implementation round for shared physical and virtual adapter transfer.
- `27_round_05_collaboration_plan.md`: preview of the fifth implementation
  round for shared multi-actor task understanding.
- `28_round_06_frontier_evaluation_plan.md`: preview of the sixth round for
  frontier-style evaluation and completion audit.
- `29_implementation_backlog.md`: ordered implementation backlog mapped to the
  staged rounds.
- `30_implementation_handoff_brief.md`: compact handoff for the next coding
  session.
- `31_docs_manifest.md`: inventory of current documentation artifacts and
  expected folder boundary.
- `32_assumptions_and_open_questions.md`: accepted assumptions, open questions,
  and architecture-changing decisions to avoid silent drift.
- `33_docs_change_control.md`: rules for future docs edits and when to stop
  docs-only work.
- `34_research_paper.md`: publication-oriented manuscript for formally
  presenting the concept, method, experiments, evidence, and limitations.
- `35_build_and_training_specification.md`: detailed boundary between engineered
  components and trained components, including data, curriculum, losses,
  evaluation, compute, and sim-to-real safety.
- `36_self_service_training_platform.md`: no-code and configuration-driven
  training platform, open dataset interoperability, validation, evaluation,
  packaging, bring-your-own-data user contract, independent-user acceptance
  test, and community contribution requirements.
- `37_post_audit_implementation_roadmap.md`: post-audit build sequence for
  datasets, learned dynamics, planning, transfer, self-service training,
  deployment, and broad evaluation.
- `rounds/07_dataset_benchmark_replay.md`: accepted Round 07 data substrate,
  benchmark equations, measurements, and critic note.
- `rounds/08_learned_dynamics.md`: accepted first learned dynamics model,
  checkpoint protocol, held-out results, and limitations.
- `rounds/09_probabilistic_rollout.md`: accepted multi-step, calibration,
  controlled shift, and structured belief evidence.
- `rounds/10_model_based_planning.md`: accepted closed-loop learned-model
  planning, search-controlled ablation, safety gates, and critic note.
- `rounds/11_cross_embodiment_transfer.md`: accepted synthetic held-out
  embodiment transfer, adaptation curve, specialist reference, and isolated
  simulator-process equivalence.
- `rounds/12_self_service_training.md`: accepted configuration-driven Stage A
  workflow, package evidence, refusal tests, and explicit eligibility states.
- `rounds/13_virtual_runtime_deployment.md`: accepted virtual runtime slice,
  third-party PyBullet trials, safety ownership, observability, and remaining
  hardware boundary.
- `rounds/14_broad_evaluation.md`: frozen broad evaluation, confidence
  intervals, ablations, frontier comparison, and unresolved requirements.
- `rounds/15_learned_belief.md`: learned temporal state inference under unseen
  structured corruption, calibrated risk, closed-loop effects, and limits.
- `rounds/16_external_ai_multi_actor_plan.md`: pre-registered external
  consequence-query and shared-versus-private coordination experiment.
- `rounds/16_external_ai_multi_actor.md`: measured external consequence-query
  and revisioned multi-actor coordination evidence.
- `rounds/17_learned_collaboration_plan.md`: pre-registered learned assignment
  and handoff generalization experiment across varied graph families.
- `rounds/17_learned_collaboration.md`: learned graph-ranking results,
  held-out execution, context ablation, critic, and remaining claim boundary.
- `rounds/18_external_dataset_onboarding_plan.md`: frozen declarative CSV
  conversion, semantic-equivalence, training-integration, and refusal protocol.
- `rounds/18_external_dataset_onboarding.md`: measured format conversion,
  deterministic training integration, negative cases, and remaining user pilot.
- `rounds/19_independent_structured_data_plan.md`: pinned public source,
  native-coordinate semantics, episode splits, comparisons, gates, and limits.
- `rounds/19_independent_structured_data.md`: independent simulated keypoint
  ingestion, action-conditioned prediction, deterministic artifacts, and critic.
- `rounds/20_guided_onboarding_plan.md`: frozen generated-project workflow,
  automated gates, human evidence form, and claim boundary.
- `rounds/20_guided_onboarding.md`: pilot-ready lifecycle results,
  reproducibility, refusals, package statuses, and critic.
- `rounds/20_fresh_user_pilot.md`: instructions and evidence record for a
  qualifying participant who did not implement the platform.
- `rounds/21_structured_safety_supervisor_plan.md`: frozen structured safety
  equations, state machine, comparators, gates, and compliance boundary.
- `rounds/21_structured_safety_supervisor.md`: measured predictive safety,
  latch/reset, 10,000-case oracle, process reproducibility, and HIL limits.
- `rounds/22_safety_io_emulated_hil_plan.md`: frozen controller/gateway frame,
  dispatch, acknowledgement, braking, fault, and evidence protocol.
- `rounds/22_safety_io_emulated_hil.md`: measured transport/acknowledgement
  fault handling, independent emulator, reproducibility, and physical boundary.
- `rounds/23_external_long_horizon_reasoning_plan.md`: frozen external sequence
  models, horizons, comparators, leakage boundary, and gates.
- `rounds/23_external_long_horizon_reasoning.md`: bounded autoregressive
  results, action alignment, counterfactual sensitivity, drift, and critic.
- `rounds/24_multi_horizon_uncertainty_plan.md`: frozen episode partition,
  direct-horizon comparators, conformal method, leakage rules, and gates.
- `rounds/24_multi_horizon_uncertainty.md`: direct endpoint results, marginal
  calibration, sample-wise uncertainty negative, reproducibility, and critic.
- `rounds/25_discriminative_uncertainty_plan.md`: frozen six-way split,
  uncertainty candidates, risk-ranking gates, target-valid tails, and limits.
- `rounds/25_discriminative_uncertainty.md`: 9/10 failed round, strong local
  risk-ranking result, falsified generic-tail assumption, and next mechanism
  shift requirement.
- `rounds/26_latent_mechanism_reasoning_plan.md`: frozen PyBullet mechanism,
  context inference, oracle, paired-effect, uncertainty, and regression gates.
- `rounds/26_latent_mechanism_reasoning.md`: 4/10 failed mechanism experiment,
  unobservable mass/friction finding, context and uncertainty negatives, and
  simulator-redesign requirement.
- `rounds/27_mechanism_valid_physics_substrate_plan.md`: frozen independent
  physics contract, matched regimes, directional hypotheses, and pre-model gates.
- `rounds/27_mechanism_valid_physics_substrate.md`: 8/10 substrate audit,
  five accepted mechanisms, mass/damping protocol failures, and training boundary.
- `rounds/28_context_mechanism_identification_plan.md`: frozen five-mechanism
  context, exterior/composite splits, unit-aware metrics, uncertainty, and gates.
- `rounds/28_context_mechanism_identification.md`: 5/10 failed context model,
  catastrophic exterior extrapolation, leverage/local contrast, and required
  physical-bounds/abstention architecture.
- `rounds/29_bounded_prediction_abstention_plan.md`: frozen physical envelope,
  source threshold, status/fallback contract, comparators, and gates.
- `rounds/29_bounded_prediction_abstention.md`: 8/10 failed wrapper, complete
  catastrophe containment, velocity utility failures, and quantity-specific
  authority direction.

## Staged Round Sequence

1. Round 01: contracted world state.
2. Round 02: grounded quantities and constraints.
3. Round 03: candidate futures and plan revision.
4. Round 04: physical and virtual transfer.
5. Round 05: shared task understanding for multiple actors.
6. Round 06: frontier-style evaluation and completion audit.
7. Rounds 07-14: learned-model, transfer, platform, deployment, and broad
   scientific evaluation defined by the post-audit roadmap.
8. Rounds 15-16: learned belief inference and external AI/multi-actor
   integration, while physical Round 13B awaits a real path.

## Current State

Round 01 is implemented and accepted at the `represented` claim level. The
canonical contracts, harness, machine-readable evidence, and critic note exist.
Round 02 is implemented and accepted with narrow measured evidence for grounded
quantities, constraints, uncertainty, and deterministic kinematic transitions.
Round 03 is implemented and accepted with narrow measured evidence for
candidate-future comparison and plan revision.
Round 04 is implemented and accepted with narrow measured evidence for shared
physical/virtual adapter semantics and action translation.
Round 05 is implemented and accepted with narrow measured evidence for shared
multi-actor assignment, conflicts, handoffs, and failure revision.
Compact learned dynamics models now exist; they are not yet a general physical
reasoning model.

Round 06 is accepted as a reproducible audit: all five regressions pass, but
the project completion result is false and eleven priority gaps remain. The
overall claim is Tier 1 with narrow Tier 2/3 evidence. Round 07 is accepted as
a reproducible synthetic data substrate. Round 08 is accepted with narrow
learned one-step evidence. Round 09 is accepted with bounded multi-step and
calibration evidence. Round 10 is accepted with narrow closed-loop planning
evidence. Round 11 is accepted with narrow synthetic cross-embodiment transfer
and process-boundary evidence. Round 12 Stage A is accepted with narrow
configuration-driven local training evidence. Round 13A virtual runtime and
PyBullet integration and Round 14 broad evaluation are accepted. Round 15
learned belief inference is accepted narrowly with 9/9 checks, but project
completion remains false. Round 16 external AI and controlled multi-actor
integration is accepted narrowly; broad learned collaboration is the next
software gap. Round 17 advances that gap with narrow synthetic evidence but
does not close it. Round 18 accepts one declarative tabular conversion path.
Round 19 adds an actual pinned public simulated structured dataset and
baseline-beating one-step prediction, but not independent-user or physical
evidence. An independent onboarding pilot is next; Round 13B remains the
physical gap.

## Do Not Skip

Do not skip grounded quantities, constraints, and minimal transition evidence
to jump directly into broad planners, learned models, or frontier claims.
# Latest experiment

- `rounds/51_temporal_transition_model_plan.md` preregisters separate temporal
  state and contact heads with quantity-specific authority.
- `rounds/51_temporal_transition_model.md` records 10/10 acceptance on calibration
  and unseen friction.

- `rounds/50_multitransition_substrate_plan.md` preregisters the time-consistent
  22-scalar state and matched temporal data roles.
- `rounds/50_multitransition_substrate.md` records 10/10 substrate acceptance and
  permits temporal-model training.

- `rounds/49_quantity_temporal_dispatch_plan.md` preregisters distinct temporal,
  physical, and learned dispatch modes.
- `rounds/49_quantity_temporal_dispatch.md` records 10/10 fail-closed acceptance
  with exact analytic fallback for passive velocity.

- `rounds/48_temporal_support_dispatch_plan.md` preregisters source-only temporal
  containment and fail-closed dispatch.
- `rounds/48_temporal_support_dispatch.md` records the 8/10 box-support failure
  and motivates quantity-specific calibrated validity.

- `rounds/47_receding_horizon_rollout_plan.md` preregisters persistent five-step
  observe-predict-act-observe evaluation.
- `rounds/47_receding_horizon_rollout.md` records the 6/10 distribution-shift
  failure and preserves the Round 46 one-step boundary.

- `rounds/46_joint_physical_forecast_plan.md` preregisters simultaneous replay
  and a three-quantity fail-closed contract.
- `rounds/46_joint_physical_forecast.md` records 10/10 acceptance of the first
  joint action-conditioned physical forecast.

- `rounds/45_action_conditioned_velocity_plan.md` preregisters the hybrid
  physics-base, contact-gated action residual.
- `rounds/45_action_conditioned_velocity.md` records 10/10 acceptance and
  unseen-friction velocity authority.

- `rounds/44_shared_state_contact_integration_plan.md` preregisters a genuine
  same-episode integration audit rather than structural JSON composition.
- `rounds/44_shared_state_contact_integration.md` records the 9/10 failure and
  the need for action-conditioned velocity reasoning.

- `rounds/43_contact_occurrence_authority_plan.md` preregisters isolated,
  fail-closed authority for the frozen occurrence component.
- `rounds/43_contact_occurrence_authority.md` records the accepted 10/10
  probability contract and its strict no-impulse boundary.

- `rounds/42_probabilistic_contact_model_plan.md` preregisters probabilistic
  occurrence and conditional impulse uncertainty.
- `rounds/42_probabilistic_contact.md` records strong occurrence transfer but
  failed impulse magnitude and interval transfer.

- `rounds/41_force_bearing_contact_plan.md` preregisters fixed force-bearing
  semantics.
- `rounds/41_force_bearing_contact.md` records the accepted 10/10 contact target
  and intervention substrate.

- `rounds/40_contact_identification_substrate_plan.md` preregisters matched
  future-action contact interventions.
- `rounds/40_contact_identification_substrate.md` records the 9/10 geometric
  versus force-bearing contact semantic failure.

- `rounds/39_unified_state_contract_plan.md` preregisters simultaneous learned
  position and analytic velocity.
- `rounds/39_unified_state_contract.md` records the accepted 10/10 unified state
  forecast milestone.

- `rounds/38_authoritative_physics_velocity_plan.md` preregisters analytic
  velocity authority under the common validity contract.
- `rounds/38_authoritative_physics_velocity.md` records the accepted 10/10
  hybrid architecture result.

- `rounds/37_conditional_velocity_authority_plan.md` preregisters source-only
  regional authority.
- `rounds/37_conditional_velocity_authority.md` records its 9/10 external
  failure and motivates authoritative analytic physics.

- `rounds/36_mechanism_heldout_velocity_plan.md` preregisters worst-mechanism
  cross-validation.
- `rounds/36_mechanism_heldout_velocity.md` records recovered interpolation
  robustness but insufficient source authority.

- `rounds/35_physics_residual_velocity_plan.md` preregisters learning against
  the Round 34 physics baseline.
- `rounds/35_physics_residual_velocity.md` records the 9/10 interpolation
  failure and motivates mechanism-held-out model selection.

- `rounds/34_velocity_identification_substrate_plan.md` preregisters the
  balanced moving-boundary velocity substrate.
- `rounds/34_velocity_identification_substrate.md` records its accepted 10/10
  identification and physics-baseline result.

- `rounds/33_velocity_head_plan.md` freezes the dedicated velocity-head test.
- `rounds/33_velocity_head.md` records its failed authority result and the need
  for a velocity-identifying, support-balanced substrate.

- `rounds/32_partial_forecast_contract_plan.md` preregisters explicit validity
  and consumer enforcement.
- `rounds/32_partial_forecast_contract.md` records the accepted 10/10 partial
  position-forecast contract.

- `rounds/31_invariant_aware_support_plan.md` preregisters invariant-aware
  source support and calibration coverage.
- `rounds/31_invariant_aware_support.md` records the 9/10 result and shows why
  unfamiliarity does not by itself validate a particular fallback.

- `rounds/30_quantity_specific_authority_plan.md` freezes the Round 30 question,
  controls, and gates before implementation.
- `rounds/30_quantity_specific_authority.md` records the failed 5/10 result and
  the near-zero-variance support-distance pathology.
- `rounds/52_frozen_teacher_forced_sequence_audit_plan.md` preregisters the
  no-retraining sequence slices, physical envelopes, and frozen gates.
- `rounds/52_frozen_teacher_forced_sequence_audit.md` records 10/10 acceptance
  across transition depth and action history, while excluding recursive rollout.
- `rounds/53_object_state_recursive_rollout_plan.md` freezes recursive
  substitution, support, baseline, closure, and refusal gates.
- `rounds/53_object_state_recursive_rollout.md` records the 9/10 diagnostic:
  state recursion is useful, but oracle force/impulse history blocks authority.
- `rounds/54_conditional_impulse_model_plan.md` preregisters positive-only,
  mechanism-worst model selection and proper-score/interval transfer gates.
- `rounds/54_conditional_impulse_model.md` records 10/10 conditional impulse
  acceptance and preserves the not-yet-integrated recursive boundary.
- `rounds/55_closed_endogenous_history_rollout_plan.md` freezes the identity-
  bound adapter, exact history recurrence, and no-oracle rollout gates.
- `rounds/55_closed_endogenous_history_rollout.md` records 10/10 acceptance of
  bounded five-transition closed endogenous recurrence.
- `rounds/56_counterfactual_action_ranking_plan.md` freezes matched action-only
  interventions, ordered ranking, top-set, and causal tie-stability gates.
- `rounds/56_counterfactual_action_ranking.md` records the 9/10 rejection caused
  by false contact/velocity separation among simulator-tied actions.
- `rounds/57_causal_effect_factorization_plan.md` preregisters source-only global
  effect-threshold selection and reference projection.
- `rounds/57_causal_effect_factorization.md` records the 8/10 rejection and
  demonstrates why effects must be quantity-specific.
- `rounds/58_quantity_specific_effect_factorization_plan.md` preregisters four
  independently selected magnitude-score gates and projections.
- `rounds/58_quantity_specific_effect_factorization.md` records the 8/10
  rejection and motivates learned paired causal-effect classifiers.
- `rounds/59_paired_effect_classifier_plan.md` preregisters four source-fit
  probabilistic classifiers and projected counterfactual gates.
- `rounds/59_paired_effect_classifier.md` records the 7/10 rejection caused by
  an impossible unseen reference-self false effect.
- `rounds/60_reference_effect_invariant_plan.md` preregisters the algebraic
  reference identity and unchanged-head transfer audit.
- `rounds/60_reference_effect_invariant.md` records 10/10 acceptance of one-step
  matched quantity-effect and counterfactual outcome ranking.
- `rounds/61_dimensioned_task_objective_plan.md` preregisters explicit units,
  scales, weights, regret, sensitivity, and authority bindings.
- `rounds/61_dimensioned_task_objective.md` records 10/10 one-step selection
  acceptance and the single-optimal-action diversity limitation.
- `rounds/62_decision_diversity_substrate_plan.md` preregisters six dimensioned
  oracle-only regimes and decision-diversity gates.
- `rounds/62_decision_diversity_substrate.md` records the 8/10 rejection: all
  groups respond to objectives, but only `fast_chase` and `idle` become optimal.
- `rounds/63_richer_physical_decision_substrate_plan.md` preregisters matched
  geometry, seven physical interventions, and unchanged objective auditing.
- `rounds/63_richer_physical_decision_substrate.md` records the 6/10 rejection:
  physical outcomes diversify, but monotone utility still selects two extremes.
- `rounds/64_dimensioned_target_state_objective_plan.md` preregisters terminal
  displacement, overshoot, contact, impulse, and effort semantics.
- `rounds/64_dimensioned_target_state_objective.md` records 10/10 acceptance of
  a six-action target-conditioned oracle decision benchmark.
- `rounds/65_goal_conditioned_predicted_selection_plan.md` preregisters a
  friction-blind learned outcome model and source-only cross-validation.
- `rounds/65_goal_conditioned_predicted_selection.md` records the 9/10 rejection
  and diagnoses non-interacting retract-versus-idle reversals.
- `rounds/66_geometric_no_interaction_invariant_plan.md` preregisters an exact
  separation-and-motion no-effect projection over the frozen Round 65 model.
- `rounds/66_geometric_no_interaction_invariant.md` records 10/10 acceptance of
  one-step target-conditioned selection from invariant-bound learned outcomes.
- `rounds/67_three_transition_planning_substrate_plan.md` preregisters an
  exhaustive matched depth-3 physical action tree and cumulative objective.
- `rounds/67_three_transition_planning_substrate.md` records the 7/10 rejection:
  the tree is valid, but one-step goals do not identify diverse plans.
- `rounds/68_horizon_scale_task_contract_plan.md` preregisters terminal-state,
  progress-timing, and cumulative-cost semantics on the frozen tree.
- `rounds/68_horizon_scale_task_contract.md` records 10/10 acceptance of an
  oracle-identifiable, decision-diverse three-transition planning benchmark.
- `rounds/69_recursive_authority_audit_plan.md` preregisters source-only support,
  depth coverage, full-state output, and abstention requirements.
- `rounds/69_recursive_authority_audit.md` records the 8/10 rejection caused by
  collapsed recursive coverage and missing y-position/velocity state outputs.
- `rounds/70_complete_sequential_transition_model_plan.md` preregisters full
  state outputs, sequential source training, and depth-wise authority gates.
- `rounds/70_complete_sequential_transition_model.md` records the 7/10 rejection:
  completeness/support pass, but three source accuracy gates fail.
- `rounds/71_factorized_balanced_transition_model_plan.md` preregisters
  independent physical heads and equal context-depth weighting.
- `rounds/71_factorized_balanced_transition_model.md` records the 7/10 rejection:
  shallow behavior improves, but deep interaction accuracy fails.
- `rounds/72_observable_interaction_regime_model_plan.md` preregisters a
  geometry-and-motion router, source population rules, and global fallbacks.
- `rounds/72_observable_interaction_regime_model.md` records the 8/10
  rejection: shallow and impulse forecasts improve, but unseen depth-2
  position and velocity reverse below persistence.
- `rounds/73_observable_temporal_contact_state_plan.md` preregisters a strict
  one-parent observable memory, source-only selection, and history ablation.
- `rounds/73_observable_temporal_contact_state.md` records the 9/10 rejection:
  temporal state repairs deep position and most velocity error, but unseen
  depth-2 velocity remains below its authority margin.
- `rounds/74_bounded_velocity_residual_plan.md` preregisters source-selected
  convex velocity shrinkage with exact preservation of other outputs.
- `rounds/74_bounded_velocity_residual.md` records the 9/10 rejection: every
  authority threshold passes, but source velocity degradation exceeds the
  frozen preservation limit.
- `rounds/75_constrained_joint_velocity_selection_plan.md` preregisters exact
  joint enumeration with source-depth preservation as feasibility.
- `rounds/75_constrained_joint_velocity_selection.md` records 10/10 acceptance
  of teacher-forced observable-history conditional transition authority.
- `rounds/76_closed_recursive_rollout_plan.md` preregisters support-aware closed
  state/memory recursion and downstream plan evaluation.
- `rounds/76_closed_recursive_rollout.md` records the 5/10 rejection caused by
  recursive error accumulation and calibration first-action disagreement.
- `rounds/77_scheduled_closed_state_training_plan.md` preregisters one-pass
  source-only generated-state mixing with frozen head identities.
- `rounds/77_scheduled_closed_state_training.md` records the 6/10 rejection:
  no mixture preserves teacher authority and recursion remains unstable.
- `rounds/78_iterative_on_policy_aggregation_plan.md` preregisters regenerated
  10% source updates with validation rollback and bounded iteration count.
- `rounds/78_iterative_on_policy_aggregation.md` records the 6/10 rejection:
  source recursion improves sharply but unseen preservation fails.
- `rounds/79_held_context_on_policy_selection_plan.md` preregisters five-fold
  mechanism-held iteration selection with an explicit rollback option.
- `rounds/79_held_context_on_policy_selection.md` records the 5/10 rejection:
  no iteration count is feasible and the selector rolls back to Round 75.
- `rounds/80_observable_episode_physics_latent_plan.md` preregisters an
  observable-only transition fingerprint and anti-confounding audit.
- `rounds/80_observable_episode_physics_latent.md` records the 7/10 rejection:
  some physical signal exists, but held identifiability and ordering fail.
- `rounds/81_factorial_mechanism_dataset_plan.md` preregisters a 48-context
  factorial physics tree and whole-friction-value latent validation.
- `rounds/81_factorial_mechanism_dataset.md` records 10/10 acceptance of the
  factorial substrate and offline episode-physics identifiability.
- `rounds/82_causal_calibration_probe_plan.md` preregisters exhaustive bounded
  causal-prefix selection without external or sibling reads.
- `rounds/82_causal_calibration_probe.md` records 10/10 acceptance of a single
  0.2-second active probe for online episode-physics identification.
- `rounds/83_latent_conditioned_transition_plan.md` preregisters causal post-
  probe transition conditioning with whole-friction validation.
- `rounds/83_latent_conditioned_transition.md` records the 8/10 rejection: mean
  transfer improves, but worst-fold preservation and contact authority fail.
- `rounds/84_factorized_latent_transition_plan.md` preregisters separate
  continuous/contact heads and worst-mechanism robust blending.
- `rounds/84_factorized_latent_transition.md` records 10/10 acceptance of
  factorized causal-latent teacher-forced transition authority.
- `rounds/85_closed_post_probe_rollout_plan.md` preregisters a frozen two-step
  recursive audit with predicted child object states.
- `rounds/85_closed_post_probe_rollout.md` records 10/10 acceptance of two-step
  simulated closed post-probe rollout authority.
- `rounds/86_long_horizon_uncertainty_plan.md` preregisters an independent
  ten-step substrate with source-calibrated uncertainty and abstention.
- `rounds/86_long_horizon_uncertainty.md` records the 9/10 rejection: uncertainty
  passes, but untouched horizon-10 prediction loses to persistence.
- `rounds/87_conservative_state_anchoring_plan.md` preregisters source-selected
  bounded anchoring of recursive state to the trusted post-probe observation.
- `rounds/87_conservative_state_anchoring.md` records 10/10 acceptance of
  conservative ten-step closed simulated prediction authority.
- `rounds/88_uncertainty_aware_program_ranking_plan.md` preregisters four
  terminal objectives, oracle regret, and confidence/support abstention.
- `rounds/88_uncertainty_aware_program_ranking.md` records rejection: prediction
  authority does not transfer to counterfactual program ordering.
- `rounds/89_program_outcome_correction_plan.md` preregisters a goal-independent
  terminal physical-outcome correction with complete-friction validation.
- `rounds/89_program_outcome_correction.md` records the 6/10 rejection: regret
  improves substantially, but ordering and latent-dependence gates still fail.
- `rounds/90_ordered_factorized_program_outcome_plan.md` preregisters exact
  ordered actions, interaction traces, factorized heads, and robust cost ranges.
- `rounds/90_ordered_factorized_program_outcome.md` records the 6/10 rejection:
  ordering improves again but regret and correlation remain below authority.
- `rounds/91_antisymmetric_pairwise_ranking_plan.md` preregisters an exactly
  antisymmetric, goal-conditioned, whole-friction-validated decision head.
- `rounds/91_antisymmetric_pairwise_ranking.md` records the 9/10 rejection:
  ranking is strong, but the causal latent contributes no measurable error
  improvement.
- `rounds/92_causal_intervention_ranking_plan.md` preregisters matched physical
  interventions and bilinear causal-latent/action ranking.
- `rounds/92_causal_intervention_ranking.md` records the 10/11 rejection:
  decision dependence passes strongly, but pair-error dependence misses its
  frozen threshold.
- `rounds/93_dimensioned_mechanism_bottleneck_plan.md` preregisters six named
  physical probe coordinates and mechanism/goal/action interactions.
- `rounds/93_dimensioned_mechanism_bottleneck.md` records the 12/13 rejection:
  every decision gate passes, while pair-error dependence misses by 0.199
  percentage points.
- `rounds/94_authority_constrained_selection_plan.md` preregisters scientific
  feasibility before performance ordering, with no architecture changes.
- `rounds/94_authority_constrained_selection.md` records 14/14 acceptance of
  offline dimensioned causal ranking for fixed simulated candidates.
- `rounds/95_receding_horizon_execution_plan.md` preregisters fresh-reset,
  safety-supervised, realized-cost receding-horizon simulation.
- `rounds/95_receding_horizon_execution.md` records the 6/9 rejection: execution
  is valid and reproducible, but open-loop ranking does not become an effective
  state-feedback controller.
- `rounds/96_state_conditioned_cost_to_go_plan.md` preregisters multi-depth
  fixed and source on-policy cost-to-go learning with state/mechanism ablations.
- `rounds/96_state_conditioned_cost_to_go.md` records the 7/10 rejection: state
  and mechanism matter, but scalar cost prediction and ranking remain weak.
- `rounds/97_factorized_state_terminal_outcome_plan.md` preregisters
  goal-independent physical terminal quantities and analytic objective replay.
- `rounds/97_factorized_state_terminal_outcome.md` records the 8/10 rejection:
  physical prediction improves sharply, but state dependence and untouched
  ranking remain below authority.
- `rounds/98_matched_state_branching_plan.md` preregisters exact replayed-state
  sibling branches across the twelve-program library.
- `rounds/98_matched_state_branching.md` records the 8/10 rejection: exact
  branching and regret pass, but unique anchor depths preserve a state proxy.
- `rounds/99_same_depth_state_branching_plan.md` preregisters four diverse
  equal-length anchors with constant progress and exact sibling branching.
- `rounds/99_same_depth_state_branching.md` records the 8/10 rejection: state
  dependence is established, but mechanism interactions overfit and ranking
  remains below authority.
- `rounds/100_block_regularized_terminal_outcome_plan.md` preregisters separate
  base/state and mechanism penalties on the unchanged matched dataset.
- `rounds/100_block_regularized_terminal_outcome.md` records the 6/10 rejection:
  block penalties cannot make state and mechanism jointly necessary.
- `rounds/101_quantity_specific_terminal_heads_plan.md` preregisters four
  interpretable mechanism-output masks on the unchanged matched population.
- `rounds/101_quantity_specific_terminal_heads.md` records the 9/10 rejection:
  both causal dependencies pass, but fine-grained candidate ranking does not.
- `rounds/102_paired_local_physical_effects_plan.md` preregisters an integrable
  residual field trained by antisymmetric sibling differences.
- `rounds/102_paired_local_physical_effects.md` records the 7/11 rejection:
  regret improves, but the full correction basis overfits local effects.
- `rounds/103_structured_physical_contrast_plan.md` preregisters three nested,
  SI-grounded local contrast bases.
- `rounds/103_structured_physical_contrast.md` records the 8/12 rejection:
  regret passes, but state diversity, dependence, and full ordering do not.
- `rounds/104_expanded_same_depth_interventions_plan.md` preregisters twelve
  equal-depth histories and independent state-coverage thresholds.
- `rounds/104_expanded_same_depth_interventions.md` records the 8/12 rejection:
  exact scale passes, but the shared probe episode prevents dynamic diversity.
- `rounds/105_probe_task_episode_isolation_plan.md` preregisters a hard reset
  between mechanism identification and task-state construction.
- `rounds/105_probe_task_episode_isolation.md` records the 9/13 rejection:
  coverage is repaired, while the linear contact representation remains weak.
- `rounds/106_nonlinear_contact_geometry_plan.md` preregisters radial,
  contact-hinge, and bounded time-to-contact bases.
- `rounds/106_nonlinear_contact_geometry.md` records the 9/13 rejection: state
  and ordering improve, while mechanism-conditioned local effects remain weak.
- `rounds/107_sparse_mechanism_state_action_plan.md` preregisters three sparse
  mechanism–state–action sets with separate block penalties.
- `rounds/107_sparse_mechanism_state_action.md` records the 10/14 rejection:
  sparse products do not resolve cross-mechanism state confounding.
- `rounds/108_cross_mechanism_controlled_states_plan.md` preregisters exact
  geometry/friction crossing with zero initial object velocity.
- `rounds/108_cross_mechanism_controlled_states.md` records the 8/12 rejection:
  the task-settle step evolves states before the causal branch.
- `rounds/109_prephysics_state_intervention_plan.md` preregisters zero physics
  substeps between canonical task initialization and candidate execution.
- `rounds/109_prephysics_state_intervention.md` records the 9/13 rejection:
  exact crossing passes, but residual-only ablations are incomplete.
- `rounds/110_whole_system_ablation_plan.md` preregisters matched ablations of
  both the absolute baseline and local correction.
- `rounds/110_whole_system_ablation.md` records the 9/10 rejection: causal
  dependence passes, while source regret narrowly misses authority.
- `rounds/111_decision_relevant_physical_pairs_plan.md` preregisters source-only
  analytic relevance weighting with goal-independent inference.
- `rounds/111_decision_relevant_physical_pairs.md` records the 10/11 rejection:
  relevance weighting worsens source ranking.
- `rounds/112_residual_gain_calibration_plan.md` preregisters source-only scalar
  calibration of the goal-independent local physical residual.
- `rounds/112_residual_gain_calibration.md` records the 11/11 bounded acceptance:
  gain `0.5` passes physical, causal-dependence, and ranking authorities.
- `rounds/113_dynamic_state_transfer_plan.md` preregisters velocity-at-creation,
  four transfer partitions, and frozen model parameters.
- `rounds/113_dynamic_state_transfer.md` records the 12/12 bounded acceptance
  across source, velocity, friction, and joint external partitions.
- `rounds/114_dynamic_receding_horizon_plan.md` preregisters goal-external,
  safety-supervised realized execution against three baselines.
- `rounds/114_dynamic_receding_horizon.md` records the 9/10 rejection: greedy
  four-step replanning loses to the full fixed program on untouched episodes.
- `rounds/115_recursive_physical_rollout_plan.md` preregisters full-program
  composition through predicted physical chunk states.
- `rounds/115_recursive_physical_rollout.md` records the 8/11 rejection:
  self-fed recursion collapses toward idle and degrades realized cost.
- `rounds/116_teacher_forced_closed_error_audit_plan.md` preregisters a paired
  no-training temporal error diagnosis at depths 4, 8, and 10.
- `rounds/116_teacher_forced_closed_error_audit.md` identifies a shared horizon
  representation failure before additional closed-state divergence.
- `rounds/117_phase_aware_transition_plan.md` preregisters balanced source
  training across depths 0, 4, and 8 with explicit phase/chunk semantics.
- `rounds/117_phase_aware_transition.md` records the 5/8 rejection: phase
  correction cannot repair the depth-zero predictor's later-state extrapolation.
- `rounds/118_inertial_phase_transition_plan.md` preregisters a dimensionally
  exact inertial reference with the Round 117 protocol otherwise frozen.
- `rounds/118_inertial_phase_transition.md` records the 8/8 teacher-forced
  acceptance at every depth and transfer partition.
- `rounds/119_closed_inertial_prediction_plan.md` preregisters no-training
  recursive prediction with the accepted checkpoint.
- `rounds/119_closed_inertial_prediction.md` records the 9/10 rejection: only
  held-out-friction depth-10 rank correlation narrowly misses authority.
- `rounds/120_closed_residual_gain_plan.md` preregisters source-only scalar
  calibration of the learned correction around the exact inertial baseline.
- `rounds/120_closed_residual_gain.md` records 8/8 acceptance of gain `0.75`
  across every closed source and sealed transfer depth.
- `rounds/121_calibrated_receding_horizon_plan.md` preregisters realized
  full-horizon replanning against four frozen policies.
- `rounds/121_calibrated_receding_horizon.md` records the 9/10 rejection caused
  only by the old fixed policy on held-out friction.
- `rounds/122_friction_control_failure_audit_plan.md` preregisters immutable
  record-level failure localization.
- `rounds/122_friction_control_failure_audit.md` accepts the exact diagnostic
  and prioritizes a matched commitment intervention.
- `rounds/123_matched_commitment_audit_plan.md` preregisters identical-model,
  identical-first-decision commitment versus replanning.
- `rounds/123_matched_commitment_audit.md` rules out commitment as the repair;
  replanning has lower mean cost on every partition.
- `rounds/124_predictor_policy_ranking_audit_plan.md` preregisters matched
  initial-ranking reconstruction against crossed realized programs.
- `rounds/124_predictor_policy_ranking_audit.md` localizes the friction advantage
  to a transferable old-model preference for idle programs.
- `rounds/125_passive_decay_audit_plan.md` preregisters frozen idle prediction
  against already-realized quiescent trajectories.
- `rounds/125_passive_decay_audit.md` confirms that constant-velocity inertia
  misses rapid passive decay under held-out velocity.
- `rounds/126_passive_decay_transition_plan.md` preregisters source-only
  exponential decay for exactly quiescent chunks.
- `rounds/126_passive_decay_transition.md` records 8/8 acceptance of
  `lambda = 1.0 s^-1` with active predictions unchanged.
- `rounds/127_passive_decay_receding_horizon_plan.md` preregisters exact
  realized controller replay with immutable baselines.
- `rounds/127_passive_decay_receding_horizon.md` records the 9/10 rejection:
  behavior improves everywhere but still misses the old-fixed transfer gate.
- `rounds/128_residual_control_gap_audit_plan.md` preregisters record-only
  localization of the remaining controller gap.
- `rounds/128_residual_control_gap_audit.md` identifies a positive-lateral
  directional asymmetry rather than a remaining idle failure.
- `rounds/129_reflection_equivariance_audit_plan.md` preregisters layered
  reflection tests for actions, programs, model, objective, substrate, and data.
- `rounds/129_reflection_equivariance_audit.md` localizes both missing program
  mirrors and model error beyond the substrate asymmetry.
- `rounds/130_reflection_closed_programs_plan.md` preregisters three exact mirror
  additions without changing any original program.
- `rounds/130_reflection_closed_programs.md` accepts a 15-program, 100%-closed
  suite and leaves model equivariance as the active failure.
- `rounds/131_reflection_equivariant_transition_plan.md` preregisters an exact,
  training-free reflection-group average under frozen prediction authorities.
- `rounds/131_reflection_equivariant_transition.md` records the 7/8 rejection:
  exact equivariance and source authority pass, but sealed transfer does not.
- `rounds/132_balanced_lateral_velocity_audit_plan.md` preregisters fresh,
  exactly paired `+/-0.06 m/s` simulator and model reflection evidence.
- `rounds/132_balanced_lateral_velocity_audit.md` accepts 7/7 diagnostic gates
  and localizes approximate substrate symmetry to contact-rich programs.
- `rounds/133_contact_asymmetry_localization_plan.md` preregisters order,
  process-isolation, repeatability, contact-event, and solver-factor tests.
- `rounds/133_contact_asymmetry_localization.md` accepts 7/7 diagnostic gates,
  rules out reset/process artifacts, and isolates solver sensitivity next.
- `rounds/134_solver_ensemble_symmetry_plan.md` preregisters a six-setting,
  diagnostic-only numerical-contact symmetry ensemble.
- `rounds/134_solver_ensemble_symmetry.md` accepts 7/7 gates and identifies
  friction-formulation epistemic uncertainty rather than a stable residual.
- `rounds/135_solver_robust_uncertainty_plan.md` preregisters an unchanged
  equivariant mean with source-calibrated solver-robust intervals.
- `rounds/135_solver_robust_uncertainty.md` records the 7/8 rejection caused by
  contact/program-dependent sealed-transfer undercoverage.
- `rounds/136_program_conditional_uncertainty_plan.md` preregisters source-only
  reflection-orbit conformal radii dispatched by exact action program.
- `rounds/136_program_conditional_uncertainty.md` records the 7/8 rejection:
  program conditioning does not repair cone-off/friction transfer coverage.
- `rounds/137_observable_risk_scaled_uncertainty_plan.md` preregisters disjoint
  source-fit/calibration roles for an invariant continuous uncertainty scale.
- `rounds/137_observable_risk_scaled_uncertainty.md` records the 6/8 rejection:
  the linear log-scale under-covers low-friction transfer and develops vacuous
  high-risk tails.
- `rounds/138_bounded_nonlinear_conditional_uncertainty_plan.md` preregisters a
  bounded nonlinear residual-quantile model with disjoint conformal correction.
- `rounds/138_bounded_nonlinear_conditional_uncertainty.md` records the 7/8
  rejection and localizes failure to observable source-support distance.
- `rounds/139_source_support_selective_authority_plan.md` preregisters a frozen,
  source-calibrated interval-or-abstain authority boundary.
- `rounds/139_source_support_selective_authority.md` records the 7/8 rejection:
  selection improves pooled validity but misses cone-off/no-contact structure.
- `rounds/140_low_friction_noninteraction_source_audit_plan.md` preregisters new
  low-friction source evidence and a geometric noninteraction diagnostic.
- `rounds/140_low_friction_noninteraction_source_audit.md` accepts the 7/7
  diagnostic and separates a no-contact mean violation from contact uncertainty.
- `rounds/141_noninteraction_invariant_expanded_uncertainty_plan.md` preregisters
  analytic zero impulse, expanded source training, and fresh sealed frictions.
- `rounds/141_noninteraction_invariant_expanded_uncertainty.md` records the 7/8
  rejection: the invariant succeeds but cone-off friction `0.22` shifts support.
- `rounds/142_low_friction_mechanism_latent_continuity_audit_plan.md`
  preregisters a dense six-solver mechanism-fingerprint continuity audit.
- `rounds/142_low_friction_mechanism_latent_continuity_audit.md` accepts the
  6/6 diagnostic and identifies deterministic contact-mode transitions that
  make scalar friction an insufficient support coordinate.
- `rounds/143_probe_space_source_anchor_selection_plan.md` preregisters
  deterministic, cone-stratified source selection in observable probe space.
- `rounds/143_probe_space_source_anchor_selection.md` accepts the 7/7 design
  audit and shows much tighter coverage than equal-size uniform sampling.
- `rounds/144_probe_space_anchor_source_acquisition_plan.md` preregisters
  deterministic full-rollout acquisition at the cone-specific anchors.
- `rounds/144_probe_space_anchor_source_acquisition.md` accepts the reproduced
  17,280-program, 172,800-transition anchor-source dataset.
- `rounds/145_anchor_fit_calibration_role_assignment_plan.md` preregisters a
  target-blind, cone-stratified fit/calibration manifest.
- `rounds/145_anchor_fit_calibration_role_assignment.md` accepts the 7/7
  manifest audit and records nontrivial opposite-role probe gaps.
- `rounds/146_regime_aware_equivariant_transition_plan.md` preregisters the
  transition-level hybrid physics model and disjoint conformal calibration.
- `rounds/146_regime_aware_equivariant_transition.md` accepts the 8/8 one-step
  source-regime model with exact physics composition and bounded uncertainty.
- `rounds/147_reserved_off_grid_transition_validation_plan.md` preregisters the
  first frozen-checkpoint evaluation on never-generated off-grid frictions.
- `rounds/147_reserved_off_grid_transition_validation.md` accepts all 9 gates
  for one-step transfer across 64,800 untouched physical transitions.
- `rounds/148_recursive_off_grid_rollout_audit_plan.md` preregisters the first
  fully recursive ten-step audit using predicted state and contact history.
- `rounds/148_recursive_off_grid_rollout_audit.md` records the 6/9 rejection and
  localizes failure to self-conditioned velocity/contact distribution shift.
- `rounds/149_source_on_policy_state_intervention_acquisition_plan.md`
  preregisters source-only simulator branches from recursively predicted states.
- `rounds/149_source_on_policy_state_intervention_acquisition.md` accepts the
  byte-reproduced 87,480-record training-ready intervention substrate without
  fitting or selecting a model.
- `rounds/150_user_runnable_recursive_training_recipe_plan.md` freezes the next
  configuration-driven, user-owned training boundary; recipe construction runs
  no training and preserves calibration and future-test isolation.
- `rounds/150_user_runnable_recursive_training_recipe.md` accepts the 8/8
  resolve-only recipe infrastructure with deterministic relocated packages,
  strict leakage refusals, and zero fitter calls.
- `rounds/151_recursive_dataset_embodiment_onboarding.md` accepts the 8/8
  semantic dataset/embodiment compatibility dry run and records its
  reference-fixture and heuristic-estimate limits.
- `rounds/152_streaming_record_derived_coverage.md` derives coverage from all
  accepted records with bounded memory and supersedes the declared fixture
  envelope with a correctly refused combined-data compatibility result.
- `rounds/153_out_of_envelope_physical_data_policy.md` accepts the no-clipping
  separation between retained extreme physical outcomes and bounded deployment
  authority.
- `rounds/154_integrated_training_readiness_lifecycle.md` accepts the unified
  validate/resolve/inspect lifecycle while keeping training launch disabled.
- `rounds/155_operator_isolated_self_service_readiness.md` accepts the
  repository-external create/validate/resolve/inspect pilot with automatic
  input hashing, byte-identical reproduction, and zero training calls.
- `rounds/156_independent_canonical_input_expressivity.md` accepts one newly
  authored record-backed dataset/recipe/policy/embodiment set and replaces
  historical identity/count locks with semantic readiness invariants.
- `rounds/157_transitive_portable_dataset_ingestion.md` accepts safe recursive
  ingestion of path-bearing dataset artifacts, source deletion, relocation,
  lineage rebinding, and post-ingestion integrity enforcement.
- `rounds/158_streaming_record_semantics.md` accepts bounded-memory
  pre/action/post record validation and independent coverage/envelope
  re-derivation before and after portable ingestion.
- `rounds/159_exact_program_trajectory_continuity.md` accepts complete ordered
  nine-step programs with exact post-to-next-pre recurrence and invariant
  mechanism/role metadata.
- `rounds/160_causal_split_group_isolation.md` accepts exclusive-role causal
  groups plus exact initial-state and identity-free trajectory-content leakage
  checks that survive program renaming.
- `rounds/161_resolution_grounded_near_duplicate_isolation.md` accepts
  dimensioned cross-role physical distance with an inclusive one-resolution
  exclusion boundary.
- `rounds/162_sealed_future_test_lifecycle.md` accepts a nonempty split-audited
  future-test reservation that binds readiness without copying test bytes and
  opens only through a separate evaluation-only command.
- `rounds/163_prediction_submission_metric_evaluation_plan.md` preregisters the
  candidate-bound prediction and dimensioned metric-only evaluation contract.
- `rounds/163_prediction_submission_metric_evaluation.md` accepts all 9 gates
  for complete external submissions, exact ID joins, and fitting-free metrics.
- `rounds/164_candidate_blind_stratified_evaluation_plan.md` preregisters frozen
  mechanism/contact/depth strata, support rules, and private lineage separation.
- `rounds/164_candidate_blind_stratified_evaluation.md` accepts all 9 gates,
  exposes a mechanism-local failure, and refuses under-supported depth metrics.
- `rounds/165_expanded_cluster_aware_evaluation_plan.md` preregisters four new
  causal programs and deterministic whole-program bootstrap intervals.
- `rounds/165_expanded_cluster_aware_evaluation.md` accepts all 9 gates, makes
  every depth reportable, and proves within-program duplication invariance.
- `rounds/166_bootstrap_coverage_audit_plan.md` preregisters known-population
  coverage testing for percentile bootstrap and a BCa fallback.
- `rounds/166_bootstrap_coverage_audit.md` accepts a 9/9 falsification: neither
  nominal 90% method is calibrated across the three audited cluster regimes.
- `rounds/167_bounded_finite_sample_concentration_plan.md` preregisters bounded
  cluster loss, Hoeffding coverage, width, and mandatory abstention gates.
- `rounds/167_bounded_finite_sample_concentration.md` accepts all 9 gates under
  bounded-independent-cluster assumptions while withholding deployment authority.
- `rounds/168_trial_session_reset_provenance_plan.md` preregisters exact causal
  trial/reset/log mappings and portable operator evidence ingestion.
- `rounds/168_trial_session_reset_provenance.md` accepts all 9 structural gates
  while withholding external attestation and physical independence.
- `rounds/169_external_trust_attestation_plan.md` preregisters pinned Ed25519
  roots, dual signer roles, expiry, revocation, and exact provenance binding.
- `rounds/169_external_trust_attestation.md` accepts all 9 test-domain trust
  gates while withholding physical and trust-governance authority.
- `rounds/170_fail_closed_authority_composition_plan.md` preregisters eleven
  conjunctive premises and the exact four-blocker analytical denial.
- `rounds/170_fail_closed_authority_composition.md` accepts all 9 gates for a
  recursively verified denied certificate that resists rehashed promotion.
- `rounds/171_physical_governance_onboarding_plan.md` preregisters exact blocker
  templates, forbidden substitutes, and a permanently nongranting preflight.
- `rounds/171_physical_governance_onboarding.md` accepts all 9 gates, rejects
  analytical substitutes, and preserves denial for production-shaped fixtures.
- `rounds/172_checkpoint_neutral_runtime_abi_plan.md` preregisters the
  framework-neutral inference boundary and proposal-only authority.
- `rounds/172_checkpoint_neutral_runtime_abi.md` accepts all 9 gates for matched
  physical/virtual causal reasoning without training or command execution.
- `rounds/173_trainable_dynamics_plugin_plan.md` preregisters learned structured
  dynamics behind the frozen runtime boundary.
- `rounds/173_trainable_dynamics_plugin.md` accepts all 9 gates for deterministic
  fitting, safe checkpoint export, ABI inference, and support abstention.
- `39_internal_reasoning_design_lessons.md` records de-identified, non-evidentiary
  design hypotheses about multi-horizon abstraction, branch equivalence, causal
  persistence, consequence-aware risk, and closed-loop correction.
- `rounds/174_multi_horizon_causal_abstraction_plan.md` preregisters the
  equivalence map, dimensioned Newtonian invariants, and falsification cases.
- `rounds/174_multi_horizon_causal_abstraction.md` accepts all 9 gates for
  reconvergent compression with persistent and rare-risk branch retention.
- `rounds/175_heldout_causal_abstraction_calibration_plan.md` preregisters
  leakage-safe threshold selection under regret and hazard constraints.
- `rounds/175_heldout_causal_abstraction_calibration.md` accepts all 9 gates with
  75% held-out compression, full action agreement, and zero hazard merges.
- `rounds/176_trajectory_derived_causal_quantities_plan.md` preregisters causal
  persistence and risk derivation from complete structured trajectories.
- `rounds/176_trajectory_derived_causal_quantities.md` accepts all 9 gates for
  isolated raw-to-derived calibration and held-out evaluation.
- `rounds/177_empirical_resolution_reference_discovery_plan.md` preregisters
  repeat-based physical scales and same-action medoid references.
- `rounds/177_empirical_resolution_reference_discovery.md` accepts all 9 gates.
- `rounds/178_cross_session_sensor_scale_stability_plan.md` preregisters
  multi-device/environment stability and coverage gates.
- `rounds/178_cross_session_sensor_scale_stability.md` accepts all 9 gates while
  withholding physical authority from analytical sessions.
- `rounds/179_calibration_traceability_composition_plan.md` preregisters
  device-certificate-session and uncertainty-budget composition.
- `rounds/179_calibration_traceability_composition.md` accepts all 9 gates while
  withholding authority from the analytical metrology chain.
- `rounds/180_uncertainty_aware_causal_persistence_plan.md` preregisters
  dimensionless uncertainty propagation and interval-safe binning.
- `rounds/180_uncertainty_aware_causal_persistence.md` accepts all 9 gates.
- `rounds/181_covariance_aware_persistence_uncertainty_plan.md` preregisters full
  covariance, temporal inflation, and held-out coverage.
- `rounds/181_covariance_aware_persistence_uncertainty.md` accepts all 9 gates.
- `rounds/182_regime_conditional_covariance_plan.md` preregisters five exact
  regimes, support gates, conditional coverage, and abstention.
- `rounds/182_regime_conditional_covariance.md` accepts all 9 gates.
- `rounds/183_observable_regime_inference_plan.md` preregisters observable-only
  threshold fitting and ambiguity abstention.
- `rounds/183_observable_regime_inference.md` accepts all 9 gates.
- `rounds/184_overlapping_regime_uncertainty_plan.md` preregisters independent
  regime plausibility and maximum-bound composition.
- `rounds/184_overlapping_regime_uncertainty.md` accepts all 10 gates.
- `rounds/185_multilabel_regime_calibration_plan.md` preregisters independent
  score calibration, proper scoring, and joint-label retention.
- `rounds/185_multilabel_regime_calibration.md` accepts all 10 gates.
- `rounds/186_continuous_calibration_shift_audit_plan.md` preregisters isotonic
  calibration and fail-closed shift auditing.
- `rounds/186_continuous_calibration_shift_audit.md` accepts all 10 gates.
- `rounds/187_label_free_shift_monitoring_plan.md` preregisters finite-sample
  online score monitoring and its concept-shift limitation.
- `rounds/187_label_free_shift_monitoring.md` accepts all 10 gates.
- `rounds/188_sequential_shift_governance_plan.md` preregisters lifetime alpha
  spending, suspension, and no-auto-resume governance.
- `rounds/188_sequential_shift_governance.md` accepts all 10 gates.
- `rounds/189_authorized_recalibration_promotion_plan.md` preregisters
  immutable proposal, independent validation, and shadow-only promotion.
- `rounds/189_authorized_recalibration_promotion.md` accepts all 10 gates while
  refusing runtime activation and all physical authority.
- `rounds/190_paired_shadow_rollback_plan.md` preregisters simultaneous paired
  non-inferiority and independent rollback qualification.
- `rounds/190_paired_shadow_rollback.md` accepts all 10 gates across five
  physical regimes without creating an activation path.
- `rounds/191_causal_disagreement_localization_plan.md` preregisters
  resolution-normalized intervention-effect estimands and mechanism-wise tests.
- `rounds/191_causal_disagreement_localization.md` accepts all 10 gates across
  four physical mechanisms without granting execution authority.
- `rounds/192_support_aware_causal_transport_plan.md` preregisters dimensionless
  similarity support and held-context transport estimands.
- `rounds/192_support_aware_causal_transport.md` accepts all 10 gates across
  robot and virtual domains with out-of-support abstention.
- `rounds/193_topology_aware_physical_support_plan.md` preregisters normalized
  local-density support and connected-component topology.
- `rounds/193_topology_aware_physical_support.md` accepts all 10 gates and
  detects unsupported holes hidden inside valid marginal ranges.
- `rounds/194_source_only_topology_stability_plan.md` preregisters robust
  source-session scales and persistent-topology radius selection.
- `rounds/194_source_only_topology_stability.md` accepts all 10 gates without
  reading query contexts or target labels.
- `rounds/195_session_cluster_bootstrap_topology_plan.md` preregisters
  source-session cluster resampling and parameter intervals.
- `rounds/195_session_cluster_bootstrap_topology.md` accepts all 10 gates across
  32 complete selector reruns.
- `rounds/196_session_contamination_breakdown_plan.md` preregisters empirical
  influence and breakdown under two session-contamination mechanisms.
- `rounds/196_session_contamination_breakdown.md` accepts all 10 audit gates and
  exposes a 5% empirical breakdown rather than claiming robustness.
- `rounds/197_session_consensus_quarantine_plan.md` preregisters unique
  one-session quarantine and density-corrected reference comparison.
- `rounds/197_session_consensus_quarantine.md` accepts all 10 corrective gates,
  eliminating observed breakdown through 25% for both frozen fault families.
- `rounds/198_reproducible_physical_novelty_plan.md` preregisters independent
  repeatability, density, separation, and physical-consistency gates.
- `rounds/198_reproducible_physical_novelty.md` accepts all 10 gates while
  withholding automatic support expansion.
- `rounds/199_sealed_novelty_integration_plan.md` preregisters topology-isolated
  proposal and sealed old/new regional evaluation.
- `rounds/199_sealed_novelty_integration.md` accepts all 10 experiment gates
  while leaving integration and support expansion unapplied.
- `rounds/200_interface_forgetting_audit_plan.md` preregisters 24 old-retention
  strata and mandatory unsupported-interface abstention.
- `rounds/200_interface_forgetting_audit.md` accepts all 10 milestone gates
  without applying or promoting integration.
- `rounds/201_authorized_experimental_training_package_plan.md` preregisters
  immutable artifacts, independent authorization, and a zero-training dry run.
- `rounds/201_authorized_experimental_training_package.md` accepts all 10 gates
  and is ready only for explicit operator-initiated experimental training.
- `rounds/202_signed_external_result_ingestion_plan.md` preregisters Ed25519
  operator/auditor signatures, safe artifacts, lineage, and replay refusal.
- `rounds/202_signed_external_result_ingestion.md` accepts all 10 gates and
  quarantines verified results without loading checkpoints.
- `rounds/201_authorized_experimental_training_package_plan.md` preregisters
  immutable artifacts, independent authorization, and a zero-training dry run.
- `rounds/201_authorized_experimental_training_package.md` accepts all 10 gates
  and is ready only for explicit operator-initiated experimental training.
- `rounds/195_session_cluster_bootstrap_topology_plan.md` preregisters
  source-session cluster resampling and parameter intervals.
- `rounds/195_session_cluster_bootstrap_topology.md` accepts all 10 gates across
  32 complete selector reruns.
- `rounds/183_observable_regime_inference_plan.md` preregisters observable-only
  threshold fitting and ambiguity abstention.
- `rounds/183_observable_regime_inference.md` accepts all 9 gates.
# Round 203 rooted trust and revocation

- `rounds/203_rooted_trust_revocation_plan.md` preregisters a pinned Ed25519
  root, time-bounded role certificates, a signed freshness-bounded revocation
  list, and rollback protection.
- `rounds/203_rooted_trust_revocation.md` accepts all 10 fixture protocol gates
  while leaving the externally verified result quarantined and unloaded.

# Round 204 dual-control root rotation

- `rounds/204_dual_control_root_rotation_plan.md` preregisters hash-linked,
  consecutive-epoch normal rotation and unanimous emergency recovery.
- `rounds/204_dual_control_root_rotation.md` accepts all 10 fixture gates and
  composes the rotated root with certificate and CRL resolution.

# Round 205 witnessed append-only trust journal

- `rounds/205_witnessed_trust_journal_plan.md` preregisters canonical hash-chain
  and independently witnessed restart-recovery invariants.
- `rounds/205_witnessed_trust_journal.md` accepts all 11 gates and proves the
  recovered state can authorize the next valid root rotation.

# Round 206 cross-client witness consistency

- `rounds/206_cross_client_witness_consistency_plan.md` preregisters quorum
  intersection, exact history-prefix compatibility, and equivocation evidence.
- `rounds/206_cross_client_witness_consistency.md` accepts all 11 gates,
  selecting valid advancement while suspending same- and later-epoch forks.

# Round 207 bounded publication receipts

- `rounds/207_bounded_publication_receipts_plan.md` preregisters signed timing,
  requested-entry inclusion, snapshot binding, and predecessor consistency.
- `rounds/207_bounded_publication_receipts.md` accepts all 11 gates and composes
  the published head with Round 206's selected latest head.

# Round 208 compact Merkle proofs

- `rounds/208_compact_merkle_proofs_plan.md` defines the domain-separated custom
  Merkle Mountain Range and logarithmic proof-size claims.
- `rounds/208_compact_merkle_proofs.md` accepts 12/12 gates and 8,384 exhaustive
  small-tree properties while binding compact heads to Round 207 receipts.

# Round 209 multi-entry range consistency

- `rounds/209_range_consistency_vectors_plan.md` preregisters the honest
  `O(log n + k)` bound and independent-oracle requirement.
- `rounds/209_range_consistency_vectors.md` accepts 10/10 gates across 1,024
  size/range pairs and eight fixed custom-MMR vectors.

# Round 210 conservation-constrained collision dynamics

- `rounds/210_constrained_collision_dynamics_plan.md` preregisters held-out
  mechanisms, exact impact equations, baselines, invariants, and ablations.
- `rounds/210_constrained_collision_dynamics.md` accepts 11/11 gates after an
  unchanged passivity gate exposed and corrected a tangential-impulse sign error.

# Round 211 coupled multi-contact complementarity

- `rounds/211_coupled_multicontact_lcp_plan.md` defines the joint LCP and
  independent-pair ablation.
- `rounds/211_coupled_multicontact_lcp.md` accepts 11/11 gates over zero through
  three simultaneous candidate and active contacts.

# Round 212 sustained unilateral contact

- `rounds/212_sustained_unilateral_contact_plan.md` defines time-stepped gap and
  impulse complementarity under external forcing.
- `rounds/212_sustained_unilateral_contact.md` accepts 11/11 recursive held-out
  gates with static support invariance across three step sizes.

# Round 213 coupled sustained contact stack

- `rounds/213_coupled_sustained_stack_plan.md` combines time stepping and a
  shared-contact gap LCP with exact stack support-force predictions.
- `rounds/213_coupled_sustained_stack.md` accepts 11/11 held-out recursive gates.

# Round 214 sparse projected contact solver

- `rounds/214_sparse_projected_contact_solver_plan.md` preregisters projected
  residual convergence and the linear-per-sweep complexity claim.
- `rounds/214_sparse_projected_contact_solver.md` accepts 10/10 gates through
  128 coupled contacts and cross-checks 900 small exact systems.

# Round 215 sparse graph contact solver

- `rounds/215_sparse_graph_contact_solver_plan.md` defines CSR projected solving,
  explicit cyclic compliance, permutation invariance, and sparse storage gates.
- `rounds/215_sparse_graph_contact_solver.md` accepts 10/10 gates on branching
  and cyclic graphs through 128 contacts.

# Round 216 deadline-aware contact solver

- `rounds/216_deadline_aware_contact_solver_plan.md` defines deterministic term
  budgets, calibration-only relaxation selection, and no-partial-state abstention.
- `rounds/216_deadline_aware_contact_solver.md` accepts 11/11 gates and separates
  tight-budget refusal from larger-budget convergence on the same graph.

# Round 217 residual-progress early abstention

- `rounds/217_residual_progress_early_abstention_plan.md` preregisters a fixed
  residual pilot, source-only conservative calibration, and no-state refusal.
- `rounds/217_residual_progress_early_abstention.md` accepts 12/12 gates: a hard
  held-out solve refuses after 3,480 of 20,000 terms and recovers with more work.

# Round 218 condition-supported forecasting

- `rounds/218_condition_supported_forecast_plan.md` preregisters observable CSR
  support, source-only forecast slack, and zero-work unsupported refusal.
- `rounds/218_condition_supported_forecast.md` records a 10/13 negative result:
  support refusal works, but one global safety factor becomes unusably conservative.

# Round 219 regime-conditional contact forecasting

- `rounds/219_regime_conditional_forecast_plan.md` preregisters source-derived,
  label-free convergence regimes and separate conservative factors.
- `rounds/219_regime_conditional_forecast.md` accepts 12/12 held-out gates and
  repairs Round 218's over-refusal without weakening no-state abstention.

# Round 220 population-calibrated contact forecasting

- `rounds/220_population_calibrated_forecast_plan.md` defines disjoint structural,
  calibration, and evaluation roles with exact binomial gates.
- `rounds/220_population_calibrated_forecast.md` records a 4/6 negative calibration
  result; four infinite near-rigid ratios leave evaluation unopened.

# Round 221 adaptive residual-pilot forecasting

- `rounds/221_adaptive_pilot_forecast_plan.md` preregisters cumulative pilot
  checkpoints and preserves Round 220's untouched evaluation role.
- `rounds/221_adaptive_pilot_forecast.md` accepts 13/13 gates over 180 untouched
  cases with exact binomial bounds and fail-closed optimistic misses.

# Round 222 frictional cone contact reasoning

- `rounds/222_frictional_cone_contact_plan.md` defines the compliant quadratic
  objective, planar Coulomb wedges, and independent-reference gates.
- `rounds/222_frictional_cone_contact.md` accepts 11/11 gates through 32 coupled
  contacts with frictionless, permutation, and rotation cross-checks.

# Round 223 impulse-response contact-operator adapter

- `rounds/223_impulse_response_operator_adapter_plan.md` preregisters independent
  analytic and black-box probing backends plus corruption refusal.
- `rounds/223_impulse_response_operator_adapter.md` accepts 10/10 gates across
  168 chain, branching, and cyclic scenes through 16 contacts.

# Round 224 PyBullet impulse-response adapter

- `rounds/224_pybullet_impulse_adapter_plan.md` preregisters an SI-unit headless
  external-engine lifecycle and semantic-corruption gates.
- `rounds/224_pybullet_impulse_adapter.md` accepts 9/9 gates across 27 PyBullet
  scenes and three timesteps with native collisions intentionally disabled.

# Round 225 PyBullet native contact semantics

- `rounds/225_pybullet_native_contact_plan.md` defines spatial effective mass and
  controlled separation/stick/slip/impact comparisons.
- `rounds/225_pybullet_native_contact.md` records an 8/11 negative result exposing
  cone noninteraction failure and high-friction native-solver divergence.

# Round 226 normal-first Coulomb impact

- `rounds/226_normal_first_coulomb_plan.md` preregisters unilateral normal-first
  impact followed by bounded tangential dissipation.
- `rounds/226_normal_first_coulomb.md` records 9/11: the physical contradiction is
  repaired, while low-speed global PyBullet numerical parity remains rejected.

# Round 227 speed-supported native parity

- `rounds/227_speed_supported_native_parity_plan.md` preregisters source-frozen
  residual-speed support over three timesteps.
- `rounds/227_speed_supported_native_parity.md` records 9/10: conditional errors
  pass, but residual speed scales inversely rather than directly with timestep.

# Round 228 displacement-resolution native support

- `rounds/228_displacement_resolution_support_plan.md` preregisters the corrected
  dimensioned invariant `delta = residual_speed × timestep`.
- `rounds/228_displacement_resolution_support.md` accepts 11/11 gates over 180
  new impacts with correct inverse-timestep support.

# Round 229 multi-contact Coulomb complementarity

- `rounds/229_multicontact_coulomb_complementarity_plan.md` defines contact-wise
  normal complementarity and bounded tangential fixed points.
- `rounds/229_multicontact_coulomb_complementarity.md` accepts 12/12 gates through
  16 contacts with independent mode-enumeration references.

# Round 230 persistent frictional contact chain

- `rounds/230_persistent_frictional_chain_plan.md` composes gap-level recursive
  dynamics, external loads, and multi-contact friction.
- `rounds/230_persistent_frictional_chain.md` records 10/12: mechanics pass, but
  strict static authority exceeds fixed solver precision.

# Round 231 adaptive-precision persistent contact

- `rounds/231_adaptive_precision_persistent_plan.md` preregisters a metered
  residual ladder and consecutive-state convergence certificate.
- `rounds/231_adaptive_precision_persistent.md` accepts 12/12 gates and repairs
  Round 230's static failures without weakening thresholds.

# Round 232 observation and system identification

- `rounds/232_observation_system_identification_plan.md` defines bounded timestamped
  kinematics and active free/slide mechanism probes.
- `rounds/232_observation_system_identification.md` accepts 10/10 gates and improves
  downstream persistent-transition RMSE by 99.37% over the default baseline.
- `rounds/231_adaptive_precision_persistent.md` accepts 12/12 gates and repairs
  Round 230's static failures without weakening thresholds.

# Round 230 persistent frictional contact chain

- `rounds/230_persistent_frictional_chain_plan.md` composes gap-level recursive
  dynamics, external loads, and multi-contact friction.
- `rounds/230_persistent_frictional_chain.md` records 10/12: mechanics pass, but
  strict static authority exceeds fixed solver precision.

# Round 231 adaptive-precision persistent contact

- `rounds/231_adaptive_precision_persistent_plan.md` preregisters a metered
  residual ladder and consecutive-state convergence certificate.

# Round 225 PyBullet native contact semantics

- `rounds/225_pybullet_native_contact_plan.md` defines spatial effective mass and
  controlled separation/stick/slip/impact comparisons.
- `rounds/225_pybullet_native_contact.md` records an 8/11 negative result exposing
  cone noninteraction failure and high-friction native-solver divergence.

# Round 219 regime-conditional contact forecasting

- `rounds/219_regime_conditional_forecast_plan.md` preregisters source-derived,
  label-free convergence regimes and separate conservative factors.
- `rounds/219_regime_conditional_forecast.md` accepts 12/12 held-out gates and
  repairs Round 218's over-refusal without weakening no-state abstention.

# Round 217 residual-progress early abstention

- `rounds/217_residual_progress_early_abstention_plan.md` preregisters a fixed
  residual pilot, source-only conservative calibration, and no-state refusal.
- `rounds/217_residual_progress_early_abstention.md` accepts 12/12 gates: a hard
  held-out solve refuses after 3,480 of 20,000 terms and recovers with more work.
# Round 233 interval frictional prediction and action

- `rounds/233_interval_frictional_action_plan.md` preregisters exact interval
  propagation and a nongranting robust force-proposal rule.
- `rounds/233_interval_frictional_action.md` records a 9/10 negative result: the
  mechanics and robust selector pass, but sampled midpoint unsafety is not shown.
# Round 234 midpoint and robust safety divergence

- `rounds/234_midpoint_robust_divergence_plan.md` preregisters the logical and
  physical audit of Round 233's midpoint-ablation predicate.
- `rounds/234_midpoint_robust_divergence.md` accepts 8/8 gates and demonstrates
  that a safe midpoint evaluation need not make its selected action robustly safe.
# Round 235 coupled-contact uncertainty corner audit

- `rounds/235_coupled_uncertainty_corner_audit_plan.md` distinguishes finite
  hypothesis hulls from continuous-box corner diagnostics.
- `rounds/235_coupled_uncertainty_corner_audit.md` records 8/10: independent
  interiors refute corner enclosure, while support and strict precision gates fail.
# Round 236 adaptive multi-contact precision

- `rounds/236_adaptive_multicontact_precision_plan.md` preregisters consecutive-
  solution and finite-hypothesis numerical certificates.
- `rounds/236_adaptive_multicontact_precision.md` records 8/10: finite hull repair
  succeeds, but one mode case and 20 coarse-budget recovery cases remain uncertified.
# Round 237 active-set multi-contact fallback

- `rounds/237_active_set_multicontact_fallback_plan.md` preregisters bounded mode
  enumeration and fallback dispatch through three contacts.
- `rounds/237_active_set_multicontact_fallback.md` records 9/10: all support cases
  recover, but a gate incorrectly requires every weak-policy case to use fallback.
# Round 238 mode-local continuous reachability

- `rounds/238_mode_local_continuous_reachability_plan.md` derives affine impulse
  maps and whole-box mode inequalities.
- `rounds/238_mode_local_continuous_reachability.md` accepts 10/10 and establishes
  exact continuous demand-box hulls inside certified fixed contact modes.
# Round 239 friction-perturbation reachability

- `rounds/239_friction_perturbation_reachability_plan.md` derives a structured
  Neumann inverse bound for uncertain friction in fixed contact modes.
- `rounds/239_friction_perturbation_reachability.md` accepts 10/10 and certifies
  simultaneous continuous demand/friction boxes through three contacts.
# Round 240 operator-perturbation reachability

- `rounds/240_operator_perturbation_reachability_plan.md` combines SPD and Neumann
  bounds for operator, demand, and friction intervals.
- `rounds/240_operator_perturbation_reachability.md` records 9/10: all mathematical
  gates pass, while zero-operator invalid-versus-unsupported taxonomy fails.
# Round 241 physical operator derivation

- `rounds/241_physical_operator_derivation_plan.md` derives interval bounds for
  `J diag(H^-1) J^T + C I` and physical provenance.
- `rounds/241_physical_operator_derivation.md` accepts 10/10 and composes bounded
  Jacobian/inertia physics with continuous contact reachability.
# Round 242 full articulated-inertia operator

- `rounds/242_full_inertia_operator_plan.md` derives an entrywise Neumann inverse
  bound for full SPD articulated inertia.
- `rounds/242_full_inertia_operator.md` accepts 10/10 and composes full inertia,
  Jacobian, operator, demand, and friction uncertainty through contact reachability.
# Round 242 full articulated-inertia operator

- `rounds/242_full_inertia_operator_plan.md` derives an entrywise Neumann inverse
  bound for full SPD articulated inertia.
- `rounds/242_full_inertia_operator.md` accepts 10/10 and composes full inertia,
  Jacobian, operator, demand, and friction uncertainty through contact reachability.
# Round 243 pose-derived contact Jacobians

- `rounds/243_pose_derived_jacobian_plan.md` derives planar serial-chain Jacobian
  intervals from bounded joint pose and link geometry.
- `rounds/243_pose_derived_jacobian.md` accepts 10/10 and composes pose-derived
  kinematics through full-inertia coupled-contact reachability.
# Round 244 spatial kinematic Jacobians

- `rounds/244_spatial_kinematic_jacobian_plan.md` defines interval spatial forward
  transforms for mixed revolute/prismatic serial chains.
- `rounds/244_spatial_kinematic_jacobian.md` accepts 10/10 for 3D geometric
  Jacobians while withholding spatial contact-dynamics claims.
# Round 245 spatial Coulomb-disk contact

- `rounds/245_spatial_coulomb_disk_plan.md` defines normal-first 3D point contact
  with a circular two-tangent Coulomb disk.
- `rounds/245_spatial_coulomb_disk.md` records 9/10: mechanics pass, while an
  inapplicable aggregate KKT-residual measurement fails.
# Round 246 conditional spatial KKT certification

- `rounds/246_conditional_spatial_kkt_plan.md` defines regime-specific optimality.
- `rounds/246_conditional_spatial_kkt.md` accepts 10/10 and repairs Round 245's
  inapplicable aggregate KKT measurement without rewriting its evidence.
# Round 247 independent spatial multi-contact

- `rounds/247_independent_spatial_multicontact_plan.md` defines block-independent
  composition of conditional 3D contacts.
- `rounds/247_independent_spatial_multicontact.md` accepts 10/10 through eight
  contacts while refusing cross-contact coupling.
# Round 248 coupled spatial multi-contact

- `rounds/248_coupled_spatial_multicontact_plan.md` preregisters a contact-wise
  regime-correct best-response fixed point with explicit nonconvex risk.
- `rounds/248_coupled_spatial_multicontact.md` accepts 12/12 over the tested
  weak-coupling domain while withholding global convergence and uniqueness.

# Round 249 strong-coupling stress audit

- `rounds/249_strong_coupling_stress_plan.md` preregisters a normalized SPD
  coupling sweep with multi-start, order, and independent-reference tests.
- `rounds/249_strong_coupling_stress.md` accepts 10/10 across 400 systems through
  `rho=0.90`, while explicitly withholding a universal convergence theorem.

# Round 250 coupled-contact contraction certificate

- `rounds/250_coupled_contraction_certificate_plan.md` derives a block maximum-
  norm sufficient condition for uniqueness and global convergence.
- `rounds/250_coupled_contraction_certificate.md` accepts 10/10 across 200
  certified and 80 deliberately uncertified operators.

# Round 251 hybrid contact persistence

- `rounds/251_contact_persistence_plan.md` defines explicit separated, engaged,
  and retained temporal contact phases with geometric/velocity hysteresis.
- `rounds/251_contact_persistence.md` accepts 10/10 for deterministic temporal
  relation memory while withholding rigid-body integration claims.

# Round 252 causal generalized dynamics

- `rounds/252_generalized_dynamics_plan.md` preregisters semi-implicit mechanical
  state advancement with momentum and discrete-energy identities.
- `rounds/252_generalized_dynamics.md` accepts 10/10 over full-SPD Euclidean
  generalized dynamics while withholding manifold integration.

# Round 253 Lie-group spatial pose

- `rounds/253_lie_group_pose_plan.md` preregisters exponential-map SO(3) pose
  integration and long-horizon manifold preservation.
- `rounds/253_lie_group_pose.md` records 9/10: rotation gates pass, while repeated
  Cartesian translation exceeds its preregistered long-rollout threshold.

# Round 254 compensated pose state

- `rounds/254_compensated_pose_plan.md` preregisters explicit Kahan translation
  state and retains Round 253's failed threshold.
- `rounds/254_compensated_pose.md` records 9/10: the original regression is
  repaired, but a 100,000-step mixed-scale oracle remains above threshold.

# Round 255 expansion-backed pose

- `rounds/255_expansion_pose_plan.md` preregisters bounded non-overlapping
  translation expansions while preserving both earlier negative rounds.
- `rounds/255_expansion_pose.md` accepts 10/10, repairs both prior sequences, and
  matches a 50,000-step dynamic-range `math.fsum` oracle exactly.

# Round 256 spatial rigid-body wrench dynamics

- `rounds/256_spatial_rigid_body_dynamics_plan.md` preregisters implicit-midpoint
  translational and body-frame Euler dynamics with exact discrete work identity.
- `rounds/256_spatial_rigid_body_dynamics.md` accepts 10/10 for one free body and
  withholds articulated/multi-body and hardware claims.

# Round 257 multi-body internal wrench pairs

- `rounds/257_multibody_internal_wrenches_plan.md` derives equal-and-opposite
  point-impulse wrenches and atomic child transitions.
- `rounds/257_multibody_internal_wrenches.md` accepts 10/10 through six bodies
  while withholding constraint/collision impulse discovery.

# Round 258 state-derived pair collision impulse

- `rounds/258_pair_collision_impulse_plan.md` derives full-inertia frictionless
  restitution from two body states and point-contact geometry.
- `rounds/258_pair_collision_impulse.md` accepts 10/10 over 1,000 contacts while
  withholding event detection and friction.

# Round 259 continuous sphere collision event

- `rounds/259_sphere_collision_event_plan.md` preregisters stable earliest-root
  sphere CCD and composition with the accepted impact law.
- `rounds/259_sphere_collision_event.md` accepts 10/10 over 1,000 constructed
  impacts while withholding general-shape and accelerated CCD.

# Round 260 full-coupling frictional pair impact

- `rounds/260_frictional_pair_impact_plan.md` derives a shifted-cone tangent law
  after eliminating the restitution-constrained normal impulse.
- `rounds/260_frictional_pair_impact.md` records 9/10: full-coupling physics gates
  pass, but golden refinement drifts from an exact symmetric grid minimizer.

# Round 261 frictional-impact candidate precision

- `rounds/261_frictional_impact_precision_plan.md` preregisters scale-aware grid/
  refinement selection without modifying Round 260.
- `rounds/261_frictional_impact_precision.md` records 9/10: the physical regression
  is repaired, but random-only branch coverage omits the constructed grid case.

# Round 262 branch-complete frictional-impact evidence

- `rounds/262_frictional_impact_branch_coverage_plan.md` preregisters constructed
  grid, refined, and stick corpora against the unchanged solver hash.
- `rounds/262_frictional_impact_branch_coverage.md` accepts 10/10 and preserves
  Round 261's historical negative evidence.

# Round 263 simultaneous frictionless impact graph

- `rounds/263_simultaneous_frictionless_impact_plan.md` preregisters spatial
  contact-graph LCP assembly and explicitly risks Newton energy injection.
- `rounds/263_simultaneous_frictionless_impact.md` records 9/10: all local/contact
  equations pass, but coupled Newton restitution violates global passivity.

# Round 264 proposed globally passive simultaneous impact

- `rounds/264_globally_passive_simultaneous_impact_plan.md` proposes capped
  compression/expansion and an analytic passivity proof.
- `rounds/264_globally_passive_simultaneous_impact.md` records 8/10: the proof
  fails because clamped demand omits separating-contact velocity under coupling.

# Round 265 full-velocity passive simultaneous impact

- `rounds/265_full_velocity_passive_impact_plan.md` preregisters the corrected
  full-velocity compression LCP and graph-wide passive expansion bound.
- `rounds/265_full_velocity_passive_impact.md` accepts 10/10 over 500 graphs;
  no positive energy occurs and both capped and uncapped branches are exercised.

# Round 266 budgeted polynomial-work passive impact

- `rounds/266_budgeted_passive_impact_plan.md` preregisters a deterministic
  compute budget, residual certificates, and safe no-state abstention.
- `rounds/266_budgeted_passive_impact.md` accepts 10/10, agrees with the exact
  reference, and certifies active sparse chains through 64 contacts.

# Round 267 globally passive simultaneous friction ray

- `rounds/267_globally_passive_friction_ray_plan.md` derives a world-coordinate
  tangent ray capped by cone, normal-feasibility, and energy constraints.
- `rounds/267_globally_passive_friction_ray.md` accepts 10/10 across 500 graphs
  while withholding the full cone-product maximum-dissipation claim.

# Round 268 product-cone maximum dissipation

- `rounds/268_product_cone_maximum_dissipation_plan.md` preregisters the complete
  convex product-cone program and KKT certification.
- `rounds/268_product_cone_maximum_dissipation.md` records 9/10: 497 graphs
  certify, but three unsuccessful optimizer terminations safely abstain.

# Round 269 certificate-defined cone termination

- `rounds/269_certificate_defined_cone_termination_plan.md` separates convex
  certificate termination from optimizer metadata.
- `rounds/269_certificate_defined_cone_termination.md` records 9/10: all cases
  recover, but one misses the tighter physical cone tolerance.

# Round 270 radially polished cone certificate

- `rounds/270_radially_polished_cone_certificate_plan.md` preregisters uniform
  cone restoration followed by complete recertification.
- `rounds/270_radially_polished_cone_certificate.md` accepts 10/10 across the
  identical 500 graphs while preserving both prior negative results.

# Round 271 spatial stick-slip memory

- `rounds/271_spatial_stick_slip_memory_plan.md` preregisters tangent-plane
  transport, stick/slip hysteresis, release reset, and nongranting composition.
- `rounds/271_spatial_stick_slip_memory.md` accepts 10/10 and composes 300
  certified friction outputs while withholding force feedback.

# Round 272 spatial elastoplastic friction

- `rounds/272_spatial_elastoplastic_friction_plan.md` preregisters radial return,
  stored-energy passivity, and internal wrench reconstruction.
- `rounds/272_spatial_elastoplastic_friction.md` accepts 10/10 across 500
  populations while withholding normal-load solving and body integration.

# Round 273 persistent normal Moreau step

- `rounds/273_persistent_normal_moreau_step_plan.md` preregisters gap-aware normal
  complementarity, support loads, and first-order body integration.
- `rounds/273_persistent_normal_moreau_step.md` records 9/10 because its impact
  reduction omits the preceding gyroscopic free stage.

# Round 274 free-stage normal reduction

- `rounds/274_free_stage_normal_reduction_plan.md` freezes the Moreau solver and
  preregisters comparison at its causal free-velocity input.
- `rounds/274_free_stage_normal_reduction.md` accepts 10/10 with exact agreement
  across 500 populations while preserving Round 273's negative record.

# Round 275 sequential elastoplastic-Moreau audit

- `rounds/275_sequential_elastoplastic_moreau_audit_plan.md` preregisters direct
  composition and recomputation of final gaps and combined energy.
- `rounds/275_sequential_elastoplastic_moreau_audit.md` rejects the split design
  at 8/10 and derives the need for a joint implicit solve.

# Round 276 joint implicit elastoplastic contact

- `rounds/276_joint_implicit_elastoplastic_contact_plan.md` derives endpoint
  complementarity, radial return, and the combined energy identity.
- `rounds/276_joint_implicit_elastoplastic_contact.md` records 9/10: joint
  mechanics pass, but an exact-zero gate contradicts the planned tolerance.

# Round 277 tolerance-consistent joint evidence

- `rounds/277_tolerance_consistent_joint_evidence_plan.md` freezes solver and
  evidence hashes and applies the declared dissipation tolerance.
- `rounds/277_tolerance_consistent_joint_evidence.md` records 9/10 because one
  fresh single-contact graph remains safely uncertified.

# Round 278 single-contact regime completeness

- `rounds/278_single_contact_regime_completeness_plan.md` preregisters exact
  inactive, stick, and quartic-slip enumeration.
- `rounds/278_single_contact_regime_completeness.md` records 10/10 and corrects
  the Round 277 interpretation: its abstention is numerical search failure.

# Round 279 exact-assisted joint solver

- `rounds/279_exact_assisted_joint_solver_plan.md` preregisters algebraic
  witnesses as deterministic starts under unchanged production certificates.
- `rounds/279_exact_assisted_joint_solver.md` records 10/10, repairs all four
  known one-contact search abstentions, and preserves multicontact behavior.

# Round 280 multicontact block-regime seeds

- `rounds/280_multicontact_block_regime_seed_plan.md` preregisters conditional
  exact-contact sweeps as opt-in global-solver starts.
- `rounds/280_multicontact_block_regime_seed.md` records 10/10, improving a
  two/three-contact population from 294/300 to 300/300 certified.

# Round 281 multicontact assistance promotion

- `rounds/281_multicontact_assistance_promotion_plan.md` freezes stratified
  coverage, certificate, sweep, permutation, and runtime promotion gates.
- `rounds/281_multicontact_assistance_promotion.md` records 10/10 and promotes
  block-regime assistance to the default bounded multicontact policy.

# Round 282 non-enumerative contact operator

- `rounds/282_non_enumerative_contact_operator_plan.md` preregisters a
  simultaneous Fischer-Burmeister and radial-return residual without masks.
- `rounds/282_non_enumerative_contact_operator.md` records 10/10 through 64
  contacts while retaining explicit hard-case abstention.

# Round 283 non-enumerative spatial step

- `rounds/283_non_enumerative_spatial_step_plan.md` preregisters spatial
  assembly, bounded overlap, large-contact, energy, and symmetry gates.
- `rounds/283_non_enumerative_spatial_step.md` preserves 9/10 negative evidence:
  mechanics pass, but an exact-zero energy gate contradicts the `2e-7` contract.

# Round 284 tolerance-consistent spatial replay

- `rounds/284_tolerance_consistent_non_enumerative_spatial_plan.md` freezes
  mechanics and applies the declared numerical tolerance.
- `rounds/284_tolerance_consistent_non_enumerative_spatial.md` records 10/10 and
  conditionally accepts certified non-enumerative spatial mechanics.


# Round 285 certified contact-solver router

- `rounds/285_certified_contact_solver_router_plan.md` freezes cross-check,
  bounded-primary, fallback, and large-contact routing semantics.
- `rounds/285_certified_contact_solver_router.md` records 10/10 and accepts the
  deterministic fail-closed simulation router.

# Round 286 temporal changing-contact world

- `rounds/286_temporal_contact_world_plan.md` preregisters identity lifecycle,
  moving-frame memory, free separation, and atomic transition semantics.
- `rounds/286_temporal_contact_world.md` preserves 9/10 negative evidence: all
  temporal mechanics pass, but the intended failure injection did not fail.

# Round 287 atomic temporal transition replay

- `rounds/287_atomic_temporal_transition_replay_plan.md` freezes temporal
  mechanics and preregisters a guaranteed resource refusal.
- `rounds/287_atomic_temporal_transition_replay.md` records 10/10 and accepts
  atomic temporal state transitions from structured contact observations.

# Round 288 uncertainty-aware contact tracking

- `rounds/288_uncertainty_aware_contact_tracking_plan.md` preregisters noisy
  association, ambiguity refusal, lifecycle, and equivariance.
- `rounds/288_uncertainty_aware_contact_tracking.md` records 10/10 and accepts
  persistent identity inference from structured uncertain detections.

# Round 289 observed temporal world

- `rounds/289_observed_temporal_world_plan.md` preregisters atomic composition
  of tracking, uncertainty policy, materials, and certified temporal physics.
- `rounds/289_observed_temporal_world.md` records 10/10 and accepts the complete
  structured-observation-to-world-state simulation transition.

# Round 290 calibrated contact sensor adapter

- `rounds/290_calibrated_contact_sensor_adapter_plan.md` preregisters calibrated
  modality transforms, timing, fusion, provenance, and conflict refusal.
- `rounds/290_calibrated_contact_sensor_adapter.md` records 10/10 for tactile,
  force-contact, and proximity semantic fusion.

# Round 291 sensor-driven physical world

- `rounds/291_sensor_driven_physical_world_plan.md` preregisters atomic sensor
  fusion, empty/unavailable evidence semantics, timing, and physics composition.
- `rounds/291_sensor_driven_physical_world.md` records 10/10 and accepts the
  calibrated nonvisual sensor-to-certified-world simulation path.

# Round 292 counterfactual wrench-action reasoning

- `rounds/292_counterfactual_wrench_action_reasoning_plan.md` preregisters
  isolated certified action rollouts, constraints, scoring, and no authority.
- `rounds/292_counterfactual_wrench_action_reasoning.md` records 10/10 and
  accepts deterministic one-step proposal ranking.

# Round 293 certified beam wrench planning

- `rounds/293_certified_beam_wrench_planning_plan.md` preregisters bounded
  multi-step certified beam propagation.
- `rounds/293_certified_beam_wrench_planning.md` preserves 8/10 negative
  evidence caused by two over-specific evaluation expectations.

# Round 294 corrected beam-planning evidence

- `rounds/294_corrected_beam_planning_evidence_plan.md` freezes the planner and
  preregisters corrected terminal-cost and beam-fill mathematics.
- `rounds/294_corrected_beam_planning_evidence.md` records 10/10 and accepts
  bounded multi-step proposal planning.

# Round 295 scenario-robust wrench planning

- `rounds/295_scenario_robust_wrench_planning_plan.md` preregisters common-action
  all-scenario certification and worst-case planning.
- `rounds/295_scenario_robust_wrench_planning.md` preserves 9/10 negative
  evidence caused by an invalid exact-sequence expectation.

# Round 296 corrected scenario-robust planning evidence

- `rounds/296_corrected_scenario_robust_planning_plan.md` freezes the planner
  and preregisters semantic robustness, complexity, and isolation conditions.
- `rounds/296_corrected_scenario_robust_planning.md` records 10/10 and accepts
  bounded finite-scenario robust proposal planning.

# Rounds 297-298 robust feedback evidence

- `rounds/297_certified_robust_feedback_plan.md` and its report introduce the
  finite-scenario Lyapunov feedback contract and preserve an 8/10 failure.
- `rounds/298_corrected_robust_feedback_plan.md` and its report reject scalar
  slack tuning on a broader lattice and identify the controlled-subspace issue.

# Round 299 task-metric robust feedback

- `rounds/299_task_metric_feedback_plan.md` preregisters an action-supported PSD
  Lyapunov metric and 200-decision feedback lattice.
- `rounds/299_task_metric_feedback.md` records 10/10 and accepts finite-lattice
  practical stability for the declared x-velocity task only.

# Round 300 robust CLF-CBF feedback

- `rounds/300_robust_clf_cbf_feedback_plan.md` preregisters joint task-progress
  and linear-safe-set constraints.
- `rounds/300_robust_clf_cbf_feedback.md` records 10/10 and accepts declared-wall
  invariance over the finite scenario rollouts.

# Rounds 301-302 environment-derived barriers

- `rounds/301_environment_derived_barriers_plan.md` and its report preserve the
  failed rigid linearization of a compliant tracked support gap.
- `rounds/302_contact_coordinate_barriers_plan.md` preregisters solver-native
  tracked-gap nonpenetration evidence.
- `rounds/302_contact_coordinate_barriers.md` preserves 9/10 negative evidence;
  `rounds/303_corrected_contact_barrier_evidence_plan.md` preregisters the
  source-frozen safety-semantic covariance correction.
- `rounds/303_corrected_contact_barrier_evidence.md` records 10/10 and accepts
  finite-scenario nonpenetration for already tracked solver contacts.

# Rounds 304-305 swept-volume safety

- `rounds/304_uncertain_swept_volume_barriers_plan.md` and its report preserve
  9/10 evidence for uncertain continuous-segment spherical clearance.
- `rounds/305_corrected_swept_volume_evidence_plan.md` preregisters source-frozen
  physical-wrench covariance instead of cross-library label equality.
- `rounds/305_corrected_swept_volume_evidence.md` records 10/10 and accepts
  finite-scenario uncertain spherical swept-volume safety.

# Round 306 noncontact obstacle-belief tracking

- `rounds/306_noncontact_obstacle_belief_tracking_plan.md` preregisters Gaussian
  identity, motion, extent, uncertainty, occlusion, and retirement evidence.
- `rounds/306_noncontact_obstacle_belief_tracking.md` records 10/10 and accepts
  tracker-emitted spherical beliefs for swept-volume reasoning.

# Round 307 oriented-ellipsoid swept-volume safety

- `rounds/307_oriented_ellipsoid_swept_volume_plan.md` preregisters exact
  continuous-segment oriented quadratic clearance.
- `rounds/307_oriented_ellipsoid_swept_volume.md` records 10/10 and demonstrates
  lower conservatism than circumscribed spherical geometry.

# Round 308 frame-covariant extent beliefs

- `rounds/308_frame_covariant_extent_beliefs_plan.md` preregisters SPD tensor
  estimation, log-Euclidean fusion, occlusion, and boundary reconstruction.
- `rounds/308_frame_covariant_extent_beliefs.md` records 10/10 and accepts
  estimated ellipsoid beliefs for oriented swept-volume reasoning.

# Round 309 rotating-ellipsoid swept-volume safety

- `rounds/309_rotating_ellipsoid_sweep_plan.md` preregisters time-sliced
  rotational Hausdorff enclosures and exact per-slice segment clearance.
- `rounds/309_rotating_ellipsoid_sweep.md` records 10/10 and accepts declared
  constant-angular-velocity ellipsoid safety.

# Rounds 310-312 estimated rotation state

- Rounds 310 and 311 preserve symmetry and angular-initialization failures.
- `rounds/312_corrected_angular_initialization_plan.md` preregisters a two-pose
  observability boundary before angular covariance may contract.
- `rounds/312_corrected_angular_initialization.md` records 10/10 and accepts
  ordered-triaxial angular beliefs after two identifiable observations.

# Rounds 313-314 angular acceleration

- Round 313 preserves 8/10 negative acceleration evidence.
- `rounds/314_corrected_acceleration_reacquisition_plan.md` preregisters two-
  velocity post-occlusion observability and corrected ellipsoid collision geometry.
- `rounds/314_corrected_angular_acceleration.md` records 10/10 and accepts the
  declared constant-angular-acceleration belief and accelerated sweep boundary.

# Round 315 adaptive model mismatch

- `rounds/315_adaptive_rotational_model_mismatch_plan.md` preregisters an
  `SO(3)` innovation monitor, conservative mismatch behavior, and stable recovery.
- `rounds/315_adaptive_rotational_model_mismatch.md` records 9/10 negative
  evidence: post-observation detection cannot anticipate arbitrary unseen jerk.

# Round 316 bounded angular jerk

- `rounds/316_bounded_angular_jerk_reachable_set_plan.md` preregisters a causal
  pre-observation reachable set under a declared jerk norm bound.
- `rounds/316_bounded_angular_jerk_reachable_set.md` records 10/10 and accepts
  conditional finite-horizon bounded-jerk ellipsoid safety.

# Round 317 jerk-bound calibration

- `rounds/317_angular_jerk_bound_calibration_plan.md` preregisters split-conformal
  episode-level bound calibration, coverage auditing, and unsupported-group abstention.
- `rounds/317_angular_jerk_bound_calibration.md` records 9/10 negative evidence:
  the statistical pipeline passes, but decimal fixture construction is not exact.

# Round 318 exact calibration representation

- `rounds/318_exact_jerk_calibration_representation_plan.md` preregisters integer
  jerk quanta, canonical round trips, and exact order-statistic reproduction.
- `rounds/318_exact_jerk_calibration_representation.md` records 10/10 and accepts
  exact integer-unit grouped jerk calibration and SI dispatch.

# Round 319 sensor-derived jerk

- `rounds/319_sensor_derived_angular_jerk_plan.md` preregisters `SO(3)` local
  cubic differentiation, bounded-noise upper scores, and gap-safe segmentation.
- `rounds/319_sensor_derived_angular_jerk.md` records 10/10 and accepts the
  declared synthetic sensor-derived conservative jerk-maxima boundary.

# Round 320 orientation-noise calibration

- `rounds/320_orientation_noise_bound_calibration_plan.md` preregisters grouped
  conformal geodesic-error bounds with explicit reference provenance.
- `rounds/320_orientation_noise_bound_calibration.md` records 10/10 and accepts
  provenance-bound grouped orientation-error calibration.

# Round 321 anytime coverage drift

- `rounds/321_anytime_coverage_drift_monitor_plan.md` preregisters groupwise
  exceedance e-processes and bound withdrawal after deployment drift alarms.
- `rounds/321_anytime_coverage_drift_monitor.md` records 10/10 and accepts the
  declared labeled anytime-drift monitoring and sticky withdrawal boundary.

# Round 322 delayed labels

- `rounds/322_delayed_label_commitment_ledger_plan.md` preregisters pre-label
  commitments, event-order draining, censoring, and label-completion abstention.
- `rounds/322_delayed_label_commitment_ledger.md` records 10/10 and accepts
  hash-chained delayed-label monitoring with censor-aware abstention.

# Round 323 no-code bundle

- `rounds/323_no_code_calibration_bundle_plan.md` preregisters a JSON-only
  compiler from sensor/reference data to immutable calibrated safety bundles.
- `rounds/323_no_code_calibration_bundle.md` records 10/10 and accepts the
  deterministic no-code synthetic calibration-bundle path.

# Round 324 portable runtime ABI

- `rounds/324_portable_bundle_runtime_abi_plan.md` preregisters a minimal verified
  loader and typed group-specific runtime configuration.
- `rounds/324_portable_bundle_runtime_abi.md` records 10/10 and accepts the
  minimal Python verified bundle-consumption ABI.

# Round 325 language-neutral conformance

- `rounds/325_language_neutral_abi_conformance_plan.md` preregisters canonical
  golden vectors and an independent JavaScript verifier.
- `rounds/325_language_neutral_abi_conformance.md` records 7/10 negative evidence:
  internal numeric lexeme wrappers leak into the JavaScript public output.

# Round 326 corrected JavaScript public view

- `rounds/326_corrected_javascript_public_view_plan.md` preregisters separation
  of the canonical wrapper AST from a recursively unwrapped public JSON result.
- `rounds/326_corrected_javascript_public_view.md` records 10/10 and accepts
  Python/JavaScript public configuration conformance.

# Round 327 C++17 robotics conformance

- `rounds/327_cpp_robotics_abi_conformance_plan.md` preregisters an independent
  native verifier and ROS2-neutral state/action adapter structs.
- `rounds/327_cpp_robotics_abi_conformance.md` records 10/10 and accepts three-
  language configuration conformance plus standard-layout adapter structs.

# Round 328 native bounded safety

- `rounds/328_native_bounded_jerk_safety_kernel_plan.md` preregisters a C++17
  rotating-ellipsoid reachable-geometry kernel with Python parity.
- `rounds/328_native_bounded_jerk_safety_kernel.md` records 10/10 and accepts the
  fixed-capacity native geometry reference for the declared fixtures.

# Round 329 native multi-obstacle action filter

- `rounds/329_native_multi_obstacle_action_filter_plan.md` preregisters fixed-
  capacity all-obstacle conjunction over multiple candidate action proposals.
- `rounds/329_native_multi_obstacle_action_filter.md` records 10/10 and accepts
  deterministic native all-pairs proposal filtering for the declared fixtures.

# Round 330 versioned native C ABI

- `rounds/330_versioned_native_c_action_filter_abi_plan.md` preregisters a
  caller-owned, versioned C boundary for the native proposal filter.
- `rounds/330_versioned_native_c_action_filter_abi.md` records 11/11 and accepts
  the versioned C boundary on the declared MSVC x64 ABI.

# Round 331 cross-toolchain native SDK package

- `rounds/331_cross_toolchain_native_sdk_package_plan.md` preregisters offline
  CMake build, install, relocation, and consumer conformance.
- `rounds/331_cross_toolchain_native_sdk_package.md` records 10/10 for the
  relocatable MSVC x64 SDK while explicitly leaving GCC and Clang untested.

# Round 332 articulated-body action grouping

- `rounds/332_articulated_body_action_grouping_plan.md` preregisters conjunctive
  filtering across every swept body and obstacle belonging to each action.
- `rounds/332_articulated_body_action_grouping.md` records 10/10 and accepts the
  grouped native body-obstacle conjunction for the declared fixtures.

# Round 333 native screw-axis forward kinematics

- `rounds/333_native_screw_axis_forward_kinematics_plan.md` preregisters fixed-
  capacity SE(3) product-of-exponentials robot-tree kinematics.
- `rounds/333_native_screw_axis_forward_kinematics.md` records 10/10 and accepts
  native rigid-tree transforms, capsules, and spatial/body Jacobians.

# Round 334 conservative joint-interpolation cover

- `rounds/334_conservative_joint_interpolation_cover_plan.md` preregisters an
  analytic temporal/spatial cover for linearly interpolated joint trajectories.
- `rounds/334_conservative_joint_interpolation_cover.md` records 10/10 and accepts
  the nested analytic cover for the declared dense fixtures.

# Round 335 streaming cover-obstacle filter

- `rounds/335_streaming_trajectory_cover_obstacle_filter_plan.md` preregisters
  direct all-pairs certification beyond the 64-body articulated batch capacity.
- `rounds/335_streaming_trajectory_cover_obstacle_filter.md` records 9/9 and
  accepts full-cover external-obstacle certification without truncation.

# Round 336 articulated self-collision cover

- `rounds/336_articulated_self_collision_cover_plan.md` preregisters pairwise
  simultaneous-link cover checks under an explicit collision matrix.
- `rounds/336_articulated_self_collision_cover.md` records 10/10 and accepts
  conservative simultaneous-link rejection with disclosed false positives.

# Round 337 unified geometric trajectory certificate

- `rounds/337_unified_geometric_trajectory_certificate_plan.md` preregisters one
  conjunctive external-obstacle and self-collision proposal certificate.
- `rounds/337_unified_geometric_trajectory_certificate.md` records 9/9 and accepts
  atomic non-short-circuit composition of both geometric domains.

# Round 338 joint-rate and acceleration feasibility

- `rounds/338_joint_rate_acceleration_feasibility_plan.md` preregisters analytic
  time-parameterized joint velocity and acceleration certificates.
- `rounds/338_joint_rate_acceleration_feasibility.md` records 9/9 and accepts
  exact rate/acceleration feasibility for the two declared progress profiles.

# Round 339 native rigid-tree inverse dynamics

- `rounds/339_native_rigid_tree_inverse_dynamics_plan.md` preregisters a fixed-
  capacity recursive Newton-Euler generalized-force kernel.
- `rounds/339_native_rigid_tree_inverse_dynamics.md` records 10/10 and accepts
  required generalized effort for declared fixed-base rigid trees.

# Round 340 actuator effort-speed feasibility

- `rounds/340_actuator_effort_speed_feasibility_plan.md` preregisters signed
  transmission, power, envelope, quadrant, and peak-exposure certificates.
- `rounds/340_actuator_effort_speed_feasibility.md` records 10/10 and accepts
  declared actuator effort-speed and bounded peak-exposure feasibility.

# Round 341 actuator thermal-electrical state

- `rounds/341_actuator_thermal_electrical_state_plan.md` preregisters explicit
  current, voltage, loss, and passive two-node thermal-state certificates.
- `rounds/341_actuator_thermal_electrical_state.md` records 10/10 and accepts
  declared electrical and lumped electrothermal feasibility.

# Round 342 atomic physical-feasibility composition

- `rounds/342_atomic_physical_feasibility_composition_plan.md` preregisters one
  non-short-circuit certificate spanning geometry through electrothermal state.
- `rounds/342_atomic_physical_feasibility_composition.md` records 10/10 and
  accepts one identity-bound atomic physical-feasibility proposal transaction.

# Round 343 shared-bus and battery feasibility

- `rounds/343_shared_bus_battery_feasibility_plan.md` preregisters coupled DC-bus,
  source loss, regenerative acceptance, and state-of-charge reasoning.
- `rounds/343_shared_bus_battery_feasibility.md` records 10/10 and accepts declared
  shared-source, bus-capacitor, and lumped charge-state feasibility.

# Round 344 floating-base contact feasibility

- `rounds/344_floating_base_contact_feasibility_plan.md` preregisters rigid-body
  floating-base wrench balance under declared frictional contact constraints.
- `rounds/344_floating_base_contact_feasibility.md` records 10/10 and accepts
  Newton-Euler balance against exact declared convex contact-wrench sets.

# Round 345 atomic floating physical certificate

- `rounds/345_atomic_floating_physical_certificate_plan.md` preregisters atomic
  contact-through-source whole-body feasibility and state-commit semantics.
- `rounds/345_atomic_floating_physical_certificate.md` records 10/10 and accepts
  derived-root, contact-through-source atomic whole-body feasibility.

# Round 346 contact-mode transition reasoning

- `rounds/346_contact_mode_transition_reasoning_plan.md` preregisters impact,
  separation, stick/slip, uncertainty, and persistence reasoning before support.
- `rounds/346_contact_mode_transition_reasoning.md` records bounded 10/10 acceptance
  for independent isotropic contact-space blocks and discloses coupled mobility.

# Round 347 coupled spatial contact mobility

- `rounds/347_coupled_spatial_contact_mobility_plan.md` preregisters full body-
  derived off-diagonal contact mobility and certified product-cone impact.
- `rounds/347_coupled_spatial_contact_mobility.md` records 10/10 and accepts dense
  instantaneous product-cone impact with fail-closed degeneracy.

# Round 348 compliant persistent contact dynamics

- `rounds/348_compliant_persistent_contact_dynamics_plan.md`
- `rounds/348_compliant_persistent_contact_dynamics.md`
- `data/round-348-compliant-persistent-contact-dynamics.json`
- `native/worldmodel_compliant_contact.h`
- `native/worldmodel_compliant_contact.cpp`
- `experiments/348_compliant_persistent_contact_dynamics_harness.py`

Accepted 12/12. ABI v18 adds passive implicit finite-duration compliant contact and
fail-closed v17 initialization, v16 observation, and v14/v15 wrench boundaries.

# Round 349 closed-loop contact-load propagation

- `docs/rounds/349_closed_loop_contact_load_propagation_plan.md`
- `docs/rounds/349_closed_loop_contact_load_propagation.md`

Accepted 12/12. ABI v19 atomically propagates finite compliant contact through dwell,
prescribed wrench balance, inverse dynamics, actuation, electrothermal, and source
feasibility, including multi-contact aggregation, SE(3) covariance, subdivision,
1,000-step bounded equilibrium, rollback, and strict invalid-input no-write behavior.

# Round 350 contact-aware joint tracking

- `docs/rounds/350_contact_aware_joint_tracking_plan.md`
- `docs/rounds/350_contact_aware_joint_tracking.md`

Accepted 15/15. ABI v20 adds computed-acceleration joint proposals, a discrete
Lyapunov witness, identity/permutation and SE(3) covariance, contact-balanced nonzero
effort, eight-step contraction with ninth-step loss detection, and mandatory ABI-v19
contact/physical feasibility before atomic joint and resource-state commit.

# Round 351 finite-scenario robust contact tracking

- `docs/rounds/351_finite_scenario_robust_contact_tracking_plan.md`
- `docs/rounds/351_finite_scenario_robust_contact_tracking.md`
- `data/round-351-finite-scenario-robust-contact-tracking.json`

Accepted 10/10. ABI v21 requires tracking and complete physical feasibility for every
declared acceleration-disturbance scenario, preserves exact contact-force provenance,
and commits no unobserved scenario branch as realized state.

# Round 352 observation-driven state reconciliation

- `docs/rounds/352_observation_driven_state_reconciliation_plan.md`
- `docs/rounds/352_observation_driven_state_reconciliation.md`
- `data/round-352-observation-driven-state-reconciliation.json`

Accepted 10/10. ABI v22 deterministically replays prior finite hypotheses, requires
complete explicitly two-epoch measured state, rejects ambiguous/inconsistent evidence,
and atomically commits observed—not substituted predicted—state without authority.

# Round 353 time-aligned resource propagation

- `docs/rounds/353_time_aligned_resource_propagation_plan.md`
- `docs/rounds/353_time_aligned_resource_propagation.md`
- `data/round-353-time-aligned-resource-propagation.json`

Accepted 10/10. ABI v23 binds accepted two-epoch reconciliation to one explicit
horizon ABI-v19 propagation, advances all resource state to the measured-joint
horizon, and preserves interval-consistent subdivision without relabeling or missing-
input substitution.

# Round 354 bounded contact-sensor evidence

- `docs/rounds/354_bounded_contact_sensor_evidence_plan.md`
- `docs/rounds/354_bounded_contact_sensor_evidence.md`
- `data/round-354-bounded-contact-sensor-evidence.json`
- `experiments/354_bounded_contact_sensor_evidence_harness.py`

Accepted 10/10. ABI v24 intersects typed calibrated gap/velocity intervals, requires
one exact instantaneous mode across all corners, and composes accepted midpoints
through ABI v23 without weakening downstream rollback or authority boundaries.

# Round 355 bounded asynchronous contact evidence

- `docs/rounds/355_bounded_asynchronous_contact_evidence_plan.md`
- `docs/rounds/355_bounded_asynchronous_contact_evidence.md`
- `data/round-355-bounded-asynchronous-contact-evidence.json`
- `experiments/355_bounded_asynchronous_contact_evidence_harness.py`

Accepted 10/10. ABI v25 transports capture-time intervals to one common epoch using
bounded clock error, acceleration sets, arrival constraints, calibration validity,
and per-identity accepted-time watermarks before invoking unchanged ABI-v24 fusion.

# Round 356 uncertain rotating contact-frame transport

- `docs/rounds/356_uncertain_rotating_contact_frame_transport_plan.md`
- `docs/rounds/356_uncertain_rotating_contact_frame_transport.md`
- `data/round-356-uncertain-rotating-contact-frame-transport.json`
- `experiments/356_uncertain_rotating_contact_frame_transport_harness.py`

Accepted 10/10. ABI v26 encloses capture-frame vector boxes under a nominal $SO(3)$
coordinate transform and geodesic angular-error bound before invoking the accepted
asynchronous evidence pipeline.

# Round 357 bounded moving-frame contact-point kinematics

- `docs/rounds/357_bounded_moving_frame_contact_point_kinematics_plan.md`
- `docs/rounds/357_bounded_moving_frame_contact_point_kinematics.md`
- `data/round-357-bounded-moving-frame-contact-point-kinematics.json`
- `experiments/357_bounded_moving_frame_contact_point_kinematics_harness.py`

Accepted 10/10. ABI v27 separates physical point motion
$U+\omega\times r$ from coordinate rotation and gives changing-normal gap rate a
certificate-only boundary.

# Round 358 geometry-aware changing-normal gap integration

- `docs/rounds/358_geometry_aware_changing_normal_gap_integration_plan.md`

Preregistered. The proposed ABI v28 integrates only the residual
$Q=\dot G_{geo}-V_{p,z}$ beyond ABI-v25's baseline gap update, preventing point-
velocity double counting.

# Round 358 sealed and Round 359 preregistered

- `docs/rounds/358_geometry_aware_changing_normal_gap_integration.md`
- `data/round-358-geometry-aware-changing-normal-gap-integration.json`
- `experiments/358_geometry_aware_changing_normal_gap_integration_harness.py`
- `docs/rounds/359_bounded_varying_geometry_residual_plan.md`

Round 358 is accepted 10/10 with 31/31 native tests. Round 359 preregisters the
second-order remainder needed when the residual rate is not constant.

# Round 359 sealed and Round 360 preregistered

- `docs/rounds/359_bounded_varying_geometry_residual.md`
- `data/round-359-bounded-varying-geometry-residual.json`
- `experiments/359_bounded_varying_geometry_residual_harness.py`
- `docs/rounds/360_interval_taylor_geometry_remainder_plan.md`

Round 359 is accepted 10/10 with 32/32 native tests. Round 360 preregisters a cubic
interval-Taylor remainder for bounded residual curvature.

# Round 360 sealed and Round 361 preregistered

- `docs/rounds/360_interval_taylor_geometry_remainder.md`
- `data/round-360-interval-taylor-geometry-remainder.json`
- `experiments/360_interval_taylor_geometry_remainder_harness.py`
- `docs/rounds/361_adaptive_taylor_time_partition_plan.md`

Round 360 is accepted 10/10 with 33/33 native tests. Round 361 preregisters bounded
multi-cell temporal Taylor composition.

# Round 361 sealed and Round 362 preregistered

- `docs/rounds/361_adaptive_taylor_time_partition.md`
- `data/round-361-adaptive-taylor-time-partition.json`
- `experiments/361_adaptive_taylor_time_partition_harness.py`
- `docs/rounds/362_partition_consistency_transition_plan.md`

Round 361 is accepted 10/10 with 34/34 native tests. Round 362 preregisters explicit
cross-cell residual and derivative consistency transitions.

# Round 362 sealed and Round 363 preregistered

- `docs/rounds/362_partition_consistency_transition.md`
- `data/round-362-partition-consistency-transition.json`
- `experiments/362_partition_consistency_transition_harness.py`
- `docs/rounds/363_joint_residual_derivative_set_plan.md`

Round 362 is accepted 10/10 with 35/35 native tests. Round 363 preregisters joint
affine-set propagation for correlated residual and derivative uncertainty.

# Round 363 sealed and Round 364 preregistered

- `docs/rounds/363_joint_residual_derivative_set.md`
- `data/round-363-joint-residual-derivative-set.json`
- `experiments/363_joint_residual_derivative_set_harness.py`
- `docs/rounds/364_conservative_generator_order_reduction_plan.md`

Round 363 is accepted 10/10 with 36/36 native tests. Round 364 preregisters bounded
conservative generator order reduction.

# Round 509 sealed and Round 510 preregistered

- `docs/rounds/509_authenticated_remediation_persistence_trajectory_audit.md`
- `data/round-509-authenticated-remediation-persistence-trajectory-audit.json`
- `experiments/509_authenticated_remediation_persistence_trajectory_audit_harness.py`
- `docs/rounds/510_cross_cycle_evidence_nonreuse_audit_plan.md`

Round 509 passes 8/8 focused gates and 176/176 native tests. Round 510 preregisters
unit-level cross-cycle evidence non-reuse so certificate repackaging cannot masquerade
as longitudinal persistence.

# Round 510 sealed and Round 511 preregistered

- `docs/rounds/510_cross_cycle_evidence_nonreuse_audit.md`
- `data/round-510-cross-cycle-evidence-nonreuse-audit.json`
- `experiments/510_cross_cycle_evidence_nonreuse_audit_harness.py`
- `docs/rounds/511_nonreuse_qualified_persistent_promotion_gate_plan.md`

Round 510 passes 9/9 focused gates and 177/177 native tests. Round 511 preregisters a
fail-closed promotion conjunction over finite persistence and evidence non-reuse.

# Round 511 sealed and Round 512 preregistered

- `docs/rounds/511_nonreuse_qualified_persistent_promotion_gate.md`
- `data/round-511-nonreuse-qualified-persistent-promotion-gate.json`
- `experiments/511_nonreuse_qualified_persistent_promotion_gate_harness.py`
- `docs/rounds/512_cross_cycle_dependence_cluster_audit_plan.md`

Round 511 passes 9/9 focused gates and 178/178 native tests. Round 512 preregisters
cluster-level dependence exposure beyond simple acquisition-unit non-reuse.

# Round 512 sealed and Round 513 preregistered

- `docs/rounds/512_cross_cycle_dependence_cluster_audit.md`
- `data/round-512-cross-cycle-dependence-cluster-audit.json`
- `experiments/512_cross_cycle_dependence_cluster_audit_harness.py`
- `docs/rounds/513_cluster_qualified_persistent_promotion_gate_plan.md`

Round 512 passes 9/9 focused gates and 179/179 native tests. Round 513 preregisters
fail-closed promotion that also requires declared dependence-cluster sufficiency.

# Round 513 sealed and Round 514 preregistered

- `docs/rounds/513_cluster_qualified_persistent_promotion_gate.md`
- `data/round-513-cluster-qualified-persistent-promotion-gate.json`
- `experiments/513_cluster_qualified_persistent_promotion_gate_harness.py`
- `docs/rounds/514_dependence_cluster_remediation_manifest_plan.md`

Round 513 passes 9/9 focused gates and 180/180 native tests. Round 514 preregisters
exact cluster-deficit and multiplicity-remediation instructions for self-service data
collection and evidence replacement.

# Round 514 sealed and Round 515 preregistered

- `docs/rounds/514_dependence_cluster_remediation_manifest.md`
- `data/round-514-dependence-cluster-remediation-manifest.json`
- `experiments/514_dependence_cluster_remediation_manifest_harness.py`
- `docs/rounds/515_dependence_cluster_remediation_closure_audit_plan.md`

Round 514 passes 10/10 focused gates and 181/181 native tests. Round 515 preregisters
an exact closure audit over exclusions, replacements, newly acquired clusters, and a
fresh post-remediation dependence audit.

# Round 515 sealed and Round 516 preregistered

- `docs/rounds/515_dependence_cluster_remediation_closure_audit.md`
- `data/round-515-dependence-cluster-remediation-closure-audit.json`
- `experiments/515_dependence_cluster_remediation_closure_audit_harness.py`
- `docs/rounds/516_remediation_closure_qualified_promotion_gate_plan.md`

Round 515 passes 10/10 focused gates and 182/182 native tests. Round 516 preregisters
promotion integration that clears only verified cluster-remediation blockers while
preserving unrelated evidence failures.

# Round 516 sealed and Round 517 preregistered

- `docs/rounds/516_remediation_closure_qualified_promotion_gate.md`
- `data/round-516-remediation-closure-qualified-promotion-gate.json`
- `experiments/516_remediation_closure_qualified_promotion_gate_harness.py`
- `docs/rounds/517_cluster_closure_persistence_trajectory_audit_plan.md`

Round 516 passes 10/10 focused gates and 183/183 native tests. Round 517 preregisters
longitudinal cluster-closure persistence, regression, recovery, and certificate
non-reuse across fresh evaluation cycles.

# Round 517 sealed and Round 518 preregistered

- `docs/rounds/517_cluster_closure_persistence_trajectory_audit.md`
- `data/round-517-cluster-closure-persistence-trajectory-audit.json`
- `experiments/517_cluster_closure_persistence_trajectory_audit_harness.py`
- `docs/rounds/518_joint_evidence_cluster_persistence_audit_plan.md`

Round 517 passes 10/10 focused gates and 184/184 native tests. Round 518 preregisters
a cycle-aligned conjunction of authenticated evidence persistence and dependence-
cluster persistence before the remaining persistence blockers can be reconsidered.

# Round 518 sealed and Round 519 preregistered

- `docs/rounds/518_joint_evidence_cluster_persistence_audit.md`
- `data/round-518-joint-evidence-cluster-persistence-audit.json`
- `experiments/518_joint_evidence_cluster_persistence_audit_harness.py`
- `docs/rounds/519_terminal_joint_persistence_lineage_renewal_plan.md`

Round 518 passes 10/10 focused gates and 185/185 native tests. Round 519 preregisters
terminal derivation that binds renewed non-reuse and cluster evidence to the exact
positive authenticated persistence certificate.

# Round 519 sealed and Round 520 preregistered

- `docs/rounds/519_terminal_joint_persistence_lineage_renewal.md`
- `data/round-519-terminal-joint-persistence-lineage-renewal.json`
- `experiments/519_terminal_joint_persistence_lineage_renewal_harness.py`
- `native/worldmodel_terminal_joint_persistence_lineage_renewal.h`
- `native/worldmodel_terminal_joint_persistence_lineage_renewal.cpp`
- `native/worldmodel_terminal_joint_persistence_lineage_renewal_c_consumer.c`
- `docs/rounds/520_terminal_lineage_qualified_promotion_gate_plan.md`

Round 519 passes all focused gates and 186/186 native tests. ABI v183 accepts renewal
only when the terminal non-reuse and cluster chain derives from the exact positive
evidence trajectory joined by ABI v182. Round 520 preregisters a narrowly scoped
promotion gate that must preserve every unrelated blocker and all authority barriers.

# Round 520 sealed and Round 521 preregistered

- `docs/rounds/520_terminal_lineage_qualified_promotion_gate.md`
- `data/round-520-terminal-lineage-qualified-promotion-gate.json`
- `experiments/520_terminal_lineage_qualified_promotion_gate_harness.py`
- `native/worldmodel_terminal_lineage_qualified_promotion_gate.h`
- `native/worldmodel_terminal_lineage_qualified_promotion_gate.cpp`
- `native/worldmodel_terminal_lineage_qualified_promotion_gate_c_consumer.c`
- `docs/rounds/521_promoted_model_artifact_registration_plan.md`

Round 520 passes all focused gates and 187/187 native tests. ABI v184 clears only the
preregistered lineage mask 8175 and preserves unrelated blockers by exact set
difference. Round 521 preregisters immutable model-artifact and state/action-schema
binding without runtime authority.

# Round 521 sealed and Round 522 preregistered

- `docs/rounds/521_promoted_model_artifact_registration.md`
- `data/round-521-promoted-model-artifact-registration.json`
- `experiments/521_promoted_model_artifact_registration_harness.py`
- `native/worldmodel_promoted_model_artifact_registration.h`
- `native/worldmodel_promoted_model_artifact_registration.cpp`
- `native/worldmodel_promoted_model_artifact_registration_c_consumer.c`
- `docs/rounds/522_embodiment_adapter_conformance_plan.md`

Round 521 passes all focused gates and 188/188 native tests. ABI v185 binds promoted
evidence to one immutable model, training/data lineage, and canonical state/action
contract. Round 522 preregisters the company-facing embodiment-adapter conformance
boundary for robots and virtual experiences.

# Round 522 sealed and Round 523 preregistered

- `docs/rounds/522_embodiment_adapter_conformance.md`
- `data/round-522-embodiment-adapter-conformance.json`
- `experiments/522_embodiment_adapter_conformance_harness.py`
- `native/worldmodel_embodiment_adapter_conformance.h`
- `native/worldmodel_embodiment_adapter_conformance.cpp`
- `native/worldmodel_embodiment_adapter_conformance_c_consumer.c`
- `docs/rounds/523_offline_portable_inference_session_plan.md`

Round 522 passes all focused gates and 189/189 native tests. ABI v186 establishes the
finite company plug-in boundary for robot and virtual adapters while denying runtime,
safety, controller, hardware, and execution authority. Round 523 preregisters an
offline deterministic state-to-action inference session.

# Round 523 sealed and Round 524 preregistered

- `docs/rounds/523_offline_portable_inference_session.md`
- `data/round-523-offline-portable-inference-session.json`
- `experiments/523_offline_portable_inference_session_harness.py`
- `native/worldmodel_offline_portable_inference_session.h`
- `native/worldmodel_offline_portable_inference_session.cpp`
- `native/worldmodel_offline_portable_inference_session_c_consumer.c`
- `docs/rounds/524_portable_model_provider_plugin_conformance_plan.md`

Round 523 passes all focused gates and 190/190 native tests. ABI v187 completes the
first deterministic offline robot/virtual state-to-action composition with explicit
memory and no external transport. Round 524 preregisters a versioned company provider
plug-in table and lifecycle conformance boundary.

# Round 524 sealed and Round 525 preregistered

- `docs/rounds/524_portable_model_provider_plugin_conformance.md`
- `data/round-524-portable-model-provider-plugin-conformance.json`
- `experiments/524_portable_model_provider_plugin_conformance_harness.py`
- `native/worldmodel_portable_model_provider_plugin_conformance.h`
- `native/worldmodel_portable_model_provider_plugin_conformance.cpp`
- `native/worldmodel_portable_model_provider_plugin_conformance_c_consumer.c`
- `docs/rounds/525_offline_shared_library_plugin_loader_plan.md`

Round 524 passes all focused gates and 191/191 native tests. ABI v188 establishes the
versioned company provider table, caller-owned memory, deterministic reset/replay, and
strict lifecycle boundary. Round 525 preregisters content-addressed local shared-
library loading and one-symbol resolution.

# Round 525 sealed and Round 526 preregistered

- `docs/rounds/525_offline_shared_library_plugin_loader.md`
- `data/round-525-offline-shared-library-plugin-loader.json`
- `experiments/525_offline_shared_library_plugin_loader_harness.py`
- `native/worldmodel_offline_shared_library_plugin_loader.h`
- `native/worldmodel_offline_shared_library_plugin_loader.cpp`
- `native/worldmodel_offline_shared_library_plugin_loader_c_consumer.c`
- `native/worldmodel_test_provider_plugin.cpp`
- `docs/rounds/526_out_of_process_provider_containment_plan.md`

Round 525 passes all focused gates and 192/192 native tests. ABI v189 establishes
content-addressed, canonical-path, one-symbol local provider loading with an exact
six-event receipt and exactly-once unload. Round 526 preregisters bounded
out-of-process provider execution, protocol validation, crash/timeout containment,
and resource accounting without claiming a universal security sandbox.

# Round 526 sealed and Round 527 preregistered

- `docs/rounds/526_out_of_process_provider_containment.md`
- `data/round-526-out-of-process-provider-containment.json`
- `experiments/526_out_of_process_provider_containment_harness.py`
- `native/worldmodel_out_of_process_provider_containment.h`
- `native/worldmodel_out_of_process_provider_containment.cpp`
- `native/worldmodel_test_provider_worker.cpp`
- `docs/rounds/527_supervised_provider_restart_recovery_plan.md`

Round 526 passes all focused gates and 193/193 native tests on Windows. ABI v190
reproduces the sealed provider transcript across a bounded worker and contains crash,
timeout, resource, and protocol failures. Round 527 preregisters restart, checkpoint
restoration, idempotent replay, and circuit breaking.

# Round 527 sealed and Round 528 preregistered

- `docs/rounds/527_supervised_provider_restart_recovery.md`
- `data/round-527-supervised-provider-restart-recovery.json`
- `experiments/527_supervised_provider_restart_recovery_harness.py`
- `experiments/527_checkpoint_restore_wire_harness.py`
- `native/worldmodel_supervised_provider_restart_recovery.h`
- `native/worldmodel_supervised_provider_restart_recovery.cpp`
- `docs/rounds/528_multi_failure_recovery_epoch_plan.md`

Round 527 passes its focused recovery gates and 194/194 native tests on Windows. ABI
v191 restores committed state in a fresh worker, replays one uncommitted request,
rejects poisoned checkpoints and protocol streams, and opens a finite circuit. Round
528 preregisters multi-boundary schedules and authenticated reset into a newer epoch.

# Round 528 structural construction in progress

- `docs/rounds/528_multi_failure_recovery_epoch_construction.md`
- `data/round-528-recovery-epoch-structural-construction.json`
- `experiments/528_multi_failure_recovery_epoch_harness.py`
- `native/worldmodel_multi_failure_recovery_epoch.h`
- `native/worldmodel_multi_failure_recovery_epoch.cpp`

ABI v192 now passes the structural epoch-history and adversarial non-reuse matrix, and
its strict C layout is test 195. Round 528 is not sealed: actual worker failures at all
six boundaries and a real half-open process probe remain required.

The six boundary-specific worker failures now also pass direct process tests, recorded
in `data/round-528-worker-failure-boundary-construction.json`. The remaining Round 528
gap is composing two failures into a real open circuit and authenticating one successful
half-open probe in a strictly newer epoch.

# Round 528 sealed and Round 529 preregistered

- `docs/rounds/528_multi_failure_recovery_epoch.md`
- `data/round-528-multi-failure-recovery-epoch.json`
- `experiments/528_two_failure_epoch_half_open_harness.py`
- `docs/rounds/529_provider_capability_routing_plan.md`

Round 528 passes all focused gates and 195/195 native tests. Two real failures open a
finite circuit, same-epoch reset rejects atomically, and one real half-open worker in a
strictly newer epoch commits a distinct terminal checkpoint. Round 529 preregisters
deterministic multi-provider capability negotiation and routing.

# Round 529 provider routing sealed

- `docs/rounds/529_provider_capability_routing_plan.md`
- `docs/rounds/529_provider_capability_routing.md`
- `data/round-529-provider-capability-routing.json`
- `docs/rounds/530_signed_provider_catalog_trust_revocation_plan.md`

ABI v193 passes deterministic robot/virtual capability routing, stable identity ties,
complete rejection explanations, explicit abstention, selected-worker process smoke,
and 196/196 native tests. Round 530 preregisters signed offline provider catalogs,
publisher authorization, revocation, rollback resistance, and key rotation.

# Round 530 signed provider trust sealed

- `docs/rounds/530_signed_provider_catalog_trust_revocation_plan.md`
- `docs/rounds/530_signed_provider_catalog_trust_revocation.md`
- `data/round-530-signed-provider-catalog-trust-revocation.json`
- `docs/rounds/531_authenticated_provider_activation_session_plan.md`

ABI v194 passes real ECDSA P-256/SHA-256 verification, publisher/domain authorization,
validity, rollback, key/provider revocation, rotation, deterministic receipts, and
authenticated ABI v193 handoff. The complete native suite is 197/197. Round 531
preregisters exact selection-to-contained-worker activation for robot and virtual
sessions.

# Round 531 authenticated provider activation sealed

- `docs/rounds/531_authenticated_provider_activation_session_plan.md`
- `docs/rounds/531_authenticated_provider_activation_session.md`
- `data/round-531-authenticated-provider-activation-session-construction.json`
- `docs/rounds/532_cross_platform_authenticated_activation_plan.md`
- `docs/rounds/532_cross_platform_authenticated_activation_progress.md`
- `data/round-532-cross-platform-activation-backend-construction.json`

ABI v195 binds the signed provider selection, declared launch path, retained exact
bundle handle, contained worker transcript, task, session, and recovery epoch. Robot,
virtual, substitution, taxonomy, determinism, and strict ABI gates pass with 199/199
native tests. Round 532 seals Windows/Linux backend parity with complete builds,
201/201 Windows tests, and 202/202 Linux tests, including robot and virtual
signed-catalog-to-`fexecve` execution.

# Round 535 authenticated live inference sealed

- `docs/rounds/535_authenticated_live_provider_inference_plan.md`
- `docs/rounds/535_authenticated_live_provider_inference_progress.md`
- `data/round-535-authenticated-live-provider-inference.json`

ABI v198 connects a complete ABI v197 physical-state tensor to the
exact authenticated contained provider and return a previously unknown, structurally
validated canonical action proposal. It remains separate from ABI v190 sealed
transcript evaluation and grants no hardware or execution authority.

Windows retained-lock and Linux sealed-descriptor backends pass robot, virtual,
unknown-input, adversarial containment, full regression, and independent installed-SDK
gates. Windows passes 213/213 and Linux 214/214; all 197 installed headers match source
on both platforms.

# Round 536 live embodiment-action materialization sealed

- `docs/rounds/536_live_embodiment_action_materialization_plan.md`
- `docs/rounds/536_live_embodiment_action_materialization_progress.md`
- `data/round-536-live-embodiment-action-materialization.json`

ABI v199 joins the complete ABI v198 canonical proposal to an ABI v186
conformance-qualified robot or virtual adapter, preserving both registered-schema and
exact content identities. It emits a body-coordinate proposal only. Windows passes
215/215 and Linux 216/216; independent installed consumers report ABI v199 and all 198
installed headers match source on both platforms.

# Round 537 live proposal state revalidation sealed

- `docs/rounds/537_live_proposal_state_revalidation_plan.md`
- `docs/rounds/537_live_proposal_state_revalidation_progress.md`
- `data/round-537-live-proposal-state-revalidation.json`

ABI v200 reconstructs the ABI v199-to-v198-to-v197-to-v196 source-state lineage and
checks a current ABI v196 snapshot under explicit clock-age, typed-channel drift, and
evidence-quality constraints. Windows passes 217/217 and Linux 218/218; installed
consumers report ABI v200 and all 199 headers match source on both platforms.

# Round 538 live temporal action feasibility sealed

- `docs/rounds/538_live_temporal_action_feasibility_plan.md`
- `docs/rounds/538_live_temporal_action_feasibility_progress.md`
- `data/round-538-live-temporal-action-feasibility.json`

ABI v201 joins current-state applicability and body-coordinate action materialization
to an explicit prior-command reference and per-channel slew policy. Windows passes
219/219 and Linux 220/220; installed consumers report ABI v201 and all 200 public
headers match source on both platforms.

# Round 539 live action-state semantic binding sealed

- `docs/rounds/539_live_action_state_semantic_binding_plan.md`
- `docs/rounds/539_live_action_state_semantic_binding_progress.md`
- `data/round-539-live-action-state-semantic-binding.json`

ABI v202 restores exact physical entity/component semantics after body mapping and
transforms available current-state intervals through the exact adapter sign and scale.
Windows passes 221/221 and Linux 222/222; installed consumers report ABI v202 and all
201 public headers match source on both platforms.

# Round 540 live robust kinematic reachability sealed

- `docs/rounds/540_live_robust_kinematic_reachability_plan.md`
- `docs/rounds/540_live_robust_kinematic_reachability_progress.md`
- `data/round-540-live-robust-kinematic-reachability.json`

ABI v203 proves pointwise-robust constant-acceleration reachability for direct position
and velocity channels under explicit future horizons. Windows passes 223/223 and Linux
224/224; installed consumers report ABI v203 and all 202 headers match source.

# Round 541 live action dimensional semantics sealed

- `docs/rounds/541_live_action_dimensional_semantics_plan.md`
- `docs/rounds/541_live_action_dimensional_semantics_progress.md`
- `data/round-541-live-action-dimensional-semantics.json`

ABI v204 binds every live action channel to an explicit physical dimension and
prevents torque, force, and velocity unit-code collisions. Windows passes 225/225 and
Linux 226/226; installed consumers report ABI v204 and all 203 headers match source.

# Round 542 live joint-effort demand binding sealed

- `docs/rounds/542_live_joint_effort_demand_binding_plan.md`
- `docs/rounds/542_live_joint_effort_demand_binding_progress.md`
- `data/round-542-live-joint-effort-demand-binding.json`

ABI v205 binds canonical torque and force proposals to the current interval-valued
velocity of the same physical joint without reusing an effort transform for velocity.
Windows passes 227/227 and Linux 228/228; installed consumers report ABI v205 and all
204 public headers match source.

# Round 543 live robust actuator-envelope feasibility sealed

- `docs/rounds/543_live_robust_actuator_envelope_feasibility_plan.md`
- `docs/rounds/543_live_robust_actuator_envelope_feasibility_progress.md`
- `data/round-543-live-robust-actuator-envelope-feasibility.json`

ABI v206 evaluates declared actuator feasibility over complete velocity intervals by
exact endpoint-plus-zero extrema. Windows passes 229/229 and Linux 230/230; installed
consumers report ABI v206 and all 205 public headers match source.

# Round 544 live affine acceleration witness sealed

- `docs/rounds/544_live_affine_acceleration_witness_plan.md`
- `docs/rounds/544_live_affine_acceleration_witness_progress.md`
- `data/round-544-live-affine-acceleration-witness.json`

ABI v207 publishes explicit initial-state affine constant-acceleration witnesses for
ABI v203 position and velocity reachability. Windows passes 231/231 and Linux 232/232;
installed consumers report ABI v207 and all 206 public headers match source.

# Round 545 live inverse-dynamics input assembly sealed

- `docs/rounds/545_live_inverse_dynamics_input_assembly_plan.md`
- `docs/rounds/545_live_inverse_dynamics_input_assembly_progress.md`
- `data/round-545-live-inverse-dynamics-input-assembly.json`

ABI v208 assembles complete lineage-bound ABI v9 rigid-tree inputs from current joint
state and affine acceleration witnesses without zero substitution. Windows passes
233/233 and Linux 234/234; installed consumers report ABI v208 and all 207 public
headers match source.

# Round 546 live inverse-dynamics effort sealed

- `docs/rounds/546_live_inverse_dynamics_effort_plan.md`
- `docs/rounds/546_live_inverse_dynamics_effort_progress.md`
- `data/round-546-live-inverse-dynamics-effort.json`

ABI v209 publishes dimensioned torque/force demands and transmitted body wrenches for
the exact ABI v208 declared problem. Windows passes 235/235 and Linux 236/236;
installed consumers report ABI v209 and all 208 public headers match source.

# Round 547 live dynamics actuator feasibility sealed

- `docs/rounds/547_live_dynamics_actuator_feasibility_plan.md`
- `docs/rounds/547_live_dynamics_actuator_feasibility_progress.md`
- `data/round-547-live-dynamics-actuator-feasibility.json`

ABI v210 joins exact inverse-dynamics-required effort to same-joint declared actuator
curves, signed transmission, efficiency, quadrants, and peak exposure. Windows passes
237/237 and Linux 238/238; installed consumers report ABI v210 and all 209 public
headers match source.

# Round 548 live interval inverse dynamics sealed

- `docs/rounds/548_live_interval_inverse_dynamics_plan.md`
- `docs/rounds/548_live_interval_inverse_dynamics_progress.md`
- `data/round-548-live-interval-inverse-dynamics.json`

ABI v211 propagates spatial-inertia, gravity/base-acceleration, and external-wrench
intervals through exact kinematics with outward-rounded recursive Newton-Euler
dynamics. Windows passes 239/239 and Linux 240/240; installed consumers report ABI
v211 and all 210 public headers match source.

# Round 549 live robust interval actuator feasibility sealed

- `docs/rounds/549_live_robust_interval_actuator_feasibility_plan.md`
- `docs/rounds/549_live_robust_interval_actuator_feasibility_progress.md`
- `data/round-549-live-robust-interval-actuator-feasibility.json`

ABI v212 checks every generalized effort in each ABI v211 interval against the
same-joint declared actuator using exact endpoint-plus-zero extrema. Windows passes
241/241 and Linux 242/242; installed consumers report ABI v212 and all 211 public
headers match source.

# Round 550 live inverse-dynamics state interval assembly sealed

- `docs/rounds/550_live_inverse_dynamics_state_interval_assembly_plan.md`
- `docs/rounds/550_live_inverse_dynamics_state_interval_assembly_progress.md`
- `data/round-550-live-inverse-dynamics-state-interval-assembly.json`

ABI v213 preserves declared position, velocity, and affine-acceleration intervals in
dynamics coordinates while reproducing ABI v208 nominal state byte-for-byte. Windows
passes 243/243 and Linux 244/244; installed consumers report ABI v213 and all 212
public headers match source.

# Round 551 live state-and-parameter interval inverse dynamics sealed

- `docs/rounds/551_live_state_parameter_interval_inverse_dynamics_plan.md`
- `docs/rounds/551_live_state_parameter_interval_inverse_dynamics_progress.md`
- `data/round-551-live-state-parameter-interval-inverse-dynamics.json`

ABI v214 combines state and parameter/load boxes through outward-rounded recursive
Newton-Euler dynamics, including audited interval trigonometry and multibody wrench
transport. Windows passes 246/246 and Linux 247/247; installed consumers report ABI
v214 and all 213 public headers match source.

# Round 552 live combined-interval actuator feasibility sealed

- `docs/rounds/552_live_combined_interval_actuator_feasibility_plan.md`
- `docs/rounds/552_live_combined_interval_actuator_feasibility_progress.md`
- `data/round-552-live-combined-interval-actuator-feasibility.json`

ABI v215 evaluates ABI v214 effort and ABI v213 velocity intervals together against
declared actuator limits using complete endpoint-plus-zero sign-cell candidates.
Windows passes 248/248 and Linux 249/249; installed consumers report ABI v215 and all
214 public headers match source.

# Round 553 live partitioned-state actuator feasibility sealed

- `docs/rounds/553_live_partitioned_state_actuator_feasibility_plan.md`
- `docs/rounds/553_live_partitioned_state_actuator_feasibility_progress.md`
- `data/round-553-live-partitioned-state-actuator-feasibility.json`

ABI v216 partitions the position--velocity state domain, preserves the ABI v207 affine
acceleration relation inside every cell, reruns outward interval dynamics, and
evaluates only same-cell effort--velocity rectangles. Five hundred generated problems
and 17,000 direct physical samples pass; Windows 250/250, Linux 251/251, and focused
ASan+UBSan 2/2 pass. The finite union remains conservative and does not claim an exact
reachable set, full correlation, real-world containment, safety, or execution
authority.

# Round 554 live arbitrary-state-cell interval dynamics preregistered

- `docs/rounds/554_live_arbitrary_state_cell_interval_dynamics_plan.md`

ABI v217 is preregistered to evaluate state subcells that do not contain the original
nominal state while sharing ABI v214's interval dynamics kernel. This is the required
primitive for repeated adaptive refinement beyond ABI v216's nominal-star cover; it
does not itself claim actuator feasibility, exact reachability, safety, or execution.

# Round 554 live arbitrary-state-cell interval dynamics sealed

- `docs/rounds/554_live_arbitrary_state_cell_interval_dynamics_plan.md`
- `docs/rounds/554_live_arbitrary_state_cell_interval_dynamics_progress.md`
- `data/round-554-live-arbitrary-state-cell-interval-dynamics.json`

ABI v217 evaluates arbitrary validated non-nominal cells through the shared ABI v214
interval dynamics kernel. One thousand cells and 17,000 physical samples pass;
Windows 252/252, Linux 253/253, and focused ASan+UBSan 2/2 pass.

# Round 555 live adaptive-state-partition actuator feasibility preregistered

- `docs/rounds/555_live_adaptive_state_partition_actuator_feasibility_plan.md`

ABI v218 is preregistered to repeatedly split arbitrary leaves, run ABI v217 per leaf,
and aggregate same-leaf actuator feasibility without repeated exposure updates.

# Round 555 live adaptive-state-partition actuator feasibility sealed

- `docs/rounds/555_live_adaptive_state_partition_actuator_feasibility_plan.md`
- `docs/rounds/555_live_adaptive_state_partition_actuator_feasibility_progress.md`
- `data/round-555-live-adaptive-state-partition-actuator-feasibility.json`

ABI v218 provides complete repeated midpoint refinement beyond nominal-star cells.
One thousand generated leaves and 5,000 independent samples pass; Windows 254/254,
Linux 255/255, and focused ASan+UBSan 2/2 pass.

# Round 556 live partition-refinement convergence audit preregistered

- `docs/rounds/556_live_partition_refinement_convergence_audit_plan.md`

ABI v219 is preregistered to audit nested ABI v218 budget trajectories, bound
monotonicity, verdict stability, and honest finite-tolerance stopping.

# Round 556 live partition-refinement convergence audit sealed

- `docs/rounds/556_live_partition_refinement_convergence_audit_plan.md`
- `docs/rounds/556_live_partition_refinement_convergence_audit_progress.md`
- `data/round-556-live-partition-refinement-convergence-audit.json`

ABI v219 replays complete nested ABI v218 trajectories and publishes finite-budget
monotonicity, terminal verdict stability, and trailing sustained-tolerance evidence.
Windows 256/256, Linux 257/257, and focused ASan+UBSan 2/2 pass.

# Round 557 live limiting-witness-guided partition preregistered

- `docs/rounds/557_live_limiting_witness_guided_partition_plan.md`

ABI v220 is preregistered to direct finite refinement toward the leaf currently
attaining the global actuator bound and compare it honestly with ABI v218's
geometry-first policy.

# Round 557 live limiting-witness-guided partition sealed

- `docs/rounds/557_live_limiting_witness_guided_partition_plan.md`
- `docs/rounds/557_live_limiting_witness_guided_partition_progress.md`
- `data/round-557-live-limiting-witness-guided-partition.json`

ABI v220 evaluates the current leaves before every split and targets one leaf
attaining the worst actuator bound. Windows 258/258, Linux 259/259, and focused
ASan+UBSan 2/2 pass. Equal-budget evidence does not establish policy dominance.

# Round 558 live co-limiting-cohort partition preregistered

- `docs/rounds/558_live_colimiting_cohort_partition_plan.md`

ABI v221 is preregistered to identify and refine tied limiting cohorts under a finite
budget while publishing incomplete cohort rounds honestly.

# Round 558 live co-limiting-cohort partition sealed

- `docs/rounds/558_live_colimiting_cohort_partition_plan.md`
- `docs/rounds/558_live_colimiting_cohort_partition_progress.md`
- `data/round-558-live-colimiting-cohort-partition.json`

ABI v221 freezes eight-ULP limiting cohorts and discloses complete or incomplete
budgeted rounds. Windows 260/260, Linux 261/261, and focused ASan+UBSan 2/2 pass.

# Round 559 live split-bound-reduction lookahead preregistered

- `docs/rounds/559_live_split_bound_reduction_lookahead_plan.md`

ABI v222 is preregistered to exhaustively evaluate every finite one-step midpoint
candidate and select by realized counterfactual global-bound reduction.

# Round 559 live split-bound-reduction lookahead sealed

- `docs/rounds/559_live_split_bound_reduction_lookahead_plan.md`
- `docs/rounds/559_live_split_bound_reduction_lookahead_progress.md`
- `data/round-559-live-split-bound-reduction-lookahead.json`

ABI v222 exhaustively evaluates finite one-step midpoint candidates and exactly
reproduces selected predictions. Windows 262/262, Linux 263/263, and focused
ASan+UBSan 2/2 pass.

# Round 560 live depth-two split lookahead preregistered

- `docs/rounds/560_live_depth_two_split_lookahead_plan.md`

ABI v223 is preregistered to exhaustively evaluate ordered two-split sequences when
the complete ABI v222 one-step set has zero immediate reduction.

# Round 560 live depth-two split lookahead sealed

- `docs/rounds/560_live_depth_two_split_lookahead_plan.md`
- `docs/rounds/560_live_depth_two_split_lookahead_progress.md`
- `data/round-560-live-depth-two-split-lookahead.json`

ABI v223 proves both sides of bounded depth-two search: one registered plateau is
escaped by a strictly improving ordered pair, while symmetric, generated, and fixed
systems honestly stop when every ordered pair remains flat. Windows 264/264, Linux
265/265, and focused ASan+UBSan 2/2 pass.

# Round 561 live alternating depth-two refinement preregistered

- `docs/rounds/561_live_alternating_depth_two_refinement_plan.md`

ABI v224 is preregistered to alternate complete one-step search with depth-two
fallback from each newly realized partition until budget or a joint bounded plateau.
# Round 561: live alternating depth-two refinement

ABI v224 reconstructs ABI v223's realized partition and alternates fresh exhaustive
one-step search with triggered exhaustive ordered depth-two fallback. A registered
pair unlocks a later greedy step, reducing the maximum ratio from
`1.8469999237768551` to `1.8362151810969705`. Windows 266/266, Linux 267/267,
ASan+UBSan 2/2, installed ABI v224 consumers, and 223/223 header parity pass.

# Round 562 selected: live depth-three plateau escape

The next preregistered falsification asks whether a certified ABI v224 joint plateau
can be escaped by an exhaustive ordered three-midpoint sequence. This remains a
finite registered-horizon test, not convergence or safety.
# Round 562: live depth-three plateau escape

ABI v225 proves that a certified one-step/depth-two plateau can still be escaped at
depth three. The positive oracle exhausts 192 triples and reduces the maximum ratio
from `2.0773012124702852` to `2.0772816537965308`; a separate 192-triple oracle stays
flat. Windows 268/268, Linux 269/269, ASan+UBSan 2/2, installed ABI v225 consumers,
and 224/224 public-header parity pass.

# Round 563 selected: unified physical-world transition interface

The next round stops extending search depth mechanically and consolidates robot
state, structured environment state, typed action, causal effects, alternative
futures, uncertainty, and provider plugins into one non-visual model-facing query.

# Round 563 sealed: unified physical-world transition interface

- `docs/rounds/563_unified_physical_world_transition_interface_plan.md`
- `docs/rounds/563_unified_physical_world_transition_interface_progress.md`
- `data/round-563-unified-physical-world-transition.json`

ABI v226 now exposes one provider-neutral structured-world transition query and its
four reference scenarios pass. Windows Release regression is 270/270.

# Round 564 selected: persistent multi-observation world memory

- `docs/rounds/564_persistent_multi_observation_world_memory_plan.md`

ABI v227 is preregistered to reconcile validated structured observations into durable
entity/relation memory with explicit association, bounded occlusion, hypothesis aging,
retirement, and atomic conflict refusal.

# Round 564 sealed: persistent multi-observation world memory

- `docs/rounds/564_persistent_multi_observation_world_memory_progress.md`
- `data/round-564-persistent-world-memory.json`

ABI v227 reconciles explicitly associated structured observations into durable,
canonical entity/relation memory. Windows 272/272, Linux 273/273, focused sanitizer
2/2, installed consumers on both platforms, and 226/226 header parity pass.

# Round 565 selected: memory-conditioned world-transition cycle

- `docs/rounds/565_memory_conditioned_world_transition_cycle_plan.md`

ABI v228 is preregistered to bind the exact accepted persistent-memory certificate
to action-conditioned alternatives while keeping predicted hypotheses separate from
observed durable memory.

# Round 565 sealed: memory-conditioned world-transition cycle

- `docs/rounds/565_memory_conditioned_world_transition_cycle_progress.md`
- `data/round-565-memory-conditioned-transition.json`

ABI v228 now roots analytic, learned, or hybrid alternative futures in the exact
accepted persistent-memory certificate without committing a forecast as observation.
Windows 274/274, Linux 275/275, sanitizer 2/2, installed consumers on both platforms,
and 227/227 public-header parity pass.

# Round 566 selected: goal-conditioned finite minimax action proposal

- `docs/rounds/566_goal_conditioned_finite_minimax_action_plan.md`

ABI v229 is preregistered to evaluate complete alternative futures for up to sixteen
memory-rooted typed actions against an explicit physical position goal and propose
only a unique finite-set minimax action.

# Round 566 sealed: goal-conditioned finite minimax action proposal

- `docs/rounds/566_goal_conditioned_finite_minimax_action_progress.md`
- `data/round-566-goal-conditioned-minimax-action.json`

ABI v229 now evaluates every supplied alternative world against an explicit physical
entity-position goal and embeds only the unique minimax typed action. Windows
276/276, Linux 277/277, sanitizer 2/2, installed consumers on both platforms, and
228/228 public-header parity pass.

# Round 567 selected: observed receding-horizon feedback

- `docs/rounds/567_observed_receding_horizon_feedback_plan.md`

ABI v230 is preregistered to bind a prior memory/action proposal, explicit observed
action outcome, and later observed memory to goal-progress and replanning decisions
without treating proposal or prediction as execution evidence.

# Round 567 sealed: observed receding-horizon feedback

- `docs/rounds/567_observed_receding_horizon_feedback_progress.md`
- `data/round-567-observed-receding-horizon-feedback.json`

ABI v230 now reconstructs observed goal progress across memory updates and reports
reached/progress/no-progress/diverged replanning decisions. Windows 278/278, Linux
279/279, sanitizer 2/2, installed consumers on both platforms, and 229/229 public
header parity pass.

# Round 568 selected: goal-directed velocity candidate generation

- `docs/rounds/568_goal_directed_velocity_candidate_generation_plan.md`

ABI v231 is preregistered to regenerate a small embodiment-bound velocity candidate
set from the latest persistent memory and goal after every feedback decision.

# Round 568 sealed: goal-directed velocity candidate generation

- `docs/rounds/568_goal_directed_velocity_candidate_generation_progress.md`
- `data/round-568-goal-directed-velocity-candidates.json`

ABI v231 now regenerates hold, signed-axis, and normalized goal-direction typed
velocity actions from current memory. Windows 280/280, Linux 281/281, sanitizer 2/2,
installed consumers on both platforms, and 230/230 public-header parity pass.

# Research-to-product completion tracker

`docs/40_research_to_product_progress.md` defines the fixed weighted rubric, current
57.92% evidence-supported state (public shorthand 58%), milestone gates, update
protocol, and change log.
`data/research-to-product-progress.json` is the matching machine-readable state. Both
must be updated whenever a round changes a scored product capability.

# Round 575 sealed: observation-backed virtual grasp/place

- `docs/rounds/575_virtual_grasp_place_closed_loop_plan.md`
- `docs/rounds/575_virtual_grasp_place_closed_loop_progress.md`
- `data/round-575-virtual-grasp-place-closed-loop.json`

The shared nonvisual stack now completes reach, close, attached carry, stationary
release, and target support through fresh observation and persistent memory. The
weighted score is 50.30%; milestone certification still requires a second materially
different embodiment.

# Round 576 sealed: two-embodiment grasp/place

- `docs/rounds/576_two_embodiment_grasp_place_plan.md`
- `docs/rounds/576_two_embodiment_grasp_place_progress.md`
- `data/round-576-two-embodiment-grasp-place.json`

Installed ABI v236 supplies rectangular full-rank canonical-to-body action mapping.
One shared controller completes grasp/place through prismatic and wheel-driven bodies,
certifying the 50% coherent-simulation milestone. Current weighted completion is
52.16%; the next major gate is the 60% trainable open system.

# Round 577 sealed: unified training-job compiler

- `docs/rounds/577_unified_training_job_compiler_plan.md`
- `docs/rounds/577_unified_training_job_compiler_progress.md`
- `data/round-577-unified-training-job-compiler.json`

Checksum-bound user data now compiles into immutable learned-transition or hybrid
analytic-residual jobs with no training side effects. Current weighted completion is
52.71%; the next boundary is executing these plans through a common worker.

# Round 578 sealed: resumable training-worker protocol

- `docs/rounds/578_resumable_training_worker_protocol_plan.md`
- `docs/rounds/578_resumable_training_worker_protocol_progress.md`
- `data/round-578-resumable-training-worker-protocol.json`

Compiled jobs now have backend-neutral leases, heartbeats, immutable checkpoints,
pause/resume, stale takeover, and tamper-evident inspection. No training was run;
current weighted completion is 53.05%.

# Round 579 sealed: training-backend plug-in conformance

- `docs/rounds/579_training_backend_plugin_conformance_plan.md`
- `docs/rounds/579_training_backend_plugin_conformance_progress.md`
- `data/round-579-training-backend-plugin-conformance.json`

Compiled learned and hybrid jobs now bind to a content-addressed process-isolated
backend capability package. Execution remains unavailable; current completion is
53.36%.

# Round 580 sealed: fit-execution envelope

- `docs/rounds/580_fit_execution_envelope_plan.md`
- `docs/rounds/580_fit_execution_envelope_progress.md`
- `data/round-580-fit-execution-envelope.json`

A live worker can prepare an immutable fit-only request containing only training
rows while validation, calibration, and test content stays withheld. No backend was
called; current completion is 53.74%.

# Round 581 sealed: validation-only selection envelope

- `docs/rounds/581_selection_execution_envelope_plan.md`
- `docs/rounds/581_selection_execution_envelope_progress.md`
- `data/round-581-selection-execution-envelope.json`

The next phase now receives only validation rows plus the exact ledger-verified fit
checkpoint. The sealed checkpoint is synthetic and no selection ran. Current
completion is 54.08%.

# Round 582 sealed: calibration-only execution envelope

- `docs/rounds/582_calibration_execution_envelope_plan.md`
- `docs/rounds/582_calibration_execution_envelope_progress.md`
- `data/round-582-calibration-execution-envelope.json`

Calibration preparation now receives only calibration rows and the exact selection
checkpoint while test remains sealed. No calibration ran; completion is 54.42%.

# Round 583 sealed: single-use final-test envelope

- `docs/rounds/583_single_use_final_test_envelope_plan.md`
- `docs/rounds/583_single_use_final_test_envelope_progress.md`
- `data/round-583-single-use-final-test-envelope.json`

Test data is exposed only after calibration lineage and an irreversible worker-ledger
claim. Repeat access and later checkpoint tuning fail closed. No evaluation ran;
completion is 54.95%.

# Round 584 sealed: backend execution transport

- `docs/rounds/584_backend_execution_transport_plan.md`
- `docs/rounds/584_backend_execution_transport_progress.md`
- `data/round-584-backend-execution-transport.json`

Fit, selection, and calibration envelopes now traverse one bounded external-process
protocol. The fixture performs no model work and execution remains unavailable;
completion is 55.40%.

# Round 585 sealed: framework-neutral trainer adapter

- `docs/rounds/585_framework_neutral_trainer_adapter_plan.md`
- `docs/rounds/585_framework_neutral_trainer_adapter_progress.md`
- `data/round-585-framework-neutral-trainer-adapter.json`

Learned and hybrid jobs now compile into exact tensor, model, loss, optimizer,
checkpoint, and role contracts. Hybrid math binds its analytic operator by hash. No
framework or optimizer ran; completion is 55.83%.

# Round 586 sealed: PyTorch zero-step trainer adapter

- `docs/rounds/586_pytorch_zero_step_adapter_plan.md`
- `docs/rounds/586_pytorch_zero_step_adapter_progress.md`
- `data/round-586-pytorch-zero-step-adapter.json`

Real learned and hybrid PyTorch graphs, AdamW initialization, finite synthetic probes,
and SafeTensors round trips now pass. No dataset or optimizer step ran; completion is
56.23%.

# Round 587 sealed: self-contained user training launch

- `docs/rounds/587_self_contained_user_training_launch_plan.md`
- `docs/rounds/587_self_contained_user_training_launch_progress.md`
- `data/round-587-self-contained-user-training-launch.json`

Learned and hybrid bundles now carry fit-only rows, exact mathematics, initialized
parameters, lineage, and a real explicitly confirmed training entrypoint. No training
was invoked; completion is 56.65%.

# Round 588 sealed: training environment doctor

- `docs/rounds/588_training_environment_doctor_plan.md`
- `docs/rounds/588_training_environment_doctor_progress.md`
- `data/round-588-training-environment-doctor.json`

Strict host snapshots now produce actionable dependency/resource/device admission for
both user launch bundles. Readiness is not authorization and no training ran;
completion is 56.99%.

# Round 589 sealed: polyhedral force-closure grasp certificate

- `docs/rounds/589_polyhedral_force_closure_plan.md`
- `docs/rounds/589_polyhedral_force_closure_progress.md`
- `data/round-589-polyhedral-force-closure.json`

Observed 3D contact geometry now supports rank-six positive-span closure and bounded
external-wrench resistance under friction and force caps. The certificate does not
yet authorize attachment; completion is 57.92%.

# Round 590 sealed: force-aware attachment gate

- `docs/rounds/590_force_aware_attachment_gate_plan.md`
- `docs/rounds/590_force_aware_attachment_gate_progress.md`
- `data/round-590-force-aware-attachment-gate.json`

Fresh aligned contact evidence can now justify a proposal to attach, while only a
later observed relation may enter accepted state. Missed closes retry and unjustified
attachments are quarantined; completion is 58.73%.

# Round 591 sealed: observed attachment memory transaction

- `docs/rounds/591_observed_attachment_memory_transaction_plan.md`
- `docs/rounds/591_observed_attachment_memory_transaction_progress.md`
- `data/round-591-observed-attachment-memory-transaction.json`

Force-aware reconciliation now crosses an exact-once, revisioned, tamper-evident
observed-memory boundary. Quarantined attachment cannot mutate memory; completion is
59.20%.

# Round 592 sealed: portable observed attachment memory ABI

- `docs/rounds/592_portable_observed_attachment_memory_abi_plan.md`
- `docs/rounds/592_portable_observed_attachment_memory_abi_progress.md`
- `data/round-592-portable-observed-attachment-memory-abi.json`

ABI v237 exposes the observed-only relation transaction to installed C17 consumers.
Completion is 59.59% (rounded shorthand 60%); the formal training milestone remains
open.

# Round 593 sealed: native polyhedral force-closure ABI

- `docs/rounds/593_native_polyhedral_force_closure_abi_plan.md`
- `docs/rounds/593_native_polyhedral_force_closure_abi_progress.md`
- `data/round-593-native-polyhedral-force-closure-abi.json`

ABI v238 ports rank, positive-span, capped wrench resistance, and ABI v237 proposal
generation to installed C consumers with Python/native parity. Completion is 59.72%;
the formal training milestone remains open.

# Round 594 sealed: native force-aware observed grasp cycle

- `docs/rounds/594_native_force_aware_observed_grasp_cycle_plan.md`
- `docs/rounds/594_native_force_aware_observed_grasp_cycle_progress.md`
- `data/round-594-native-force-aware-observed-grasp-cycle.json`

ABI v239 composes force evidence, proposal, later observation, reconciliation, and
atomic observed memory in one installed native call. Completion is 59.93%; formal
training milestone remains open.

# Round 595 sealed: acceleration-aware dynamic grasp ABI

- `docs/rounds/595_acceleration_aware_dynamic_grasp_abi_plan.md`
- `docs/rounds/595_acceleration_aware_dynamic_grasp_abi_progress.md`
- `data/round-595-acceleration-aware-dynamic-grasp-abi.json`

ABI v240 applies gravity, demanded linear/angular acceleration, and gyroscopic
Newton–Euler loading before bounded grasp-resistance certification. Completion is
60.44%; the numerical threshold is crossed, while the formal training milestone
remains open.

# Round 596 sealed: compliant stick–slip contact ABI

- `docs/rounds/596_compliant_stick_slip_contact_abi_plan.md`
- `docs/rounds/596_compliant_stick_slip_contact_abi_progress.md`
- `data/round-596-compliant-stick-slip-contact-abi.json`

ABI v241 evolves revisioned normal compression and tangential spring memory through
separated, sticking, and sliding modes with explicit elastic-energy and dissipation
accounting. Completion is 61.17%; the formal training milestone remains open.

# Round 597 sealed: multi-contact grasp trajectory analysis

- `docs/rounds/597_multicontact_grasp_trajectory_analysis_plan.md`
- `docs/rounds/597_multicontact_grasp_trajectory_analysis_progress.md`
- `data/round-597-multicontact-grasp-trajectory-analysis.json`

ABI v242 composes revisioned compliant contact state with dynamic grasp loading over
a bounded supplied trajectory and retains the exact first physical failure. Completion
is 62.32%; candidate comparison and the formal training milestone remain open.

# Round 598 sealed: physical grasp trajectory decision

- `docs/rounds/598_physical_grasp_trajectory_decision_plan.md`
- `docs/rounds/598_physical_grasp_trajectory_decision_progress.md`
- `data/round-598-physical-grasp-trajectory-decision.json`

ABI v243 excludes nonviable supplied trajectories, compares surviving goal/risk
costs, recommends deterministically, or abstains. Completion is 63.33%; execution and
the formal training milestone remain open.

# Round 599 sealed: minimum-jerk grasp trajectory synthesis

- `docs/rounds/599_minimum_jerk_grasp_trajectory_synthesis_plan.md`
- `docs/rounds/599_minimum_jerk_grasp_trajectory_synthesis_progress.md`
- `data/round-599-minimum-jerk-grasp-trajectory-synthesis.json`

ABI v244 generates a bounded, log-duration family of minimum-jerk rigid-object
references and routes every candidate through physical trajectory analysis and
decision. Completion is 64.17%; robot realizability, collision safety, and the formal
training milestone remain open.

# Round 600 active: robot grasp-trajectory velocity realizability

- `docs/rounds/600_robot_grasp_trajectory_velocity_realizability_plan.md`

The preregistered next gate joins generated rigid-object twists to declared robot
Jacobians and joint-velocity bounds. It is explicitly a sampled velocity-level test,
not continuous inverse kinematics or execution authorization.

# Round 600 sealed: robot grasp-trajectory velocity realizability

- `docs/rounds/600_robot_grasp_trajectory_velocity_realizability_plan.md`
- `docs/rounds/600_robot_grasp_trajectory_velocity_realizability_progress.md`
- `data/round-600-robot-grasp-trajectory-velocity-realizability.json`

ABI v245 filters generated physical alternatives through a robot-specific bounded
Jacobian feasibility test and reselects or abstains. Completion is 64.82%; continuous
inverse kinematics, collision safety, effort feasibility, and training remain open.

# Round 601 active: position-consistent robot grasp path

- `docs/rounds/601_position_consistent_robot_grasp_path_plan.md`

The next gate connects sampled velocity witnesses into one joint-position and
forward-kinematic path, while retaining explicit nonclaims for collision, dynamics,
safety, and execution.

# Round 601 sealed: position-consistent robot grasp path

- `docs/rounds/601_position_consistent_robot_grasp_path_plan.md`
- `docs/rounds/601_position_consistent_robot_grasp_path_progress.md`
- `data/round-601-position-consistent-robot-grasp-path.json`

ABI v246 recomputes native forward kinematics, validates joint limits and path
velocities, preserves valid refinement, and excludes disconnected/singular paths.
Completion is 65.47%; collision and dynamic trackability remain open.

# Round 602 active: continuous swept robot-environment collision gate

- `docs/rounds/602_continuous_swept_robot_environment_collision_plan.md`

The next gate conservatively covers robot link capsules over each complete path
interval against self-collision and declared static obstacles, with unresolved cases
abstaining instead of receiving a collision-free label.

# Round 602 sealed: continuous swept robot-environment collision gate

- `docs/rounds/602_continuous_swept_robot_environment_collision_plan.md`
- `docs/rounds/602_continuous_swept_robot_environment_collision_progress.md`
- `data/round-602-continuous-swept-robot-environment-collision.json`

ABI v247 proves terminal-cover separation, records exact collision witnesses, and
abstains on unresolved overlap for robot self-collision and declared static obstacles.
Completion is 66.36%; perception completeness, moving agents, and dynamic trackability
remain open.

# Round 603 active: robot path acceleration and effort feasibility gate

- `docs/rounds/603_robot_path_acceleration_effort_feasibility_plan.md`

The next gate composes the collision-cleared path with analytically consistent joint
acceleration, native inverse dynamics, and declared actuator envelopes. Continuous
evidence must prove feasibility between nodes; insufficient evidence abstains.

# Round 603 sealed: robot path acceleration and effort feasibility gate

- `docs/rounds/603_robot_path_acceleration_effort_feasibility_plan.md`
- `docs/rounds/603_robot_path_acceleration_effort_feasibility_progress.md`
- `data/round-603-robot-path-acceleration-effort-feasibility.json`

ABI v248 adds exact minimum-jerk acceleration limits and remainder-bounded signed
inverse-dynamics effort envelopes to the collision-cleared grasp path. Completion is
67.34%; learned validation, moving agents, feedback, and hardware evidence remain.

# Round 604 active: time-indexed moving-obstacle uncertainty gate

- `docs/rounds/604_time_indexed_moving_obstacle_uncertainty_plan.md`

The next gate synchronizes robot motion with declared moving-entity hypotheses and
uncertainty tubes. Only complete-horizon separation is safe; nominal collision is a
collision, and conservative tube overlap abstains.

# Round 604 sealed: time-indexed moving-obstacle uncertainty gate

- `docs/rounds/604_time_indexed_moving_obstacle_uncertainty_plan.md`
- `docs/rounds/604_time_indexed_moving_obstacle_uncertainty_progress.md`
- `data/round-604-time-indexed-moving-obstacle-uncertainty.json`

ABI v249 synchronizes the dynamically feasible robot path with constant-velocity
entity hypotheses and growing uncertainty tubes. Completion is 68.69%; perception,
calibrated behavior prediction, adaptive feedback, and hardware remain open.

# Round 605 active: causal start-time wait/replan decision gate

- `docs/rounds/605_causal_start_time_wait_replan_decision_plan.md`

The next gate evaluates execute-now and delayed-start counterfactuals against one
moving-world prediction, selecting execute, wait, or replan without granting runtime
execution authority.

# Round 605 sealed: causal start-time wait/replan decision gate

- `docs/rounds/605_causal_start_time_wait_replan_decision_plan.md`
- `docs/rounds/605_causal_start_time_wait_replan_decision_progress.md`
- `data/round-605-causal-start-time-wait-replan-decision.json`

ABI v250 evaluates start-time counterfactuals while propagating one prediction
lineage, producing execute-now, wait-then-execute, or replan proposals. Completion is
69.57%; feedback replanning, perception, learned calibration, and hardware remain.

# Round 606 active: observation-driven schedule revalidation

- `docs/rounds/606_observation_driven_schedule_revalidation_plan.md`

The next gate recomputes a prior execute/wait/replan proposal under a newer structured
environment epoch and distinguishes unchanged, revised, or cancel/replan analysis.

# Round 606 sealed: observation-driven schedule revalidation

- `docs/rounds/606_observation_driven_schedule_revalidation_plan.md`
- `docs/rounds/606_observation_driven_schedule_revalidation_progress.md`
- `data/round-606-observation-driven-schedule-revalidation.json`

ABI v251 immutably recomputes old and fresh evidence chains and classifies proposal
changes as unchanged, revised, or cancel/replan. Completion is 70.51%; sensor
integration, continuous feedback, training, and hardware evidence remain open.

# Round 607 sealed: tracked-object observation to motion-hypothesis adapter

- `docs/rounds/607_tracked_object_observation_motion_hypothesis_adapter_plan.md`
- `docs/rounds/607_tracked_object_observation_motion_hypothesis_adapter_progress.md`
- `data/round-607-tracked-object-observation-motion-hypothesis-adapter.json`

ABI v252 gives perception and simulator front ends a sensor-independent tracked-
object ingress contract while keeping raw image/video processing outside the model.
Completion is 71.82%; upstream association, fusion, calibration, training, and
hardware evidence remain open.

# Round 608 sealed: conservative multi-source track fusion and persistence

- `docs/rounds/608_multi_source_track_fusion_persistence_plan.md`
- `docs/rounds/608_multi_source_track_fusion_persistence_progress.md`
- `data/round-608-multi-source-track-fusion-persistence.json`

ABI v253 combines correlated structured observations without silently assuming
independence and persists the resulting track through bounded dropout. Completion is
73.04%; association, calibration, training, hardware, and safety remain open.

# Round 609 sealed: ambiguity-aware structured track association

- `docs/rounds/609_ambiguity_aware_track_association_plan.md`
- `docs/rounds/609_ambiguity_aware_track_association_progress.md`
- `data/round-609-ambiguity-aware-track-association.json`

ABI v254 constructs bounded physical identity hypotheses, selects only uniquely
supported assignments, and abstains rather than silently swapping identities.
Completion is 74.56%; learned identity, training, hardware, and safety remain open.

# Round 610 sealed: ambiguous-identity causal branch decision

- `docs/rounds/610_ambiguous_identity_causal_branch_decision_plan.md`
- `docs/rounds/610_ambiguous_identity_causal_branch_decision_progress.md`
- `data/round-610-ambiguous-identity-causal-branch-decision.json`

ABI v255 carries competing identity mappings into independently recomputed physical
future branches and permits proposals only when consequences agree. Completion is
75.60%; training, multi-scan tracking, hardware, and safety remain open.

# Round 611 sealed: multi-scan identity-hypothesis persistence

- `docs/rounds/611_multiscan_identity_hypothesis_persistence_plan.md`
- `docs/rounds/611_multiscan_identity_hypothesis_persistence_progress.md`
- `data/round-611-multiscan-identity-hypothesis-persistence.json`

ABI v256 persists bounded identity alternatives across observation epochs so a
temporary crossing cannot force an unsupported identity collapse. Completion is
76.86%; occlusion survival, learned identity, training, hardware, and safety remain.

# Round 612 sealed: occlusion-aware identity survival and reacquisition

- `docs/rounds/612_occlusion_aware_identity_survival_reacquisition_plan.md`
- `docs/rounds/612_occlusion_aware_identity_survival_reacquisition_progress.md`
- `data/round-612-occlusion-aware-identity-survival-reacquisition.json`

ABI v257 keeps explicitly predicted-only identity histories alive through bounded
missed observations, retires them explicitly, and reconnects survivors to fresh
structured evidence. Completion is 78.07%; learned behavior, training, hardware,
and safety remain open.

# Round 613 sealed: bounded multi-mode behavior prediction

- `docs/rounds/613_bounded_multimode_behavior_prediction_plan.md`
- `docs/rounds/613_bounded_multimode_behavior_prediction_progress.md`
- `data/round-613-bounded-multimode-behavior-prediction.json`

ABI v258 derives coast, bounded-brake, and left/right-turn alternatives from every
active structured track, exports conservative nonlinear-motion tubes, and evaluates
them through collision/schedule reasoning. Completion is 79.00%; learned behavior,
training, hardware, and safety remain open.

# Round 614 sealed: bounded joint-scene behavior scenarios

- `docs/rounds/614_bounded_joint_scene_behavior_scenarios_plan.md`
- `docs/rounds/614_bounded_joint_scene_behavior_scenarios_progress.md`
- `data/round-614-bounded-joint-scene-behavior-scenarios.json`

ABI v259 composes per-object ABI v258 modes into complete simultaneous scene futures
without silent pruning and evaluates all 32 challenge scenarios through conservative
collision/schedule reasoning. Completion is 79.85%; training, hardware, operational
safety, and learned/coupled interaction behavior remain open.

# Round 615 sealed: joint-scene minimax action selection

- `docs/rounds/615_joint_scene_minimax_action_selection_plan.md`
- `docs/rounds/615_joint_scene_minimax_action_selection_progress.md`
- `data/round-615-joint-scene-minimax-action-selection.json`

ABI v260 compares three action candidates against every retained joint scene,
recomputes all 96 lower-level decisions, and returns a unique minimax proposal or
explicit tie/unsafe abstention. Completion is 80.38%; the production gate remains
uncertified.

# Round 616 sealed: action-conditioned coupled scene transition

- `docs/rounds/616_action_conditioned_coupled_scene_transition_plan.md`
- `docs/rounds/616a_action_conditioned_minimax_bridge_amendment.md`
- `docs/rounds/616_action_conditioned_coupled_scene_transition_progress.md`
- `data/round-616-action-conditioned-coupled-scene-transition.json`

ABIs v261/v262 make object futures causally depend on robot contact actions and join
those consequences with all 32 exogenous scenes for robust selection. Completion is
81.57%; training, hardware, operational safety, and production deployment remain open.

# Round 617 sealed: multistep action-conditioned scene rollout

- `docs/rounds/617_multistep_action_conditioned_scene_rollout_plan.md`
- `docs/rounds/617a_multistep_sequence_minimax_amendment.md`
- `docs/rounds/617_multistep_action_conditioned_scene_rollout_progress.md`
- `data/round-617-multistep-action-conditioned-scene-rollout.json`

ABIs v263/v264 persist physical state through bounded action/observation sequences
and select among complete sequences from their robust terminal consequences.
Completion is 82.32%; training, hardware, operational safety, and production
deployment remain open.

# Round 618 sealed: rotational action-conditioned rigid-body transition

- `docs/rounds/618_rotational_action_conditioned_rigid_body_transition_plan.md`
- `docs/rounds/618_rotational_action_conditioned_rigid_body_transition_progress.md`
- `data/round-618-rotational-action-conditioned-rigid-body-transition.json`

ABI v265 binds orientation, angular velocity, SPD inertia, off-center impulse,
angular momentum, quaternion propagation, and rotational energy into the sealed
action-conditioned transition. Completion is 83.07%; training, hardware, operational
safety, and production deployment remain open.

# Round 619 sealed: action-conditioned simultaneous multicontact scene

- `docs/rounds/619_action_conditioned_simultaneous_multicontact_scene_plan.md`
- `docs/rounds/619_action_conditioned_simultaneous_multicontact_scene_progress.md`
- `data/round-619-action-conditioned-simultaneous-multicontact-scene.json`

ABI v266 solves multiple rigid bodies and contacts together so contact ordering
cannot manufacture a different physical future. Completion is 83.90%; training,
hardware, operational safety, and production deployment remain open.

# Round 620 sealed: action-conditioned sustained multicontact state

- `docs/rounds/620_action_conditioned_sustained_multicontact_state_plan.md`
- `docs/rounds/620_action_conditioned_sustained_multicontact_state_progress.md`
- `data/round-620-action-conditioned-sustained-multicontact-state.json`

ABI v267 persists contact state across bounded steps so support, rest, stick/slip,
separation, and stacked bodies can be reasoned about causally. Completion is 84.63%;
training, hardware, operational safety, and production deployment remain open.

# Round 621 sealed: fixed-base articulated contact dynamics

- `docs/rounds/621_action_conditioned_articulated_contact_dynamics_plan.md`
- `docs/rounds/621a_fixed_base_scope_amendment.md`
- `docs/rounds/621_action_conditioned_articulated_contact_dynamics_progress.md`
- `data/round-621-action-conditioned-articulated-contact-dynamics.json`

ABI v268 couples fixed-base robot links/joints, actuator effort, gravity, and
environment contact in one generalized transition. Completion is 85.54%; floating
base, training, hardware, operational safety, and deployment remain open.

# Round 622 sealed: floating-base articulated contact dynamics

- `docs/rounds/622_floating_base_articulated_contact_dynamics_plan.md`
- `docs/rounds/622_floating_base_articulated_contact_dynamics_progress.md`
- `data/round-622-floating-base-articulated-contact-dynamics-progress.json`

ABI v269 reconstructs and solves a coupled 6+n floating-base, joint, and frictional
contact transition with momentum, work, uncertainty, and lineage receipts. Completion
is 86.57%; training, hardware, operational safety, and deployment remain open.

# Round 623 sealed: independent floating-articulated physics-engine validation

- `docs/rounds/623_independent_floating_articulated_physics_engine_validation_plan.md`
- `docs/rounds/623_independent_floating_articulated_physics_engine_validation_progress.md`
- `data/round-623-independent-floating-articulated-physics-engine-validation-progress.json`

The frozen ABI v269 scenarios agree with an independent PyBullet DIRECT process on
analytical, coupling, support, multicontact, friction, invariance, refinement, and
failure gates. Completion is 87.22%; this is virtual physics, not HIL or hardware.

# Round 624 sealed: independent runtime safety and shadow deployment

- `docs/rounds/624_independent_runtime_safety_shadow_deployment_plan.md`
- `docs/rounds/624_independent_runtime_safety_shadow_deployment_progress.md`
- `data/round-624-independent-runtime-safety-shadow-deployment-progress.json`
- `data/round-624-independent-runtime-safety-shadow-deployment.json`

The installed gateway places the latest reasoning and independent virtual plant
behind separate fail-closed software with exact shadow hold, bounded virtual-active
traces, frame/sequence/timing checks, physical envelopes, acknowledgement/outcome
watchdogs, protective/emergency latches, authorized reset, and hash-chained audit
evidence. Completion is 87.97%; this is virtual-only software and cannot claim
safety-rated hardware authority, HIL, ROS 2, or real-robot execution.

# Round 625 sealed: persistent closed-loop virtual embodiment

- `docs/rounds/625_persistent_closed_loop_virtual_embodiment_plan.md`
- `docs/rounds/625_persistent_closed_loop_virtual_embodiment_progress.md`
- `data/round-625-persistent-closed-loop-virtual-embodiment-progress.json`
- `specs/round625_persistent_closed_loop_virtual_embodiment.json`
- `native/worldmodel_round625_abi269_state_rollout_runner.cpp`
- `runtime/round625_closed_loop_virtual_controller.py`
- `simulators/round625_stateful_pybullet_plant.py`
- `experiments/625_persistent_closed_loop_virtual_embodiment_harness.py`
- `data/round-625-persistent-closed-loop-amended-nominal.json`
- `data/round-625-persistent-closed-loop-contact-bearing.json`
- `data/round-625-persistent-closed-loop-adversarial-matrix.json`

The sealed gate replaces disconnected scenario cycles with one persistent episode:
each measured PyBullet state becomes the next ABI v269 reasoning input, a native
finite-horizon causal search selects goal-directed actions, and only the independent
Round 624 gateway may authorize a virtual step. Nominal, contact, adversarial,
installed, and 384/384 regression gates pass. Completion is 88.72%; the evidence is
virtual-only and grants no hardware execution authority.

# Round 626 sealed: live multisensor environment-state ingestion

- `docs/rounds/626_live_multisensor_environment_state_ingestion_plan.md`
- `docs/rounds/626_live_multisensor_environment_state_ingestion_progress.md`
- `data/round-626-live-multisensor-environment-state-ingestion-progress.json`
- `specs/round626_live_multisensor_environment_state_ingestion.json`
- `schemas/round626_live_sensor_frame.schema.json`
- `simulators/round626_asynchronous_virtual_sensor_producer.py`
- `runtime/round626_atomic_multisensor_synchronizer.py`
- `runtime/round626_environment_state_abi_bridge.py`
- `experiments/626_live_multisensor_environment_state_ingestion_harness.py`
- `data/round-626-live-multisensor-environment-state-ingestion.json`

This sealed round synchronizes asynchronous encoder, IMU, contact, and structured
proximity/object telemetry into atomic uncertainty-bearing persistent state, feeds
ABI v269, and passes the independent gateway in shadow mode. Installed and 385/385
regression gates pass. Completion is 89.52%; no raw-perception or hardware claim follows.

# Round 627 sealed: declarative company robot adapter

- `docs/rounds/627_declarative_company_robot_adapter_plan.md`
- `docs/rounds/627_declarative_company_robot_adapter_progress.md`
- `data/round-627-declarative-company-robot-adapter-progress.json`
- `specs/round627_declarative_company_robot_adapter.json`
- `schemas/round627_vendor_adapter_frame.schema.json`
- `runtime/round627_declarative_robot_adapter.py`
- `simulators/round627_virtual_vendor_device.py`
- `experiments/627_declarative_company_robot_adapter_harness.py`
- `data/round-627-declarative-company-robot-adapter.json`
- `data/round-627-declarative-company-robot-adapter-installed.json`

This sealed round proves configuration-only bidirectional mapping between two
materially different vendor telemetry/action layouts and one canonical robot contract.
Real gateway acknowledgement/outcome lifecycles, shadow non-dispatch, atomic faults,
four transformations, source/install parity, and 386/386 regression pass. Completion
is 90.22%; the evidence is virtual-only and grants no hardware execution authority.

# Round 628 sealed: capability-bound variable embodiment gateway

- `docs/rounds/628_capability_bound_variable_embodiment_gateway_plan.md`
- `docs/rounds/628_capability_bound_variable_embodiment_gateway_progress.md`
- `data/round-628-capability-bound-variable-embodiment-gateway-progress.json`
- `specs/round628_variable_embodiments.json`
- `schemas/round628_variable_embodiment_source.schema.json`
- `schemas/round628_compiled_manifest.schema.json`
- `schemas/round628_runtime_lifecycle_frame.schema.json`
- `runtime/round628_embodiment_manifest_compiler.py`
- `runtime/round628_capability_negotiator.py`
- `runtime/round628_typed_variable_embodiment_adapter.py`
- `runtime/round628_variable_typed_safety_gateway.py`
- `simulators/round628_variable_vendor_device.py`
- `experiments/628_capability_bound_manifest_compiler_harness.py`
- `experiments/628_capability_negotiation_harness.py`
- `experiments/628_typed_variable_adapter_harness.py`
- `experiments/628_variable_typed_gateway_harness.py`
- `experiments/628_variable_typed_gateway_adversarial_harness.py`
- `experiments/628_variable_embodiment_transformations_harness.py`
- `data/round-628-compiled-variable-embodiments.json`
- `data/round-628-manifest-compiler-evidence.json`
- `data/round-628-capability-negotiation-evidence.json`
- `data/round-628-typed-variable-adapter-evidence.json`
- `data/round-628-variable-typed-gateway-evidence.json`
- `data/round-628-variable-typed-gateway-adversarial-evidence.json`
- `data/round-628-variable-embodiment-transformations-evidence.json`

This sealed round removes the fixed two-joint effort-only deployment assumption. It
proves immutable manifests, exact capability negotiation, variable channel dimensions,
typed action families, and an independent virtual gateway for a six-axis arm/gripper
and mobile manipulator across four vendor layouts. Sixty-seven adversarial faults, six
transformations, source/install parity, Round 624 compatibility, and 392/392 regression
pass. Completion is 90.97%; no real-hardware or physical-authority claim follows.

# Round 629 sealed: pinned ROS 2 DDS typed lifecycle bridge

- `docs/rounds/629_pinned_ros2_dds_typed_lifecycle_bridge_plan.md`
- `docs/rounds/629_pinned_ros2_dds_typed_lifecycle_bridge_progress.md`
- `data/round-629-pinned-ros2-dds-typed-lifecycle-bridge-progress.json`
- `specs/round629_ros2_dds_typed_lifecycle_bridge.json`

This round moves the Round 628 typed lifecycle across an actual ROS 2 Jazzy/Fast DDS
graph in independently supervised, digest-pinned containers. All 10/10 gates pass:
both embodiments and all typed capabilities, lifecycle and shadow semantics, QoS and
timing, semantic/process faults, restart/domain isolation, transformations, clean
installed parity, predecessor audits, strict build, and 393/393 full regression.
Completion is 91.62%; this does not establish real-hardware authority.

# Round 630 sealed: Gazebo Harmonic ROS 2 closed-loop embodiments

- `docs/rounds/630_gazebo_harmonic_ros2_closed_loop_embodiments_plan.md`
- `docs/rounds/630_gazebo_harmonic_ros2_closed_loop_embodiments_progress.md`
- `data/round-630-gazebo-harmonic-ros2-closed-loop-embodiments-progress.json`
- `specs/round630_gazebo_harmonic_ros2_closed_loop_embodiments.json`

This preregistered round requires two distinct bodies to complete measured reach and
contact-bearing push tasks through actual Gazebo Harmonic, Gazebo Transport,
`ros_gz_bridge`, ROS 2/DDS, and the generated worldmodel lifecycle. Its ten gates
explicitly forbid direct state mutation, prerecorded traces, and transport bypasses.
All 10 gates pass: the reproducible pinned DART-backed runtime, both exact
manifest-bound SDF bodies, the real four-layer dual transport path, 40 exact closed
lifecycles per body, and independently audited arm-reach plus measured-contact object
push outcomes, independent SDF/contact mechanics reconstruction, fixed/half-step
replay, delayed launch, order-independent lineage reconstruction, and exact time-origin
translation, shadow mode, five semantic fault classes, and actual bridge loss,
simulator hang, simulator exit, two actual world resets, epoch/bridge renewal, and
stale/session/embodiment isolation are proven on one image. Source-read-only and
no-cache builds, installed module parity, strict host packaging, Round 624/628/629
audits, and 393/393 regression seal Gate 10. Completion is 92.37%; physical authority
remains false.

# Round 631 active: body-conditioned physics-reasoning core

- `docs/rounds/631_body_conditioned_physics_reasoning_core_plan.md`
- `docs/rounds/631_body_conditioned_physics_reasoning_core_progress.md`
- `specs/round631_body_conditioned_physics_reasoning_core.json`
- `src/body_conditioned_physics_core.py`
- `experiments/631_body_conditioned_tensor_contract_harness.py`
- `data/round-631-body-conditioned-tensor-contract-evidence.json`
- `experiments/631_sequence_identity_isolation_harness.py`
- `data/round-631-sequence-identity-isolation-evidence.json`
- `src/body_conditioned_physics_graph.py`
- `experiments/631_graph_mask_permutation_harness.py`
- `data/round-631-graph-mask-permutation-evidence.json`
- `experiments/631_physics_conditioned_transition_harness.py`
- `data/round-631-physics-conditioned-transition-evidence.json`
- `experiments/631_event_uncertainty_heads_harness.py`
- `data/round-631-event-uncertainty-heads-evidence.json`
- `experiments/631_counterfactual_rollout_harness.py`
- `data/round-631-counterfactual-rollout-evidence.json`
- `experiments/631_embodied_action_scoring_harness.py`
- `data/round-631-embodied-action-scoring-evidence.json`
- `experiments/631_scientific_reduction_frame_harness.py`
- `data/round-631-scientific-reduction-frame-evidence.json`
- `examples/round631_body_conditioned_training/job.json`
- `src/body_conditioned_training_binding.py`
- `bind_body_conditioned_training.py`
- `packages/round-631-body-conditioned-pytorch-binding/`
- `experiments/631_no_code_pytorch_binding_harness.py`
- `data/round-631-no-code-pytorch-binding-evidence.json`
- `specs/round631_gate10_packaging_regression_contract.json`
- `experiments/631_packaging_regression_seal_harness.py`
- `data/round-631-packaging-regression-seal-evidence.json`
- `data/round-631-full-regression.junit.xml`
- `data/round-631-body-conditioned-physics-reasoning-core-progress.json`

All ten gates seal one variable-body representation spanning typed body,
relation, joint, contact, goal, action, mask, unit, frame, and lineage state, plus
strict temporal identity/replay isolation, permutation/mask-safe graph computation,
an exact analytic-plus-bounded-learned transition, explicit uncertainty/events,
eight-by-eight causal branching, receipt-only action scoring, exact analytic reductions,
and learned proper-frame equivariance. A configuration-only real-PyTorch binding adds
finite forward/backward shape verification and deterministic initialized SafeTensors.
No rows are trained and no optimizer step occurs. Five source/install files and
execution outputs match, strict checks pass, and the full suite passes 393/393.
Completion through Round 631 is 92.70%; physical authority remains false.

# Round 632 active: portable graph dataset and held-out evaluation

- `docs/rounds/632_portable_graph_dataset_evaluation_plan.md`
- `docs/rounds/632_portable_graph_dataset_evaluation_progress.md`
- `specs/round632_portable_graph_dataset_evaluation.json`
- `src/body_conditioned_dataset.py`
- `experiments/632_transition_record_contract_harness.py`
- `data/round-632-transition-record-contract-evidence.json`
- `src/body_conditioned_company_mapping.py`
- `compile_body_conditioned_mapping.py`
- `examples/round632_company_mapping/arm.json`
- `examples/round632_company_mapping/mobile_manipulator.json`
- `packages/round-632-arm-company-mapping/`
- `packages/round-632-mobile-company-mapping/`
- `experiments/632_company_mapping_harness.py`
- `data/round-632-company-mapping-evidence.json`
- `src/body_conditioned_dataset_package.py`
- `package_body_conditioned_dataset.py`
- `examples/round632_graph_dataset/arm_records.jsonl`
- `packages/round-632-arm-graph-dataset/`
- `experiments/materialize_round632_example_dataset.py`
- `experiments/632_portable_jsonl_ingestion_harness.py`
- `data/round-632-portable-jsonl-ingestion-evidence.json`
- `src/body_conditioned_split_audit.py`
- `experiments/materialize_round632_sequential_dataset.py`
- `examples/round632_graph_dataset/arm_sequential_records.jsonl`
- `packages/round-632-arm-sequential-graph-dataset/`
- `experiments/632_causal_split_continuity_harness.py`
- `data/round-632-causal-split-continuity-evidence.json`
- `src/body_conditioned_target_materialization.py`
- `materialize_body_conditioned_targets.py`
- `packages/round-632-arm-graph-targets/`
- `experiments/632_analytic_target_materialization_harness.py`
- `data/round-632-analytic-target-materialization-evidence.json`
- `src/body_conditioned_batch_collation.py`
- `collate_body_conditioned_batches.py`
- `packages/round-632-arm-graph-batches/`
- `experiments/632_graph_batch_collation_harness.py`
- `data/round-632-graph-batch-collation-evidence.json`
- `examples/round632_graph_dataset/loss.json`
- `src/body_conditioned_supervised_loss.py`
- `experiments/632_zero_step_loss_conformance_harness.py`
- `data/round-632-zero-step-loss-conformance-evidence.json`
- `src/body_conditioned_heldout_evaluation.py`
- `experiments/materialize_round632_heldout_evaluation.py`
- `packages/round-632-heldout-evaluation/`
- `experiments/632_heldout_evaluation_boundary_harness.py`
- `data/round-632-heldout-evaluation-boundary-evidence.json`
- `src/body_conditioned_onboarding.py`
- `prepare_body_conditioned_onboarding.py`
- `examples/round632_onboarding/arm.json`
- `docs/rounds/632_no_code_onboarding.md`
- `packages/round-632-arm-onboarding/`
- `experiments/632_no_code_onboarding_harness.py`
- `data/round-632-no-code-onboarding-evidence.json`
- `specs/round632_gate10_packaging_regression_contract.json`
- `experiments/632_packaging_regression_seal_harness.py`
- `data/round-632-packaging-regression-seal-evidence.json`
- `data/round-632-full-regression.junit.xml`
- `data/round-632-portable-graph-dataset-evaluation-progress.json`

Gates 1–9 pass 133/133 focused checks for transitions, mappings, ingestion, continuity,
targets, isolated batches, zero-step loss conformance, and target-hidden held-out
evaluation plus no-code onboarding. Gate 10 seals installed/source parity, installed
CLI execution, strict builds, predecessor preservation, and 393/393 regression;
overall completion reaches 92.72%, actual
training stays 2%, and physical authority remains false.

# Round 633 sealed: body-conditioned training execution protocol

- `docs/rounds/633_body_conditioned_training_execution_plan.md`
- `docs/rounds/633_body_conditioned_training_execution_progress.md`
- `specs/round633_body_conditioned_training_execution.json`
- `data/round-633-body-conditioned-training-execution-progress.json`
- `src/body_conditioned_training_recipe.py`
- `compile_body_conditioned_training_recipe.py`
- `examples/round633_training_execution/recipe.json`
- `packages/round-633-body-conditioned-training-recipe/`
- `experiments/633_training_recipe_harness.py`
- `data/round-633-training-recipe-evidence.json`
- `src/body_conditioned_execution_bundle.py`
- `build_body_conditioned_execution_bundle.py`
- `packages/round-633-body-conditioned-execution-bundle/`
- `experiments/633_execution_bundle_harness.py`
- `data/round-633-execution-bundle-evidence.json`
- `src/body_conditioned_train_normalization.py`
- `build_body_conditioned_train_normalization.py`
- `packages/round-633-body-conditioned-train-normalization/`
- `experiments/633_train_only_normalization_harness.py`
- `data/round-633-train-only-normalization-evidence.json`
- `src/body_conditioned_deterministic_sampler.py`
- `build_body_conditioned_sampler_plan.py`
- `packages/round-633-body-conditioned-sampler-plan/`
- `experiments/633_deterministic_sampler_harness.py`
- `data/round-633-deterministic-sampler-evidence.json`
- `src/body_conditioned_optimizer_state.py`
- `build_body_conditioned_optimizer_state.py`
- `packages/round-633-body-conditioned-optimizer-state/`
- `experiments/633_optimizer_scheduler_state_harness.py`
- `data/round-633-optimizer-scheduler-state-evidence.json`
- `src/body_conditioned_resume_checkpoint.py`
- `build_body_conditioned_resume_checkpoint.py`
- `packages/round-633-body-conditioned-initial-checkpoint/`
- `experiments/633_atomic_resume_checkpoint_harness.py`
- `data/round-633-atomic-resume-checkpoint-evidence.json`
- `src/body_conditioned_validation_selection.py`
- `build_body_conditioned_validation_selection.py`
- `packages/round-633-body-conditioned-validation-selection/`
- `experiments/633_validation_selection_boundary_harness.py`
- `data/round-633-validation-selection-boundary-evidence.json`
- `src/body_conditioned_evaluation_lifecycle.py`
- `build_body_conditioned_evaluation_lifecycle.py`
- `packages/round-633-body-conditioned-evaluation-lifecycle/`
- `experiments/633_calibration_final_test_lifecycle_harness.py`
- `data/round-633-calibration-final-test-lifecycle-evidence.json`
- `src/body_conditioned_export_preparation.py`
- `build_body_conditioned_export_preparation.py`
- `packages/round-633-body-conditioned-export-fixture/`
- `experiments/633_export_preparation_harness.py`
- `data/round-633-export-preparation-evidence.json`
- `specs/round633_gate10_packaging_regression_contract.json`
- `experiments/633_packaging_regression_seal_harness.py`
- `data/round-633-packaging-regression-seal-evidence.json`
- `data/round-633-full-regression.junit.xml`

All ten gates seal. Gates 1–9 pass 136/136 focused checks. The frozen recipe, train-only worker bundle,
physics-aware normalization, and exact-restart receipt sampler bind Round 631 model
artifacts and Round 632 graph data without copying held-out targets or executing
user-data training. Explicit zero-state optimizer/scheduler tensors and an atomic,
lineage-bound initial resume checkpoint and leak-free validation-selection fixture now
pass as well. Ordered calibration and single-use final-test fixtures now pass without
changing weights or configuration. A signed, initialized-only, non-deployable export
fixture now passes as well. Gate 10 replays all focused evidence, proves 14 installed
module and nine CLI parity, strict builds, the exact Round 632 predecessor, and 393/393
complete regression. Overall completion remains 92.72%; actual training remains 2%.

# Round 634 active: structured environment reasoning bridge

- `docs/rounds/634_structured_environment_reasoning_bridge_plan.md`
- `docs/rounds/634_structured_environment_reasoning_bridge_progress.md`
- `specs/round634_structured_environment_reasoning_bridge.json`
- `data/round-634-structured-environment-reasoning-bridge-progress.json`
- `src/body_conditioned_observation_ingress.py`
- `materialize_round634_observation_envelopes.py`
- `packages/round-634-structured-observation-envelopes/`
- `experiments/634_structured_observation_envelope_harness.py`
- `data/round-634-structured-observation-envelope-evidence.json`
- `src/body_conditioned_observation_canonicalization.py`
- `materialize_round634_canonical_observations.py`
- `packages/round-634-canonical-observations/`
- `experiments/634_frame_unit_clock_canonicalization_harness.py`
- `data/round-634-frame-unit-clock-canonicalization-evidence.json`
- `src/body_conditioned_entity_association.py`
- `materialize_round634_entity_associations.py`
- `packages/round-634-entity-associations/`
- `experiments/634_entity_association_missingness_harness.py`
- `data/round-634-entity-association-missingness-evidence.json`
- `src/body_conditioned_occlusion_state.py`
- `materialize_round634_occlusion_states.py`
- `packages/round-634-occlusion-state/`
- `experiments/634_uncertainty_occlusion_state_harness.py`
- `data/round-634-uncertainty-occlusion-state-evidence.json`
- `src/body_conditioned_environment_memory.py`
- `materialize_round634_environment_memory.py`
- `packages/round-634-environment-memory/`
- `experiments/634_persistent_state_reconciliation_harness.py`
- `data/round-634-persistent-state-reconciliation-evidence.json`
- `examples/round634_graph_adapter/adapter.json`
- `src/body_conditioned_environment_graph_adapter.py`
- `build_body_conditioned_environment_graph.py`
- `packages/round-634-body-conditioned-environment-graph/`
- `experiments/634_body_conditioned_graph_adapter_harness.py`
- `data/round-634-body-conditioned-graph-adapter-evidence.json`
- `examples/round634_reasoning_inference/inference.json`
- `src/body_conditioned_environment_inference.py`
- `build_body_conditioned_environment_inference.py`
- `packages/round-634-reasoning-core-inference/`
- `experiments/634_reasoning_core_inference_harness.py`
- `data/round-634-reasoning-core-inference-evidence.json`
- `examples/round634_counterfactual_action/request.json`
- `src/body_conditioned_counterfactual_action_interface.py`
- `build_body_conditioned_counterfactual_actions.py`
- `packages/round-634-counterfactual-action-proposals/`
- `experiments/634_counterfactual_action_interface_harness.py`
- `data/round-634-counterfactual-action-interface-evidence.json`
- `materialize_round634_company_integration_fixtures.py`
- `examples/round634_company_integration/`
- `src/body_conditioned_company_environment_integration.py`
- `integrate_body_conditioned_company.py`
- `packages/round-634-company-environment-integration/`
- `experiments/634_no_code_company_integration_harness.py`
- `data/round-634-no-code-company-integration-evidence.json`
- `specs/round634_gate10_packaging_regression_contract.json`
- `experiments/634_packaging_regression_seal_harness.py`
- `data/round-634-packaging-regression-seal-evidence.json`
- `data/round-634-full-regression.junit.xml`

All ten gates seal. Gates 1–9 pass 156/156 checks over four provider classes and two embodiments. The
canonical structured envelope binds environment identity, time, frames, SI units,
source receipts, typed state, uncertainty, and missingness while excluding raw media,
inference, training, and execution authority. Nontrivial rigid-frame, unit, clock,
quaternion, contact, goal, and covariance conversion also pass. Evidence-bound stable
identity association separates observed, occluded, unknown, and deleted state without
inventing missing poses. Conservative occlusion estimates carry bounded motion sets,
growing covariance, and decaying confidence. Atomic compare-and-swap persistent memory
reconciles estimates and reacquisition under a hash-chained journal. The exact Round
631 graph tensor, uncertainty, provenance, and analytic-proposal adapter now passes.
The exact initialized reasoning core executes finite nonvisual inference with analytic
reduction, permutation equivariance, uncertainty abstention, and a strict untrained,
non-decision, non-authority boundary. Eight typed candidate actions now create 64
receipt-bound recurrent branch steps and receipt-only scoring without returning or
dispatching actuator values. One configuration-only runner now binds four distinct
external fields, identities, capability receipts, units, frames, clocks, and action
channels into the same environment-to-inference path without source edits. Gate 10
replays every focused identity, proves 13 installed-module and ten installed-CLI parity,
installed functional behavior, strict builds, the sealed Round 633 predecessor, and
393/393 complete regression. Overall completion reaches 93.90%; training remains 2%.

# Round 635 active: independent safety decision boundary

- `docs/rounds/635_independent_safety_decision_boundary_plan.md`
- `docs/rounds/635_independent_safety_decision_boundary_progress.md`
- `specs/round635_independent_safety_decision_boundary.json`
- `data/round-635-independent-safety-decision-boundary-progress.json`
- `src/body_conditioned_independent_safety_intake.py`
- `build_body_conditioned_independent_safety_intake.py`
- `packages/round-635-independent-safety-intake/`
- `experiments/635_independent_proposal_intake_harness.py`
- `data/round-635-independent-proposal-intake-evidence.json`
- `examples/round635_safety_action_registry/registry-source.json`
- `examples/round635_safety_action_registry/trust.json`
- `src/body_conditioned_trusted_action_registry.py`
- `build_body_conditioned_trusted_action_registry.py`
- `build_body_conditioned_action_resolution.py`
- `packages/round-635-trusted-action-registry/`
- `packages/round-635-independent-action-resolution/`
- `experiments/635_trusted_action_registry_harness.py`
- `data/round-635-trusted-action-registry-evidence.json`
- `examples/round635_safety_revalidation/policy.json`
- `src/body_conditioned_safety_state_revalidation.py`
- `build_body_conditioned_safety_state_revalidation.py`
- `packages/round-635-safety-state-revalidation/`
- `experiments/635_fresh_state_revalidation_harness.py`
- `data/round-635-fresh-state-revalidation-evidence.json`
- `examples/round635_safety_eligibility/policy.json`
- `examples/round635_safety_eligibility/evidence.json`
- `src/body_conditioned_support_uncertainty_eligibility.py`
- `build_body_conditioned_support_uncertainty_eligibility.py`
- `packages/round-635-support-uncertainty-eligibility/`
- `experiments/635_support_uncertainty_eligibility_harness.py`
- `data/round-635-support-uncertainty-eligibility-evidence.json`
- `examples/round635_physical_constraints/policy.json`
- `examples/round635_physical_constraints/evidence.json`
- `src/body_conditioned_physical_constraint_evidence.py`
- `build_body_conditioned_physical_constraint_evidence.py`
- `packages/round-635-physical-constraint-evidence/`
- `experiments/635_physical_constraint_evidence_harness.py`
- `data/round-635-physical-constraint-evidence.json`
- `examples/round635_supervisor/policy.json`
- `examples/round635_supervisor/signals.json`
- `src/body_conditioned_independent_supervisor.py`
- `build_body_conditioned_independent_supervisor.py`
- `packages/round-635-independent-supervisor-verdict/`
- `experiments/635_independent_supervisor_harness.py`
- `data/round-635-independent-supervisor-evidence.json`
- `examples/round635_safe_response/policy.json`
- `src/body_conditioned_safe_stop_hold.py`
- `build_body_conditioned_safe_stop_hold.py`
- `packages/round-635-safe-stop-hold-analysis/`
- `experiments/635_safe_stop_hold_harness.py`
- `data/round-635-safe-stop-hold-evidence.json`
- `examples/round635_fault_matrix/matrix.json`
- `src/body_conditioned_embodiment_fault_matrix.py`
- `build_body_conditioned_embodiment_fault_matrix.py`
- `packages/round-635-embodiment-fault-matrix/`
- `experiments/635_embodiment_fault_matrix_harness.py`
- `data/round-635-embodiment-fault-matrix-evidence.json`
- `examples/round635_company_safety/integration.json`
- `src/body_conditioned_company_safety_integration.py`
- `build_body_conditioned_company_safety_integration.py`
- `packages/round-635-company-safety-integration/`
- `experiments/635_no_code_company_safety_integration_harness.py`
- `data/round-635-no-code-company-safety-integration-evidence.json`
- `specs/round635_gate10_packaging_regression_contract.json`
- `experiments/635_packaging_regression_seal_harness.py`
- `data/round-635-packaging-regression-seal-evidence.json`
- `data/round-635-full-regression.junit.xml`

All ten gates seal. Gates 1–9 pass 143/143 checks. Receipt-only proposals bind complete Round 634 lineage
under a model-external owner, and initialized/untrained status forces mandatory
abstention before action materialization. A signed external registry independently
resolves the exact action receipt while preserving that abstention. Atomic fresh-state
revalidation binds the proposal receipt to the exact current persistent-memory head and
fails closed on stale, future, advanced, rollback, cross-session, changed-uncertainty,
policy, status, and package attacks. Independent lifecycle, support, epistemic,
aleatoric, and constraint-risk gates then classify the honest initialized checkpoint
as ineligible without giving model scores authority. Seven independent physical
constraint records preserve missing and contradictory evidence as unresolved, never
safe by default. A model-external supervisor orders veto, protective stop, and
emergency-stop outcomes with latch/reset semantics and no model override. Typed refusal
results expose hazards and resume conditions while excluding actuator payloads and
command passthrough. Arm and mobile-manipulator fixtures cover twenty receipted nominal
and fault cases without claiming hardware injection. One configuration-only company
bundle embeds twelve policies, providers, trust artifacts, and embodiment mappings
without source edits. Gate 10 verifies eleven installed modules, ten installed CLIs,
source/install functional equivalence, strict builds, the exact Round 634 predecessor,
and 393/393 regression. Overall completion reaches 94.40%; training remains 2%.

# Round 636 sealed: external training and hardware evidence qualification

- `docs/rounds/636_external_training_hardware_evidence_qualification_plan.md`
- `docs/rounds/636_external_training_hardware_evidence_qualification_progress.md`
- `specs/round636_external_training_hardware_evidence_qualification.json`
- `data/round-636-external-training-hardware-evidence-qualification-progress.json`
- `examples/round636_external_submission/submission-source.json`
- `examples/round636_external_submission/trust.json`
- `src/body_conditioned_external_evidence_intake.py`
- `build_body_conditioned_external_evidence_intake.py`
- `packages/round-636-external-evidence-submission/`
- `experiments/636_external_submission_intake_harness.py`
- `data/round-636-external-submission-intake-evidence.json`
- `src/body_conditioned_external_checkpoint_lineage.py`
- `build_body_conditioned_external_checkpoint_lineage.py`
- `packages/round-636-external-checkpoint-qualification/`
- `experiments/636_external_checkpoint_lineage_harness.py`
- `data/round-636-external-checkpoint-lineage-evidence.json`
- `examples/round636_role_isolation/manifest.json`
- `src/body_conditioned_external_role_isolation.py`
- `build_body_conditioned_external_role_isolation.py`
- `packages/round-636-external-role-isolation/`
- `experiments/636_external_role_isolation_harness.py`
- `data/round-636-external-role-isolation-evidence.json`
- `examples/round636_heldout_dynamics/manifest.json`
- `src/body_conditioned_external_heldout_dynamics.py`
- `build_body_conditioned_external_heldout_dynamics.py`
- `packages/round-636-external-heldout-dynamics/`
- `experiments/636_external_heldout_dynamics_harness.py`
- `data/round-636-external-heldout-dynamics-evidence.json`
- `examples/round636_calibration_support/manifest.json`
- `src/body_conditioned_external_calibration_support.py`
- `build_body_conditioned_external_calibration_support.py`
- `packages/round-636-external-calibration-support/`
- `experiments/636_external_calibration_support_harness.py`
- `data/round-636-external-calibration-support-evidence.json`
- `examples/round636_paired_traces/manifest.json`
- `src/body_conditioned_external_paired_traces.py`
- `build_body_conditioned_external_paired_traces.py`
- `packages/round-636-external-paired-traces/`
- `experiments/636_external_paired_traces_harness.py`
- `data/round-636-external-paired-trace-evidence.json`
- `examples/round636_stop_braking/manifest.json`
- `src/body_conditioned_external_stop_braking.py`
- `build_body_conditioned_external_stop_braking.py`
- `packages/round-636-external-stop-braking/`
- `experiments/636_external_stop_braking_harness.py`
- `data/round-636-external-stop-braking-evidence.json`
- `examples/round636_qualification_verdict/policy.json`
- `src/body_conditioned_external_qualification_verdict.py`
- `build_body_conditioned_external_qualification_verdict.py`
- `packages/round-636-external-qualification-verdict/`
- `experiments/636_external_qualification_verdict_harness.py`
- `data/round-636-external-qualification-verdict-evidence.json`
- `examples/round636_company_workflow/workflow.json`
- `src/body_conditioned_external_company_workflow.py`
- `build_body_conditioned_external_company_workflow.py`
- `packages/round-636-external-company-workflow/`
- `experiments/636_external_company_workflow_harness.py`
- `data/round-636-external-company-workflow-evidence.json`
- `specs/round636_gate10_packaging_regression_contract.json`
- `experiments/636_packaging_regression_seal_harness.py`
- `data/round-636-packaging-regression-seal-evidence.json`
- `build-round636-gate10-ninja/data/round-636-full-regression.junit.xml`

Gates 1–9 pass 149/149 checks. The signed initialized fixture binds nine evidence roles
and explicitly reports seven missing artifacts. Full checkpoint/training lineage is
recomputed and honestly classified as initialized-only. A seven-role held-out boundary
then enforces six disjoint identity dimensions, restricted weight/selection authority,
and target hiding while identifying internal fixture roles and missing external roles.
Target-hidden state, event, and constraint metrics are independently recomputed while
counterfactual and long-horizon evidence remains missing. A five-stratum calibration,
support, shift, uncertainty, and constraint-risk contract preserves all absent
measurements for the incomplete lifecycle. An aligned paired-trace evaluator recomputes
sim-to-hardware residuals but currently accepts zero real hardware pairs. An independent
recorder evaluator derives stop/braking and latch/reset evidence but accepts zero
physical trials. A model-external verdict binds all six evidence gates and currently
requests more evidence without deployment or actuation authority. One company JSON now
produces a relocatable, receipt-validated offline submission bundle and exact gap report.
Gate 10 binds and deterministically replays all 149 focused checks, verifies eleven
installed Python files and nine installed CLIs, proves installed workflow parity,
preserves the exact Round 635 predecessor, passes a strict native build, and closes
the complete 393/393 regression. Round 636 therefore seals at 10/10 without a score
increase. No training, hardware, braking, certification, deployment, or execution
claim exists, and the verdict remains `request_more_evidence`.

# Round 637 sealed: independent blind evidence collection

- `docs/rounds/637_independent_blind_evidence_collection_plan.md`
- `docs/rounds/637_independent_blind_evidence_collection_progress.md`
- `specs/round637_independent_blind_evidence_collection.json`
- `data/round-637-independent-blind-evidence-collection-progress.json`
- `examples/round637_blind_challenge/policy.json`
- `src/body_conditioned_evaluator_blind_challenge.py`
- `build_body_conditioned_evaluator_blind_challenge.py`
- `packages/round-637-evaluator-blind-challenge/`
- `experiments/637_evaluator_blind_challenge_harness.py`
- `data/round-637-evaluator-blind-challenge-evidence.json`
- `examples/round637_blind_prediction/predictions.json`
- `src/body_conditioned_blind_prediction_commitment.py`
- `build_body_conditioned_blind_prediction_commitment.py`
- `packages/round-637-blind-prediction-commitment/`
- `experiments/637_blind_prediction_commitment_harness.py`
- `data/round-637-blind-prediction-commitment-evidence.json`
- `examples/round637_target_opening/request.json`
- `src/body_conditioned_controlled_target_opening.py`
- `build_body_conditioned_controlled_target_opening.py`
- `packages/round-637-controlled-target-opening/`
- `experiments/637_controlled_target_opening_harness.py`
- `data/round-637-controlled-target-opening-evidence.json`
- `examples/round637_independent_metrics/policy.json`
- `src/body_conditioned_independent_blind_metrics.py`
- `build_body_conditioned_independent_blind_metrics.py`
- `packages/round-637-independent-blind-metrics/`
- `experiments/637_independent_blind_metrics_harness.py`
- `data/round-637-independent-blind-metrics-evidence.json`
- `examples/round637_calibration_test_lifecycle/policy.json`
- `src/body_conditioned_calibration_test_lifecycle.py`
- `build_body_conditioned_calibration_test_lifecycle.py`
- `packages/round-637-calibration-test-lifecycle/`
- `experiments/637_calibration_test_lifecycle_harness.py`
- `data/round-637-calibration-test-lifecycle-evidence.json`
- `examples/round637_physical_trial_schedule/policy.json`
- `src/body_conditioned_physical_trial_schedule.py`
- `build_body_conditioned_physical_trial_schedule.py`
- `packages/round-637-physical-trial-schedule/`
- `experiments/637_physical_trial_schedule_harness.py`
- `data/round-637-physical-trial-schedule-evidence.json`
- `examples/round637_recorder_provenance/policy.json`
- `src/body_conditioned_recorder_provenance.py`
- `build_body_conditioned_recorder_provenance.py`
- `packages/round-637-recorder-provenance/`
- `experiments/637_recorder_provenance_harness.py`
- `data/round-637-recorder-provenance-evidence.json`
- `examples/round637_independent_verdict/policy.json`
- `src/body_conditioned_independent_evidence_verdict.py`
- `build_body_conditioned_independent_evidence_verdict.py`
- `packages/round-637-independent-evidence-verdict/`
- `experiments/637_independent_evidence_verdict_harness.py`
- `data/round-637-independent-evidence-verdict-evidence.json`
- `examples/round637_collection_workflow/workflow.json`
- `src/body_conditioned_independent_collection_workflow.py`
- `build_body_conditioned_independent_collection_workflow.py`
- `packages/round-637-independent-collection-workflow/`
- `experiments/637_independent_collection_workflow_harness.py`
- `data/round-637-independent-collection-workflow-evidence.json`
- `specs/round637_gate10_packaging_regression_contract.json`
- `experiments/637_packaging_regression_seal_harness.py`
- `data/round-637-packaging-regression-seal-evidence.json`
- `data/round-637-full-regression.junit.xml`

Gate 1 passes 16/16 checks. An evaluator-signed challenge binds the exact Round 636
candidate, complete case selection, input receipts, target commitments, two
embodiments, three regimes, and deadline while issuing no target file or target path.
Gate 2 commits one signed typed finite prediction per issued case before target opening,
binds exact challenge/submission/checkpoint/time lineage, and refuses replacement or
opening authority. Gate 3 opens the complete target set only after the deadline,
verifies every prior commitment, and binds target/input/prediction receipts without
changing the prediction package. Gate 4 independently recomputes state/event/
constraint metrics while preserving missing counterfactual and long-horizon evidence
as `additional_evidence_required`. Gate 5 freezes disjoint calibration/test roles,
allows only preregistered calibration objects, and opens test exactly once without
tuning or mutation. Gate 6 preregisters four simulator/hardware pairs and nine complete
stop/braking categories in a committed random order under independent recorders, with
zero execution artifacts or dispatch. Gate 7 binds future captures to device, clock,
frame, unit, calibration, action/reset, and raw-log receipts while accepting zero real
captures. Gate 8 binds all seven evidence identities and returns
`request_more_evidence`; bounded probes never grant deployment or actuation. Gate 9
compiles one JSON into a self-contained relocatable eight-stage offline bundle and
exact six-gap report without source, network, device, training, or dispatch actions.
Gate 10 replays all 144 focused checks, verifies eleven installed Python files and nine
installed CLIs, proves functional parity and strict builds, preserves exact Round 636
lineage, and passes the complete 402/402 regression. Round 637 seals at 10/10 without a
score increase. The fixtures prove protocol behavior only; no external evaluation,
training, hardware, deployment, or physical-execution claim is added.

# Round 638 sealed: counterfactual and long-horizon benchmark

- `docs/rounds/638_counterfactual_long_horizon_benchmark_plan.md`
- `docs/rounds/638_counterfactual_long_horizon_benchmark_progress.md`
- `specs/round638_counterfactual_long_horizon_benchmark.json`
- `data/round-638-counterfactual-long-horizon-benchmark-progress.json`
- `examples/round638_causal_episode_manifest/manifest.json`
- `src/body_conditioned_causal_episode_manifest.py`
- `build_body_conditioned_causal_episode_manifest.py`
- `packages/round-638-causal-episode-manifest/`
- `experiments/638_causal_episode_manifest_harness.py`
- `data/round-638-causal-episode-manifest-evidence.json`
- `examples/round638_blind_trajectory_commitment/predictions.json`
- `src/body_conditioned_blind_trajectory_commitment.py`
- `build_body_conditioned_blind_trajectory_commitment.py`
- `packages/round-638-blind-trajectory-commitment/`
- `experiments/638_blind_trajectory_commitment_harness.py`
- `data/round-638-blind-trajectory-commitment-evidence.json`
- `examples/round638_trajectory_targets/targets.json`
- `examples/round638_trajectory_opening/request.json`
- `src/body_conditioned_controlled_trajectory_opening.py`
- `build_body_conditioned_controlled_trajectory_opening.py`
- `packages/round-638-controlled-trajectory-opening/`
- `experiments/638_controlled_trajectory_opening_harness.py`
- `data/round-638-controlled-trajectory-opening-evidence.json`
- `examples/round638_counterfactual_metrics/policy.json`
- `src/body_conditioned_counterfactual_effect_metrics.py`
- `build_body_conditioned_counterfactual_effect_metrics.py`
- `packages/round-638-counterfactual-effect-metrics/`
- `experiments/638_counterfactual_effect_metrics_harness.py`
- `data/round-638-counterfactual-effect-metrics-evidence.json`
- `examples/round638_long_horizon_metrics/policy.json`
- `src/body_conditioned_long_horizon_metrics.py`
- `build_body_conditioned_long_horizon_metrics.py`
- `packages/round-638-long-horizon-metrics/`
- `experiments/638_long_horizon_metrics_harness.py`
- `data/round-638-long-horizon-metrics-evidence.json`
- `examples/round638_uncertainty_calibration/policy.json`
- `src/body_conditioned_uncertainty_calibration.py`
- `build_body_conditioned_uncertainty_calibration.py`
- `packages/round-638-uncertainty-calibration/`
- `experiments/638_uncertainty_calibration_harness.py`
- `data/round-638-uncertainty-calibration-evidence.json`
- `examples/round638_physics_consistency/context.json`
- `examples/round638_physics_consistency/policy.json`
- `src/body_conditioned_physics_consistency_metrics.py`
- `build_body_conditioned_physics_consistency_metrics.py`
- `packages/round-638-physics-consistency/`
- `experiments/638_physics_consistency_metrics_harness.py`
- `data/round-638-physics-consistency-metrics-evidence.json`
- `examples/round638_lifecycle_subgroup_verdict/policy.json`
- `src/body_conditioned_lifecycle_subgroup_verdict.py`
- `build_body_conditioned_lifecycle_subgroup_verdict.py`
- `packages/round-638-lifecycle-subgroup-verdict/`
- `experiments/638_lifecycle_subgroup_verdict_harness.py`
- `data/round-638-lifecycle-subgroup-verdict-evidence.json`
- `examples/round638_no_code_workflow/workflow.json`
- `src/body_conditioned_counterfactual_long_horizon_workflow.py`
- `build_body_conditioned_counterfactual_long_horizon_workflow.py`
- `packages/round-638-no-code-workflow/`
- `experiments/638_no_code_workflow_harness.py`
- `data/round-638-no-code-workflow-evidence.json`
- `specs/round638_gate10_packaging_regression_contract.json`
- `experiments/638_packaging_regression_seal_harness.py`
- `data/round-638-packaging-regression-seal-evidence.json`
- `data/round-638-full-regression.junit.xml`

Gate 1 freezes four complete intervention pairs, disjoint causal-group calibration/test
roles, arm/mobile and three-regime coverage, three horizons per case, and 24 hidden
target commitments with zero disclosed target bytes. Pair topology, lineage,
lifecycle, authority, package, determinism, and relocation checks pass 16/16. No
external evaluation, training, hardware, deployment, or execution claim is added.
Gate 2 signs all 24 state/event/uncertainty trajectory points under exact manifest,
case, action, checkpoint, company, run, and time lineage. Completeness, numeric-domain,
target-access, replacement, lineage, package, determinism, and relocation checks pass
16/16. Gate 3 opens all 24 canonical targets only after commitment, verifies their
actual SHA-256 commitments, signs the exact opening, and preserves the prediction
package byte-for-byte. Gates 1–3 pass 48/48 without an external-evaluation or
trained-model claim.
Gate 4 independently recomputes twelve signed paired-intervention effects and reports
weighted kinematic effect error, direction agreement, contact-effect error, and
constraint-effect error under frozen policy semantics. Sixteen checks pass; Gates 1–4
reach 64/64 without promoting fixture metrics to external evidence.
Gate 5 independently recomputes 24 horizon-resolved state/event/constraint rows plus
drift and discounted aggregates. The discounted fixture metric passes, but H8/H1 drift
amplification 5.244 exceeds the frozen 4.0 limit, so the overall horizon verdict stays
false. Sixteen implementation checks pass; Gates 1–5 reach 80/80 without qualification.
Gate 6 resolves coverage, reliability, sharpness, and selective risk across all nine
horizon/regime strata. Coverage and reliability pass, while H8-obstacle sharpness and
H1 selective ordering honestly fail. Sixteen implementation checks pass; Gates 1–6
reach 96/96 without qualifying the fixture.
Gate 7 binds explicit SI timing, mass, inertia, work-budget, and state-limit context,
then recomputes integration, energy, event-state, and limit consistency over sixteen
intervals and 24 points. Fixture thresholds and 16/16 implementation checks pass;
Gates 1–7 reach 112/112 without claiming calibrated hardware physics.
Gate 8 binds all seven exact evidence identities, proves whole causal-group lifecycle
isolation and complete subgroup coverage, and returns `request_model_revision` with
the three measured failures and three missing real-evidence requirements. Sixteen
checks pass; Gates 1–8 reach 128/128 without self-promotion.
Gate 9 compiles one JSON into a deterministic, deeply relocatable offline bundle with
ten inputs, eight stage packages, eight evidence records, nine operations, the exact
revision verdict, and six-gap report. Sixteen checks pass; Gates 1–9 reach 144/144
without source, math, training, network, device, deployment, or execution actions.

# Round 639 sealed: failure-directed model revision

- `docs/rounds/639_failure_directed_model_revision_plan.md`
- `docs/rounds/639_failure_directed_model_revision_progress.md`
- `specs/round639_failure_directed_model_revision.json`
- `data/round-639-failure-directed-model-revision-progress.json`
- `examples/round639_revision_objective/objective.json`
- `src/body_conditioned_failure_directed_revision_objective.py`
- `build_body_conditioned_failure_directed_revision_objective.py`
- `packages/round-639-failure-directed-revision-objective/`
- `experiments/639_failure_directed_revision_objective_harness.py`
- `data/round-639-failure-directed-revision-objective-evidence.json`
- `specs/round639_gate10_packaging_regression_contract.json`
- `experiments/639_packaging_regression_seal_harness.py`
- `data/round-639-packaging-regression-seal-evidence.json`
- `data/round-639-full-regression.junit.xml`

Gate 1 binds Round 638's exact three failures into a differentiable, backend-neutral
revision objective. Sixteen checks pass without training, hardware, or deployment
authority.

Round 639 seals at 10/10 gates. Gates 1–9 pass 144/144 focused checks; Gate 10
replays them, verifies eleven installed modules and nine installed CLIs plus functional
source/install parity, preserves the exact Round 638 seal, and accepts 420/420 complete
regression tests. No training, external improvement, hardware, or deployment claim is
added.

# Round 640 sealed: built-in no-code training backend

- `docs/rounds/640_builtin_no_code_training_backend_plan.md`
- `docs/rounds/640_builtin_no_code_training_backend_progress.md`
- `specs/round640_builtin_no_code_training_backend.json`
- `data/round-640-builtin-no-code-training-backend-progress.json`
- `examples/round640_builtin_architecture/architecture.json`
- `src/builtin_physical_recurrent_architecture.py`
- `build_builtin_physical_recurrent_architecture.py`
- `packages/round-640-builtin-physical-recurrent-architecture/`
- `experiments/640_builtin_architecture_contract_harness.py`
- `data/round-640-builtin-architecture-contract-evidence.json`
- `examples/round640_canonical_tensorizer/tensorizer.json`
- `src/canonical_revision_trajectory_tensorizer.py`
- `build_canonical_revision_trajectory_tensors.py`
- `packages/round-640-canonical-revision-trajectory-tensors/`
- `experiments/640_canonical_trajectory_tensorizer_harness.py`
- `data/round-640-canonical-trajectory-tensorizer-evidence.json`
- `examples/round640_builtin_model/model.json`
- `src/builtin_physical_recurrent_model.py`
- `build_builtin_physical_recurrent_model_report.py`
- `packages/round-640-builtin-physical-recurrent-model-report/`
- `experiments/640_builtin_physical_recurrent_model_harness.py`
- `data/round-640-builtin-physical-recurrent-model-evidence.json`
- `examples/round640_training_engine/engine.json`
- `src/platform_owned_training_engine.py`
- `build_platform_owned_training_engine_report.py`
- `packages/round-640-platform-owned-training-engine/`
- `experiments/640_platform_owned_training_engine_harness.py`
- `data/round-640-platform-owned-training-engine-evidence.json`
- `examples/round640_checkpoint/checkpoint.json`
- `src/platform_owned_initial_checkpoint.py`
- `build_platform_owned_initial_checkpoint.py`
- `packages/round-640-platform-owned-initial-checkpoint/`
- `experiments/640_platform_owned_initial_checkpoint_harness.py`
- `data/round-640-platform-owned-initial-checkpoint-evidence.json`
- `examples/round640_evaluation_lifecycle/lifecycle.json`
- `src/platform_owned_evaluation_lifecycle.py`
- `build_platform_owned_evaluation_lifecycle.py`
- `packages/round-640-platform-owned-evaluation-lifecycle/`
- `experiments/640_platform_owned_evaluation_lifecycle_harness.py`
- `data/round-640-platform-owned-evaluation-lifecycle-evidence.json`
- `examples/round640_compute_portability/compute.json`
- `src/platform_owned_compute_portability.py`
- `build_platform_owned_compute_portability_report.py`
- `packages/round-640-platform-owned-compute-portability/`
- `experiments/640_platform_owned_compute_portability_harness.py`
- `data/round-640-platform-owned-compute-portability-evidence.json`
- `examples/round640_single_command_job/job.json`
- `src/platform_owned_single_command_job.py`
- `build_platform_owned_single_command_job.py`
- `packages/round-640-platform-owned-single-command-job/`
- `experiments/640_platform_owned_single_command_job_harness.py`
- `data/round-640-platform-owned-single-command-job-evidence.json`
- `examples/round640_no_code_acceptance/policy.json`
- `src/independent_no_code_backend_acceptance.py`
- `build_independent_no_code_backend_acceptance.py`
- `packages/round-640-independent-no-code-backend-acceptance/`
- `experiments/640_independent_no_code_backend_acceptance_harness.py`
- `data/round-640-independent-no-code-backend-acceptance-evidence.json`
- `specs/round640_gate10_packaging_regression_contract.json`
- `experiments/640_packaging_regression_seal_harness.py`
- `data/round-640-full-regression.junit.xml`
- `data/round-640-packaging-regression-seal-evidence.json`

Gate 1 compiles a fixed 539,698-parameter recurrent physical-state architecture bound
to the exact Round 639 seal/objective/adapter lineage. Five formerly user-written
callback responsibilities become platform-owned; users need zero callbacks and zero
source edits. Sixteen checks and installed CLI parity pass without training or hardware
authority.
Gate 2 deterministically materializes explicit history/action/target/event/body/pair/mask
tensors with zero user loader code. Sixteen additional checks pass; Gates 1–2 reach
32/32 without training.
Gate 3 implements the exact initialized PyTorch ensemble, analytic proposal plus bounded
residual, uncertainty/event heads, deterministic forward behavior, causal distinction,
event conditioning, and group equivariance. Sixteen checks pass; Gates 1–3 reach 48/48
without backward or training.
Gate 4 implements the seven-term loss, full-model autograd probe, four-objective cyclic
projection, and frozen AdamW/clip/scheduler policy. Sixteen checks pass; Gates 1–4 reach
64/64 with zero optimizer steps or checkpoint writes.
Gate 5 emits a non-executable initialized SafeTensors checkpoint with atomic lineage
and exact model/optimizer/scheduler/sampler/RNG restoration. Sixteen checks pass; Gates
1–5 reach 80/80 without a training checkpoint or consumed row.
Gate 6 compiles four-role isolation, five-key disjointness, blind commitment, and an
eight-event single-use test state machine. Sixteen checks pass; Gates 1–6 reach 96/96
without external evaluation.
Gate 7 verifies exact deterministic CPU outputs and fail-closed device routing while
recording CUDA as available but unverified and unexecuted. Sixteen checks pass; Gates
1–7 reach 112/112 without accelerator allocation or training.
Gate 8 compiles one JSON into seven platform-owned stages with six component hashes,
zero user callbacks/code, and an actionable missing-external-data stop. Sixteen checks
pass; Gates 1–8 reach 128/128 without training.
Gate 9 accepts all ten implementation-level zero-code requirements but refuses the six
missing external full-journey requirements. Sixteen checks pass; Gates 1–9 reach 144/144
without claim escalation.
Gate 10 replays all 144 focused checks, verifies eleven installed Python files and nine
installed CLIs plus source/install functional parity, preserves the exact Round 639
seal, passes a fresh strict build, and accepts the complete 429/429 regression. Round
640 seals with evidence identity
`c5fe2f7109152e5a4e78ea026830fc78674138f448f82eadc7172a3a7b051e2d`.
The no-code implementation is ready for external execution, but no external dataset,
training, accelerator execution, hardware, deployment, or actuation claim is added.

# Round 641 sealed: executable no-code training runner

- `docs/rounds/641_executable_no_code_training_runner_plan.md`
- `docs/rounds/641_executable_no_code_training_runner_progress.md`
- `specs/round641_executable_no_code_training_runner.json`
- `data/round-641-executable-no-code-training-runner-progress.json`
- `examples/round641_execution_authorization/request.json`
- `src/platform_owned_training_execution_authorization.py`
- `build_platform_owned_training_execution_authorization.py`
- `packages/round-641-training-execution-authorization/`
- `experiments/641_training_execution_authorization_harness.py`
- `data/round-641-training-execution-authorization-evidence.json`
- `src/platform_owned_external_dataset_intake.py`
- `build_platform_owned_external_dataset_intake.py`
- `experiments/641_external_dataset_intake_harness.py`
- `data/round-641-external-dataset-intake-evidence.json`
- `src/platform_owned_role_split_streaming_sampler.py`
- `build_platform_owned_role_split_streaming_sampler.py`
- `experiments/641_role_split_streaming_sampler_harness.py`
- `data/round-641-role-split-streaming-sampler-evidence.json`
- `src/platform_owned_bounded_optimizer_step.py`
- `build_platform_owned_bounded_optimizer_step_probe.py`
- `experiments/641_bounded_optimizer_step_harness.py`
- `data/round-641-bounded-optimizer-step-evidence.json`
- `src/platform_owned_post_step_checkpoint.py`
- `experiments/641_post_step_checkpoint_resume_harness.py`
- `data/round-641-post-step-checkpoint-resume-evidence.json`
- `src/platform_owned_validation_selection.py`
- `build_platform_owned_validation_selection.py`
- `experiments/641_validation_selection_harness.py`
- `data/round-641-validation-selection-evidence.json`
- `src/platform_owned_postfreeze_evaluation.py`
- `build_platform_owned_postfreeze_evaluation.py`
- `experiments/641_postfreeze_evaluation_harness.py`
- `data/round-641-postfreeze-evaluation-evidence.json`
- `src/platform_owned_signed_model_export.py`
- `build_platform_owned_signed_model_export.py`
- `packages/round-641-post-step-checkpoint/`
- `packages/round-641-signed-model-export/`
- `experiments/641_signed_model_export_harness.py`
- `data/round-641-signed-model-export-evidence.json`
- `src/independent_executable_runner_acceptance.py`
- `build_independent_executable_runner_acceptance.py`
- `packages/round-641-independent-runner-acceptance/`
- `experiments/641_independent_runner_acceptance_harness.py`
- `data/round-641-independent-runner-acceptance-evidence.json`
- `specs/round641_gate10_packaging_regression_contract.json`
- `experiments/641_packaging_regression_seal_harness.py`
- `data/round-641-packaging-regression-seal-evidence.json`
- `data/round-641-full-regression.junit.xml`

The opening audit identifies one exact product gap: Round 640 compiles a seven-stage
job and writes a runner command, but the named platform-owned executable is absent.
Round 641 freezes ten gates for explicit external authorization, content-bound dataset
intake, deterministic sampling, bounded projected-gradient steps, exact resume,
validation selection, post-freeze calibration/blind test, signed export, independent
acceptance, and final regression. No external training or score is claimed.

Gate 1 binds the exact Round 640 seal, external dataset bytes, bounded training limits,
device, safe output, requester, UTC consent, and exact authorization phrase while
retaining zero network/hardware/deployment/actuation authority. Dataset substitution,
fixture-as-external claims, consent changes, excess steps, traversal, authority
escalation, and package tampering fail closed. Sixteen checks pass with zero optimizer
steps, checkpoint writes, or external evaluation.

Gate 2 validates finite SI-unit paired-intervention trajectories across train,
validation, calibration, and test roles with five-key isolation. Blind-test targets
become commitments in the training-visible intake. Sixteen checks reject leakage,
causal collapse, nonfinite values, unit/content/authorization substitution, and package
tampering. Gates 1–2 pass 32/32; the successful input is a contract probe, not
authentic external evidence.

Gate 3 materializes four exact partitions and samples only complete train causal groups
under deterministic epoch permutations, authorized microbatch/accumulation limits, and
a hash-bound resumable cursor. Interrupted and uninterrupted draws match exactly;
test-target exposure, non-train draws, state/authorization substitution, and tampering
fail closed. Sixteen checks pass, and repeated Gates 1–3 produce identical evidence
bytes after making authorization identities content-addressed rather than path-bound.

Gate 4 runs one disposable contract-probe step through the exact 539,698-parameter
model, seven losses, four protected gradient half-spaces, clipping, first warmup rate,
AdamW mutation, and whole-pair sampler advance. Mutation and optimizer state are real,
but weights are discarded, no checkpoint is written, and authentic external steps
remain zero. Sixteen checks and byte-identical replay pass; Gates 1–4 reach 64/64.

Gate 5 atomically stores model and AdamW tensors plus scheduler, sampler, and RNG state
in non-executable payloads. Interrupted/resumed and uninterrupted two-step paths match
exactly across model, optimizer, sampler, and losses. Rollback, lineage substitution,
tampering, and incomplete payloads fail closed; all checkpoint bytes replay exactly.
Sixteen checks pass; Gates 1–5 reach 80/80 while authentic external counters stay zero.

Gate 6 generalizes the runtime loss beyond two groups, verifies one-group validation
and four-group optimization shapes, and selects only among frozen validation metrics
under exact minimum-delta, patience, and earliest-tie policy. Train/calibration/test
selection, blind target opening, mutable candidates, nonfinite metrics, reordering,
policy substitution, and tampering fail closed. Sixteen checks pass; Gates 1–6 reach
96/96 without authentic external evaluation.

Gate 7 orders checkpoint freeze, calibration-only fitting, calibration freeze, blind
prediction commitment, one-time target opening, and final metrics. Exact commitments,
role coverage, finite values, zero feedback, and immutable selection are enforced;
reordering, leakage, substitution, reuse, and mutation fail closed. Sixteen checks
pass; Gates 1–7 reach 112/112 with no authentic external-evaluation claim.

Gate 8 signs a SafeTensors/JSON-only inference package over the exact checkpoint and
all seven evidence identities. Optimizer, RNG, sampler, executable payloads, deployment
authority, and physical authority are excluded. Ed25519 verification, relocation,
byte replay, and tamper/substitution refusal pass in 16/16 checks. The mandatory status
is `contract_probe_not_deployable`; Gates 1–8 reach 128/128.

Gate 9 independently binds all eight upstream evidence records and accepts eleven
implementation requirements while refusing eight missing external-journey
requirements. Evidence, readiness, verdict, and package escalation fail closed;
relocation and byte replay pass. Sixteen checks pass; Gates 1–9 reach 144/144. The
runner is ready for external execution, but the full journey is not accepted.

Gate 10 revalidates and replays all 144 focused checks, verifies eleven installed
Python files and eight installed CLIs plus functional parity, preserves the exact
Round 640 seal, passes a fresh strict build, and closes all 438/438 registered tests in
1,825.40 seconds. Round 641 seals at 10/10 with evidence identity
`a32c3010ede3c46d08778b0178e5cda59bed6c29cfe4e9126d33da2b1dd85396`.
Overall completion remains 94.40%; actual training remains 2%, and authentic external
training/evaluation, production promotion, hardware, deployment, and physical
validation remain absent.

# Round 642 sealed: single-command training orchestration

- `docs/rounds/642_single_command_training_orchestration_plan.md`
- `docs/rounds/642_single_command_training_orchestration_progress.md`
- `specs/round642_single_command_training_orchestration.json`
- `data/round-642-single-command-training-orchestration-progress.json`
- `examples/round642_training_job/job.json`
- `examples/round642_training_job/authorization-request.json`
- `src/platform_owned_training_job_runner.py`
- `run_platform_owned_training_job.py`
- `packages/round-642-training-job-preflight/`
- `experiments/642_single_command_job_preflight_harness.py`
- `data/round-642-single-command-job-preflight-evidence.json`
- `src/platform_owned_transactional_orchestrator.py`
- `packages/round-642-transactional-stage-orchestration/`
- `experiments/642_transactional_stage_orchestration_harness.py`
- `data/round-642-transactional-stage-orchestration-evidence.json`
- `src/platform_owned_multistep_training_loop.py`
- `packages/round-642-bounded-multistep-optimizer-loop/`
- `experiments/642_bounded_multistep_optimizer_loop_harness.py`
- `data/round-642-bounded-multistep-optimizer-loop-evidence.json`
- `src/platform_owned_job_checkpoint_resume.py`
- `packages/round-642-periodic-checkpoint-exact-resume/`
- `experiments/642_periodic_checkpoint_exact_resume_harness.py`
- `data/round-642-periodic-checkpoint-exact-resume-evidence.json`
- `src/platform_owned_scheduled_validation.py`
- `packages/round-642-scheduled-validation-early-stop/`
- `experiments/642_scheduled_validation_early_stop_harness.py`
- `data/round-642-scheduled-validation-early-stop-evidence.json`
- `src/platform_owned_frozen_blind_evaluation.py`
- `packages/round-642-frozen-calibration-blind-test/`
- `experiments/642_frozen_calibration_blind_test_harness.py`
- `data/round-642-frozen-calibration-blind-test-evidence.json`
- `src/platform_owned_orchestrated_signed_export.py`
- `packages/round-642-signed-export-terminal-status/`
- `experiments/642_signed_export_terminal_status_harness.py`
- `data/round-642-signed-export-terminal-status-evidence.json`
- `src/platform_owned_fault_recovery_audit.py`
- `packages/round-642-fault-recovery-audit-idempotence/`
- `experiments/642_fault_recovery_audit_idempotence_harness.py`
- `data/round-642-fault-recovery-audit-idempotence-evidence.json`
- `src/independent_round642_journey_acceptance.py`
- `packages/round-642-independent-clean-installed-journey/`
- `experiments/642_independent_clean_installed_journey_harness.py`
- `data/round-642-independent-clean-installed-journey-evidence.json`
- `specs/round642_gate10_packaging_regression_contract.json`
- `experiments/642_packaging_regression_seal_harness.py`
- `data/round-642-packaging-regression-seal-evidence.json`
- `build-round642-gate10-ninja/round642-complete-regression-junit.xml`

A post-seal source/install audit finds that Round 641's eight component CLIs are real
and sealed, but the `run_platform_owned_training_job.py` named by Round 640's
`RUN.txt` is absent. Round 642 freezes the missing one-command job contract,
transactional lifecycle, bounded multistep loop, whole-job checkpoint/resume,
validation and blind-test scheduling, signed terminal export, crash recovery,
independent installed-tree journey, and final regression. The opening audit passes no
gate and awards no score.

Gate 1 installs the exact named command and a self-contained strict job bundle. The
default invocation atomically reports three actionable blockers with zero execution; a
content-bound authorized probe reaches ready status but remains preflight-only. Path,
stage, lineage, runner, authority, relocation, and tamper checks pass 16/16, including
registered test #439 and a direct installed-tree invocation. Evidence identity:
`dbcc4c6ef1b6d5e9c69a49f9ab4644bda7dc4e929ae2c827772fa5d9b5dc8661`.

Gate 2 executes real authorization and intake packages and commits them through an
atomic two-event hash chain. Exact replay and deep relocation preserve the journal;
skip/reorder/repeat, chain, receipt, nested artifact, dataset, and job attacks fail
closed after outer-manifest recomputation. Gates 1–2 pass 32/32 focused checks and
tests #439–440 pass 2/2. Gate 2 evidence identity:
`6ce871a17930efb7969710686ede7f4aeff81476b3cbf43db6d0493601eb5e2d`.

Gate 3 performs two projected AdamW steps with two-way accumulation across four exact
whole-train-group microbatches. Parameter/sampler chains, scheduling, protected
half-spaces, clipping, complete SafeTensors state, classification accounting,
deterministic relocation, and recomputed-manifest tamper refusal pass 16/16. Gates
1–3 pass 48/48 and tests #439–441 pass 3/3. Evidence identity:
`9673d33888db8c115e688b62f9196668f0320508a9ca0650f60aa941df21b94d`.

Gate 4 commits model/AdamW SafeTensors plus sampler, scheduler, RNG, and lineage after
every optimizer step. A durable recovery sidecar and the same command's
`--resume-checkpoint` path reproduce the uninterrupted final model, optimizer, sampler,
steps, and checkpoint chain exactly. Rollback, path, payload, and lineage attacks fail
closed in 16/16 checks. Gates 1–4 pass 64/64 and tests #439–442 pass 4/4. Evidence:
`3f58b6557aa95817330954f1e514b932436f7e8e591db7f7866044f25c3a30e9`.

Gate 5 evaluates the initialized model and both periodic checkpoints with the real
seven-term objective over validation-only causal groups, then applies the frozen
minimum-delta/patience/tie policy. Checkpoint 2 is selected; early stopping remains
false because the measured loss improves. Selection commits an immutable SafeTensors
payload without train/calibration/test metric reads or blind-target opening. Re-signed
metric, role, policy, and authority attacks plus payload substitution fail closed.
Gates 1–5 pass 80/80 and tests #439–443 pass 5/5. Evidence:
`8425d0d22c1b7e2d58ff192c377e6fb3941a884025de07866ac3a86672127281`.

Gate 6 performs selected-weight calibration, target-hidden test inference, immutable
prediction commitment, one verified target opening, and final state/event/coverage
metrics without model updates or feedback. Fully re-signed prediction, calibration,
opening, reuse, and authority attacks plus selected-model substitution fail closed.
Gates 1–6 pass 96/96 and tests #439–444 pass 6/6. Evidence:
`1d6cd7c8b099cae231a46b6f61113eff8daa24d8531ae4a79cf4daedd9e5139a`.

Gate 7 packages the exact selected SafeTensors bytes plus inference-only JSON,
cryptographically binds twelve transaction identities, verifies a development
Ed25519 signature, excludes training/executable state, and ends the run as
`completed_contract_probe_not_deployable`. Fully re-signed readiness, evidence, and
terminal-authority attacks fail closed. Gates 1–7 pass 112/112 and tests #439–445
pass 7/7. Evidence:
`64d796dedeae374ed945b5e8f20c46f740c9c94911390383a378ab56533e7a12`.

Gate 8 adds recoverable sibling-swap publication, unchanged same-result replay,
precommit and post-checkpoint failure injection, exact checkpoint resume, and an
independent audit receipt over eight events, ten artifacts, and two checkpoints.
Three controlled failures publish no partial output; fully re-signed audit and journal
attacks fail closed. Gates 1–8 pass 128/128 and tests #439–446 pass 8/8. Evidence:
`49c7717a58fbbac0968e010ab38aa170e2d842ca2eb785b7fbffd2abc0b41226`.

Gate 9 installs into a fresh prefix and executes the installed command from a clean
workspace containing only three JSON inputs, zero user source, and no caller
`PYTHONPATH`. An independent verifier accepts thirteen implementation requirements
while refusing all seven absent authentic external/product evidence requirements.
Gates 1–9 pass 144/144 and tests #439–447 pass 9/9. Evidence:
`8ba09daecb18df4615e707532207f9cd986062d2fbf3c22f9c82bed343d90512`.

Gate 10 replays all 144 focused checks, verifies eleven installed Python files, one
installed named CLI, three installed runtime configurations, exact source/install
functional parity, strict Python/native builds, and exact Round 641 seal continuity.
The fresh Release regression passes 447/447 in 625.51 seconds. Seal identity:
`bc25facffcfafc24d692b9c6472298c40bdfce9e151e7d73da2e9f271d365310`.
Round 642 is sealed at 10/10. Overall completion remains 94.40% and actual training
remains 2%; authentic external training/evaluation, calibrated hardware validation,
deployment, and actuation evidence remain absent.

# Round 643 sealed: external training campaign handoff

- `docs/rounds/643_external_campaign_handoff_plan.md`
- `docs/rounds/643_external_campaign_handoff_progress.md`
- `specs/round643_external_campaign_handoff.json`
- `examples/round643_external_campaign/campaign.json`
- `src/external_training_campaign_readiness.py`
- `prepare_external_training_campaign.py`
- `experiments/643_external_campaign_readiness_harness.py`
- `data/round-643-external-campaign-readiness-evidence.json`
- `examples/round643_external_campaign/dataset-qualification.json`
- `src/external_dataset_semantic_qualification.py`
- `qualify_external_training_dataset.py`
- `experiments/643_external_dataset_semantic_qualification_harness.py`
- `data/round-643-external-dataset-semantic-qualification-evidence.json`
- `examples/round643_external_campaign/compute-envelope.json`
- `src/external_compute_execution_envelope.py`
- `build_external_compute_envelope.py`
- `experiments/643_external_compute_execution_envelope_harness.py`
- `data/round-643-external-compute-execution-envelope-evidence.json`
- `examples/round643_external_campaign/blind-reservation.json`
- `examples/round643_external_campaign/blind-reservation-signature.json`
- `src/external_blind_evaluation_reservation.py`
- `build_external_blind_reservation.py`
- `experiments/643_external_blind_evaluation_reservation_harness.py`
- `data/round-643-external-blind-evaluation-reservation-evidence.json`
- `examples/round643_external_campaign/execution-authorization.json`
- `examples/round643_external_campaign/execution-authorization-signature.json`
- `src/external_signed_execution_authorization.py`
- `build_external_execution_authorization.py`
- `experiments/643_external_signed_execution_authorization_harness.py`
- `data/round-643-external-signed-execution-authorization-evidence.json`
- `examples/round643_external_campaign/external-run-receipt.json`
- `examples/round643_external_campaign/external-run-signature.json`
- `src/external_run_checkpoint_intake.py`
- `intake_external_training_run.py`
- `experiments/643_external_run_checkpoint_intake_harness.py`
- `data/round-643-external-run-checkpoint-intake-evidence.json`
- `examples/round643_external_campaign/independent-evaluation-request.json`
- `examples/round643_external_campaign/independent-evaluation-request-signature.json`
- `src/external_independent_evaluation_request.py`
- `build_external_independent_evaluation_request.py`
- `experiments/643_external_independent_evaluation_request_harness.py`
- `data/round-643-external-independent-evaluation-request-evidence.json`
- `examples/round643_external_campaign/simulator-hardware-evidence-request.json`
- `examples/round643_external_campaign/simulator-hardware-evidence-request-signature.json`
- `src/external_simulator_hardware_evidence_request.py`
- `build_external_simulator_hardware_evidence_request.py`
- `experiments/643_external_simulator_hardware_evidence_request_harness.py`
- `data/round-643-external-simulator-hardware-evidence-request-evidence.json`
- `examples/round643_external_campaign/zero-code-acceptance-journey.json`
- `src/external_zero_code_campaign_acceptance.py`
- `build_external_zero_code_campaign_acceptance.py`
- `experiments/643_external_zero_code_campaign_acceptance_harness.py`
- `data/round-643-external-zero-code-campaign-acceptance-evidence.json`
- `specs/round643_gate10_packaging_regression_contract.json`
- `experiments/643_packaging_regression_seal_harness.py`
- `data/round-643-complete-regression-junit.xml`
- `data/round-643-packaging-regression-seal-evidence.json`
- `data/round-643-external-campaign-handoff-progress.json`

Gate 1 turns the first real external execution boundary into one strict declaration
and deterministic readiness receipt. It binds the Round 642 seal, dataset bytes,
external and independent owners, compute limits, consent, and zero physical authority.
The default template blocks; a structurally complete declaration is only
`handoff_ready_unverified`. Sixteen checks and registered test #448 pass without
training or evidence promotion. Evidence identity:
`e600d386d38594b0c02a0efa9024bec09b1d51affa33caddbf14c75a8ea8860a`.

Gate 2 binds Gate 1 to the live causal-dataset validator, content-addressed license
evidence, collection/legal provenance, SI/frame/time/action semantics, embodiment
manifest, and independent blind-test custody. Sixteen further checks and registered
test #449 pass; no optimizer, checkpoint, target, hardware, or evidence-promotion
action occurs. Evidence identity:
`854003c991cbedd3b16ead71415cd94cc6f6b7ff6dabf157eb875b951589fb56`.

Gate 3 binds the qualified request to an owner-attested device, resource provider,
software lock, deterministic settings, and explicit memory/storage/wall-time/thread
limits. Lower bounds derive from the exact 539,698-parameter model and requested
microbatch/step settings. It performs no allocation and remains unverified. Sixteen
checks and registered test #450 pass. Evidence identity:
`6dabe80bb215a09c711973e5797d69527032a924bed8d37e8271a7c562a3c5f7`.

Gate 4 verifies an evaluator-owned Ed25519 reservation bound to Gate 3, with sorted
arm/mobile cases across free-motion/contact/obstacle regimes, input digests, target
commitments, separate custody, and one future opening. Target material and paths are
absent; the arbitrary external signer remains non-production-trusted. Sixteen checks
and test #451 pass without target opening or evaluation. Evidence identity:
`baa8449357881485794b79a22f87cdf9cd8145aaaf1f05b95335ba13afe1bd1f`.

Gate 5 verifies a campaign-owner Ed25519 signature over exact external-candidate job
bytes, Gate 3/4 lineage, owner/evaluator separation, bounded limits, expiration, and
permissions. Optimizer/checkpoint/prediction submission may be authorized, but target
access and all physical authority remain false. The key is not production-trusted and
no execution occurs. Sixteen checks and test #452 pass. Evidence identity:
`8d73aec7f6aa37fcb12ee7b68fa4d599d80ffca075eef747e862b0348852e49f`.

Gate 6 validates a returned run receipt, complete 539,698-parameter SafeTensors
payload, optimizer JSON, JSONL step log, bounded counters, checkpoint parent/sequence,
and owner signature. Mutation and escalation fail closed. The checked artifact is a
repository fixture under a non-production key, so it remains structurally valid but
not authentic training evidence. Sixteen checks and test #453 pass. Evidence:
`c19cea7d4f54c02c400846351dd2d5992ca06c0610c9042622da73043c94afc2`.

Gate 7 binds the exact run intake, checkpoint, evaluator-owned blind reservation, and
sorted cases into a signed independent evaluation request. It freezes six state
components, three horizons, event and uncertainty outputs, six metric families, five
thresholds, prediction-before-target-opening, a single opening, and zero post-opening
updates. Threshold, policy, lineage, and signature tampering fail closed. The evaluator
key remains non-production-trusted; no predictions, targets, metrics, or evaluation are
claimed. Sixteen checks and test #454 pass; the full suite passes 454/454. Evidence:
`cba51756a44aee166f88b50518b1737375f0d3da2617917cd2c2d3527d216dac`.

Gate 8 binds Gate 7 into a signed, request-only simulator/hardware evidence contract.
It separates campaign, evaluator, hardware, and safety roles; freezes simulator
identity, deterministic scenarios, timing and rollout artifacts; freezes robot,
adapter, calibration, safety, E-stop, telemetry, and incident evidence; and requires
learned-quality and safety approval before hardware eligibility. Authority escalation
and semantic substitutions fail closed. Sixteen checks and test #455 pass. No
simulator execution, hardware trial, deployment, or actuation is claimed. Evidence:
`0fc09af2bd20b5f4c0931a8e4490b3fe0e18dcffbbd889f746ca8cce2045ae54`.

Gate 9 joins Gates 1–8 into one declarative, relocatable zero-code journey with exact
evidence and receipt identities, eight verification stages, and one constrained
handoff operation. It requires no user code or callbacks and performs no network,
device, training, simulation, or hardware execution. Order, identity, path, operation,
callback, training, and evidence-tamper attacks fail closed. Sixteen checks and test
#456 pass; no authentic evidence or physical authority is promoted. Evidence:
`c5311de074c75d9bafdfbde95bab86df794efde8e11414c66af8b06ba00b5aa1`.

Gate 10 replays all nine harnesses for 144/144 checks, proves byte-identical clean
installation of nine modules, nine CLIs, and fourteen templates, compares functional
digests, preserves the Round 642 seal, and verifies strict Python/MSVC builds plus the
complete 456/456 JUnit regression. Sixteen seal checks pass. Round 643 seals at 10/10
and 160/160 total focused/seal checks without promoting authentic external training,
evaluation, simulator/hardware evidence, deployment, or physical authority. Evidence:
`f399c0d471c07ca9f56e188e6e699fb846844bff14e9bfdbc0b5d08e7059e94c`.

# Round 651 active: fresh-state physical revalidation

- `docs/rounds/651_fresh_state_physical_revalidation_plan.md`
- `docs/rounds/651_fresh_state_physical_revalidation_progress.md`
- `specs/round651_fresh_state_physical_revalidation.json`
- `examples/round651_fresh_state_revalidation/fresh-observation-reconciliation-query.json`
- `src/fresh_multibody_state_reconciliation.py`
- `build_fresh_multibody_state.py`
- `experiments/651_fresh_multibody_state_reconciliation_harness.py`
- `data/round-651-fresh-multibody-state-reconciliation-evidence.json`
- `examples/round651_fresh_state_revalidation/fresh-contact-geometry-query.json`
- `src/fresh_multibody_contact_geometry.py`
- `build_fresh_contact_geometry.py`
- `experiments/651_fresh_multibody_contact_geometry_harness.py`
- `data/round-651-fresh-multibody-contact-geometry-evidence.json`
- `examples/round651_fresh_state_revalidation/fresh-contact-jacobian-query.json`
- `src/fresh_multibody_contact_jacobian.py`
- `build_fresh_contact_jacobian.py`
- `experiments/651_fresh_multibody_contact_jacobian_harness.py`
- `data/round-651-fresh-multibody-contact-frame-jacobian-evidence.json`
- `examples/round651_fresh_state_revalidation/fresh-coupled-operator-query.json`
- `src/fresh_multibody_coupled_operator.py`
- `build_fresh_coupled_operator.py`
- `experiments/651_fresh_multibody_coupled_operator_harness.py`
- `data/round-651-fresh-multibody-coupled-operator-evidence.json`
- `examples/round651_fresh_state_revalidation/fresh-action-response-query.json`
- `src/fresh_action_conditioned_response.py`
- `build_fresh_action_response.py`
- `experiments/651_fresh_action_conditioned_response_harness.py`
- `data/round-651-fresh-action-conditioned-event-response-evidence.json`
- `examples/round651_fresh_state_revalidation/fresh-branch-transition-query.json`
- `src/fresh_complete_branch_transition.py`
- `build_fresh_branch_transitions.py`
- `experiments/651_fresh_complete_branch_transition_harness.py`
- `data/round-651-fresh-complete-branch-transition-evidence.json`
- `examples/round651_fresh_state_revalidation/fresh-causal-minimax-query.json`
- `src/fresh_causal_robust_minimax.py`
- `build_fresh_causal_minimax.py`
- `experiments/651_fresh_causal_robust_minimax_harness.py`
- `data/round-651-fresh-causal-robust-minimax-evidence.json`
- `examples/round651_fresh_state_revalidation/consecutive-observation-feedback-query.json`
- `src/consecutive_fresh_feedback_revalidation.py`
- `build_consecutive_fresh_feedback.py`
- `experiments/651_consecutive_fresh_feedback_revalidation_harness.py`
- `data/round-651-consecutive-fresh-feedback-revalidation-evidence.json`
- `examples/round651_fresh_state_revalidation/consecutive-observation-feedback-query-dynamic.json`
- `examples/round651_fresh_state_revalidation/dynamic-zero-code-provider-request.json`
- `src/dynamic_fresh_state_provider.py`
- `run_dynamic_fresh_state_provider.py`
- `experiments/651_dynamic_fresh_state_provider_harness.py`
- `data/round-651-dynamic-fresh-state-provider-evidence.json`
- `data/round-651-fresh-state-physical-revalidation-progress.json`

Gate 1 reconciles a strictly newer observation into a complete dimensioned
deformable/rigid state while distinguishing two observed channels from four carried
transition channels. Dimensioned intervals, finite state, positive volumes, unit
orientation, freshness, and lineage pass 16/16 checks and registered test #521.
Fresh contact geometry remains Gate 2. Evidence:
`678733d4330ebed8e36f1a71e1eb9b72eea5d59e5bfe6cf222fb726a5ec557bd`.

Gate 2 recomputes both contact candidates from the fresh state. Eight interval
corners robustly separate the interbody face while the environment interval spans
contact, and the changed nominal gap proves geometry was regenerated. All 16/16
checks and tests #521–522 pass 2/2. Evidence:
`2c1d1af2fe2daa8c290fbd2c413619453038e030efa3507c565d72f19f06631a`.

Gate 3 relinearizes two right-handed frames and the full `6 x 27`, rank-6
deformable/rigid relative-velocity Jacobian from sequence 41. It verifies direct
kinematic closure, fresh signed-gap normal-velocity consistency, rigid moment arms,
barycentric face scattering, virtual-power duality, and proper-rotation covariance.
The moving ceiling remains an affine environmental velocity bias. All 16/16 checks
and tests #521–523 pass 3/3. Evidence:
`0931f848cfb14dc3a77d9e43f1a5e8b5a5501ccf6a08b880462fd452ea63368a`.

Gate 4 reconstructs the 27D declared mass, fresh-current-edge tangent, effective
metric, and inverse compliance before projecting them into a symmetric positive-
definite `6 x 6` Delassus map. Cross-contact and angular-inertia contributions are
material, inverse and quadratic identities close, and the whole operator is proper-
rotation covariant. All 16/16 checks and tests #521–524 pass 4/4. Evidence:
`b0b8a18b840527afbfe429d4a0ea76c35742513e6fa86c9aeec307770c7cf960`.

Gate 5 replaces the stale Round 650 two-event schedule with fresh action-conditioned
classification. Reverse separates, hold remains grazing, and forward activates a
sliding ceiling response with `0.003 N·s` normal impulse; the separated interbody
face has no event inside `10 ms`. Complementarity, Coulomb, alignment, dissipation,
branch symmetry, and inactivity checks pass. All 16/16 checks and tests #521–525
pass 5/5. Evidence:
`3e8a6f2ea33fc93ad1588f9cf13aeea6635017b6a92942983e1b155dc2961963`.

Gate 6 advances all deformable and rigid channels into three complete sequence-42
states and recomputes every terminal physical constraint. All branches remain finite,
nonpenetrating, face-separated, positive-volume, unit-orientation, and mutually
distinct. All 16/16 checks and tests #521–526 pass 6/6. Evidence:
`d0b9bc410b17fc6d7288bc2e21f531a8954ac45bb934068c24aa310c1690ada3`.

Gate 7 performs matched causal decomposition and 96 exhaustive branch-corner
evaluations. Robust worst-case cost ranks hold, forward, reverse; the normal policy
selects hold with `0.752783` margin while the strict control abstains. The proposal
remains advisory and undispatched. All 16/16 checks and tests #521–527 pass 7/7.
Evidence: `764a34eacbfa61221db539acd0f715cb18e797117f7215114ab6bf6a0ee540be`.

Gate 8 reconciles a non-identical consecutive observation and fully rebuilds geometry,
Jacobian, Delassus, events/response, sequence-43 transitions, and all 96 minimax cells.
Hold remains selected; strict policy abstains; no local branch-increment surrogate is
used. All 16/16 checks and tests #521–528 pass 8/8. Evidence:
`2e568fb0aa382e845f12c0325cae754d9f8e624ef7021283addc1d2ce028c982`.

Gate 9 exposes all eight stages through one confined zero-code JSON provider. It
returns a dimensioned hold proposal and three alternatives while the strict abstention
policy blocks execution eligibility. A second bounded observation changes the result
without source changes. All 16/16 checks and tests #521–529 pass 9/9. Evidence:
`3db388a5102b5f87b56cb420204373de4200542fa88e58207c9c2afa41fc12cb`.

# Round 650 sealed: embodied multibody action planning

- `docs/rounds/650_embodied_multibody_action_planning_plan.md`
- `docs/rounds/650_embodied_multibody_action_planning_progress.md`
- `specs/round650_embodied_multibody_action_planning.json`
- `examples/round650_embodied_action_planning/actuator-action.json`
- `src/multibody_actuator_action_injection.py`
- `build_multibody_actuator_action.py`
- `experiments/650_multibody_actuator_action_injection_harness.py`
- `data/round-650-multibody-actuator-action-injection-evidence.json`
- `examples/round650_embodied_action_planning/action-conditioned-event-query.json`
- `src/action_conditioned_multibody_event_timing.py`
- `build_action_conditioned_multibody_events.py`
- `experiments/650_action_conditioned_multibody_event_timing_harness.py`
- `data/round-650-action-conditioned-multibody-event-timing-evidence.json`
- `examples/round650_embodied_action_planning/action-conditioned-coupled-transition-query.json`
- `src/action_conditioned_coupled_transition.py`
- `build_action_conditioned_coupled_transition.py`
- `experiments/650_action_conditioned_coupled_transition_harness.py`
- `data/round-650-action-conditioned-coupled-transition-evidence.json`
- `examples/round650_embodied_action_planning/causal-effect-attribution-query.json`
- `src/matched_action_causal_effect_attribution.py`
- `build_matched_action_causal_effects.py`
- `experiments/650_matched_action_causal_effect_attribution_harness.py`
- `data/round-650-matched-action-causal-effect-attribution-evidence.json`
- `examples/round650_embodied_action_planning/physical-goal-cost-constraint-query.json`
- `src/physical_goal_cost_constraint_evaluation.py`
- `build_physical_goal_evaluation.py`
- `experiments/650_physical_goal_cost_constraint_evaluation_harness.py`
- `data/round-650-physical-goal-cost-constraint-evaluation-evidence.json`
- `examples/round650_embodied_action_planning/robust-minimax-selection-query.json`
- `src/robust_physical_action_minimax.py`
- `build_robust_physical_minimax.py`
- `experiments/650_robust_physical_action_minimax_harness.py`
- `data/round-650-robust-physical-action-minimax-evidence.json`
- `examples/round650_embodied_action_planning/fresh-state-replanning-query.json`
- `src/fresh_state_receding_horizon.py`
- `build_fresh_state_replan.py`
- `experiments/650_fresh_state_receding_horizon_harness.py`
- `data/round-650-fresh-state-receding-horizon-evidence.json`
- `examples/round650_embodied_action_planning/embodiment-action-mapping-query.json`
- `src/canonical_embodiment_action_mapping.py`
- `build_embodiment_action_mapping.py`
- `experiments/650_canonical_embodiment_action_mapping_harness.py`
- `data/round-650-canonical-embodiment-action-mapping-evidence.json`
- `examples/round650_embodied_action_planning/unified-state-to-action-request.json`
- `src/unified_state_to_action_provider.py`
- `run_unified_state_to_action.py`
- `experiments/650_unified_state_to_action_provider_harness.py`
- `data/round-650-unified-state-to-action-provider-evidence.json`
- `specs/round650_gate10_packaging_regression_contract.json`
- `experiments/650_packaging_regression_seal_harness.py`
- `data/round-650-packaging-regression-seal-evidence.json`
- `data/round-650-embodied-multibody-action-planning-progress.json`

Gate 1 binds the sealed Round 649 multibody state to stable rigid-wrench and
deformable-nodal-force actuator identities. A sparse full-column-rank `27 x 15`
operator injects bounded commands into generalized force while preserving body/world
frame semantics and virtual-power duality to `8.88e-16 W`. Limit, identity, ordering,
authority, nonfinite, and lineage attacks fail closed. All 16/16 checks and registered
test #511 pass without applying dynamics or promoting training, hardware, deployment,
or physical authority. Evidence:
`62a70837ec80ca03d1860997c8d1a51d94ab8df33333c3f082560744b251a813`.

Gate 2 evaluates reverse, hold, and forward command scales from one matched state.
Both contact candidates retain their exact features and sign-changing endpoints;
continuous roots preserve strict ceiling-first order while shifting monotonically by
`1.8474 µs` and `5.91207 µs`. The hold branch recovers Round 649 exactly. All 16/16
checks and tests #511–512 pass 2/2. Evidence:
`2ee1016bbd6fe555177746b0465ec6f36a8d06fbd9fd85a88e70816e7bc83799`.

Gate 3 solves the actual two-event hybrid schedule. Ceiling impact changes the later
event enough that inter-body arrival is re-detected `0.674755–0.682514 ms` earlier.
The regime becomes ceiling-stick followed by environment-slide/inter-body-stick; the
coupled operator remains nonseparable and all three complete terminal states are
distinct, nonpenetrating, positive-volume, and unit-orientation. All 16/16 checks and
tests #511–513 pass 3/3. Evidence:
`5a5227f12c3c83f9449a311a22ce1d979b62c423f2b1aa16b1fafb310c0bc6c7`.

Gate 4 treats reverse/hold/forward as matched structural interventions and decomposes
eight outcome channels into odd action and even nonlinear effects with `2.84e-14`
algebraic closure. Nonzero terminal, event, impulse, and contact-mediated effects are
separated explicitly; the causal claim stays bounded to one deterministic fixture.
All 16/16 checks and tests #511–514 pass 4/4. Evidence:
`da03441d612cf3ae626965d9a9ecfd29a51db3733e430a14e5dcb78ea043e72b`.

Gate 5 adds a dimensioned goal, seven normalized cost terms, and eight hard physical
constraints. All three branches remain feasible; advisory cost ranks forward, hold,
then reverse, but no action is selected. All 16/16 checks and tests #511–515 pass
5/5. Evidence:
`04c1fc2200192f9249f28b89c06519d6687e68bf324fe5d304246f4e466cf911`.

Gate 6 exhaustively evaluates 32 bounded goal/decision-weight corners for all three
feasible branches. Worst-case cost ranks forward, hold, reverse; forward satisfies
the frozen cost cap and margin, while the stricter abstention control abstains. The
selection is advisory and does not claim learned physical uncertainty or dispatch.
All 16/16 checks and tests #511–516 pass 6/6. Evidence:
`439142fd34e786a5970a440bd5ecbb29d38060125aa10d6d276178177bd21ac6`.

Gate 7 consumes an age-bounded newer observation, detects a nonzero prediction
residual, re-anchors the local action increments, and repeats the exhaustive robust
decision. It revises forward to hold with margin `0.219047`; only a first-action
proposal is returned and fresh contact geometry remains explicitly unvalidated.
All 16/16 checks and tests #511–517 pass 7/7. Evidence:
`c798e18fcd900341eaee73553beed5358a77059af7e9588f4c8e5dc34697a1a7`.

Gate 8 maps the complete 15-coordinate action library into two proper-orthogonal SI
embodiment profiles. All branch/profile records preserve vector norms, declared
limits, units, inverse semantics, and virtual power; hold remains proposal-only.
All 16/16 checks and tests #511–518 pass 8/8. Evidence:
`c9a1c456dcaaeb7e2aaa28be37ae837c8876807ad08f55e6ce0f127926ce9bde`.

Gate 9 composes Gates 1–8 behind one zero-code JSON request and returns the complete
reasoning lineage, feedback-revised decision, selected embodiment proposal, and all
alternatives. Confined paths and strict nonvisual/no-code/no-network/no-authority
boundaries fail closed. All 16/16 checks and tests #511–519 pass 9/9. Evidence:
`3066e176bd7700a32b50ad8326ba8fed571683933fc9bd31827e4cba925510ce`.

Gate 10 seals Round 650 after replaying 144 scientific checks, proving byte-exact
clean-install parity, reproducing the installed zero-code journey, preserving the
Round 649 seal, passing all 519 pre-seal registered tests, and passing registered
seal test #520. Round 650 closes at 10/10 and 160/160 checks. Evidence:
`2477af9e31623db9db4056b87c02c1d68164ffafadf8788d2c28ba077c2161a4`.

# Round 649 sealed: multi-body contact-graph reasoning

- `docs/rounds/649_multibody_contact_graph_reasoning_plan.md`
- `docs/rounds/649_multibody_contact_graph_reasoning_progress.md`
- `specs/round649_multibody_contact_graph_reasoning.json`
- `examples/round649_multibody_contact_graph/multibody-scene.json`
- `src/multibody_contact_graph_scene_contract.py`
- `build_multibody_contact_graph_scene_contract.py`
- `experiments/649_multibody_contact_graph_scene_contract_harness.py`
- `data/round-649-multibody-contact-graph-scene-contract-evidence.json`
- `examples/round649_multibody_contact_graph/contact-candidate-query.json`
- `src/multibody_contact_candidate_witness.py`
- `build_multibody_contact_candidates.py`
- `experiments/649_multibody_contact_candidate_witness_harness.py`
- `data/round-649-multibody-contact-candidate-witness-evidence.json`
- `examples/round649_multibody_contact_graph/continuous-event-order-query.json`
- `src/multibody_continuous_event_order.py`
- `build_multibody_continuous_event_order.py`
- `experiments/649_multibody_continuous_event_order_harness.py`
- `data/round-649-multibody-continuous-event-order-evidence.json`
- `examples/round649_multibody_contact_graph/contact-jacobian-query.json`
- `src/multibody_contact_frame_jacobian.py`
- `build_multibody_contact_jacobian.py`
- `experiments/649_multibody_contact_frame_jacobian_harness.py`
- `data/round-649-multibody-contact-frame-jacobian-evidence.json`
- `examples/round649_multibody_contact_graph/coupled-delassus-query.json`
- `src/multibody_coupled_delassus.py`
- `build_multibody_coupled_delassus.py`
- `experiments/649_multibody_coupled_delassus_harness.py`
- `data/round-649-multibody-coupled-delassus-evidence.json`
- `examples/round649_multibody_contact_graph/monolithic-coulomb-response-query.json`
- `src/multibody_monolithic_coulomb_response.py`
- `build_multibody_monolithic_coulomb_response.py`
- `experiments/649_multibody_monolithic_coulomb_response_harness.py`
- `data/round-649-multibody-monolithic-coulomb-response-evidence.json`
- `examples/round649_multibody_contact_graph/event-driven-transition-query.json`
- `src/multibody_event_driven_transition.py`
- `build_multibody_event_driven_transition.py`
- `experiments/649_multibody_event_driven_transition_harness.py`
- `data/round-649-multibody-event-driven-transition-evidence.json`
- `examples/round649_multibody_contact_graph/contact-lifecycle-query.json`
- `src/multibody_contact_lifecycle_audit.py`
- `build_multibody_contact_lifecycle_audit.py`
- `experiments/649_multibody_contact_lifecycle_audit_harness.py`
- `data/round-649-multibody-contact-lifecycle-audit-evidence.json`
- `examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json`
- `src/unified_multibody_reasoning_provider.py`
- `run_unified_multibody_reasoning.py`
- `experiments/649_unified_multibody_reasoning_provider_harness.py`
- `data/round-649-unified-multibody-reasoning-provider-evidence.json`
- `specs/round649_gate10_packaging_regression_contract.json`
- `experiments/649_packaging_regression_seal_harness.py`
- `data/round-649-packaging-regression-seal-evidence.json`
- `data/round-649-multibody-contact-graph-progress.json`

Gate 1 verifies independent deformable/rigid/environment identities, a connected
two-edge typed contact graph, positive rigid inertia and deformable orientation, and
two signed-gap crossings over the same horizon. Adversarial identity, inertia,
topology, lineage, authority, nonfinite, and dimensional inputs fail closed. All
16/16 checks and registered test #502 pass. Evidence:
`a0cd6478e0b85c394413c780b1f29620534eadb7de96f7164fdd7e9ff878b378`.

Gate 2 retains exactly the two graph edges through swept-AABB and plane-gap broad
phase, then computes exact interior sphere–triangle and sphere–plane signed-distance
witnesses. Reconstruction/unit-normal tolerances and zero fixture false negatives are
certified; adversarial candidate, algorithm, authority, lineage, crossing, and
tolerance inputs fail closed. All 16/16 checks and tests #502–503 pass 2/2. Evidence:
`b4c4256d89d0e574d1a73dfef22b4d031cafcaf115d417f1bef871d925f7133d`.

Gate 3 derives feature-persistent affine event roots at `0.00561137 s` and `0.008 s`,
certifies sub-`2e-12 s` sign-changing brackets and strict ceiling-first separation,
then constructs an exact simultaneous-event control that resolves reversed input
lexicographically. Order/margin/authority/lineage/crossing/tolerance attacks fail
closed. All 16/16 checks and tests #502–504 pass 3/3. Evidence:
`9744ccbb55a13d5704a5471fc6891f674a2ec02b8615b4353259c5c8dcfd3a9f`.

Gate 4 constructs geometry-anchored right-handed frames and a rank-six `6 x 27`
deformable/rigid Jacobian with face-node, rigid angular, and moving-plane bias terms.
Direct/matrix velocities, affine virtual power, and proper-rotation covariance agree
within numerical precision; fixed-world-axis frames are explicitly rejected. All
16/16 checks and tests #502–505 pass 4/4. Evidence:
`9a501bb5f1a8dbb4215574fb5002293ed8eb35c542f57c31f3bc0090258cf61a`.

Gate 5 builds a positive 27-coordinate deformable/rigid metric and projects it into
a positive `6 x 6` Delassus operator. Nonzero cross-contact response and a material
rigid-angular contribution prove genuine shared-body coupling; generalized/contact
quadratic duality is exact. All 16/16 checks and tests #502–506 pass 5/5. Evidence:
`1ef53fe3036d4c641b1d7b0caf52d10c8f6a698b50995cbf2f18acbb348b4310`.

Gate 6 solves both normals and Coulomb disks monolithically. The preregistered mixed
regime is falsified and both contacts correctly select sliding; joint angular
stationarity gives near-machine maximum-dissipation alignment, closes both normals,
saturates both cones, dissipates work, and creates deformable plus rigid-linear and
angular response without sequential overwrite. All 16/16 checks and tests #502–507
pass 6/6. Evidence:
`7cf385ee45477369170b06d4588df0ba88b510b9cd694a283bdfd91bfe2f9f06`.

Gate 7 applies the coupled impulse exactly once, advances two implicit deformable
substeps and rigid translation/quaternion rotation, preserves ceiling contact, and
releases inter-body contact by `38.4 micrometers`. Positive volume, unit orientation,
momentum, and nonincreasing implicit-energy checks pass. All 16/16 checks and tests
#502–508 pass 7/7. Evidence:
`5d33a0423f50e958fe6c35a6e5d5232623d674c5e62813d06fceac1b47b99ca9`.

Gate 8 preserves body/contact identity across coalesced simultaneous creation,
persistent environment contact, and inter-body release. Exact transition counts,
`0.002 s` dwell/separation, terminal active/released sets, and a finite no-Zeno bound
pass 16/16 checks and tests #502–509. Evidence:
`b51bc33a6ef46f1bc5d085544a60f1feca031876c8e343389e001f98ee97764c`.

Gate 9 bounds event timing and rigid mass/inertia, preserves strict event order and
positive coupled operators at four uncertainty corners, and establishes decreasing
exact-flow error over four refinement levels with minimum observed order `1.05649`.
One zero-code provider returns the complete structured next state and nested receipts
without visual processing, network access, training, hardware, deployment, or
physical authority. All 16/16 checks and tests #502–510 pass 9/9. Evidence:
`e81fdfe57bd98112b1df631c57e9b8e1fdd732c9a1afcc475e216de1568eef9f`.

Gate 10 freezes and verifies all nine evidence identities, replays 144/144 focused
checks, installs nine modules, nine CLIs, and nine templates byte-exactly, reproduces
the installed zero-code receipt, preserves the Round 648 seal, passes strict builds,
and records 510/510 complete regression. Sixteen seal checks pass. Round 649 closes
at 10/10 and 160/160 without promoting missing external training, evaluation,
simulator/hardware, safety, deployment, or physical authority. Seal evidence:
`cf7849760ae120331058801b133162cc7789c96737355c8f8f75e9d1646a0068`.

# Round 648 sealed: coupled self/environment multicontact dynamics

- `docs/rounds/648_coupled_self_environment_multicontact_plan.md`
- `docs/rounds/648_coupled_self_environment_multicontact_progress.md`
- `specs/round648_coupled_self_environment_multicontact.json`
- `examples/round648_coupled_multicontact/two-contact-scenario.json`
- `src/coupled_multicontact_scenario_contract.py`
- `build_coupled_multicontact_scenario_contract.py`
- `experiments/648_coupled_multicontact_scenario_contract_harness.py`
- `data/round-648-coupled-multicontact-scenario-contract-evidence.json`
- `examples/round648_coupled_multicontact/event-order-certificate-query.json`
- `src/multicontact_event_order_certificate.py`
- `build_multicontact_event_order_certificate.py`
- `experiments/648_multicontact_event_order_certificate_harness.py`
- `data/round-648-multicontact-event-order-certificate-evidence.json`
- `examples/round648_coupled_multicontact/stacked-contact-jacobian-query.json`
- `src/stacked_multicontact_jacobian.py`
- `build_stacked_multicontact_jacobian.py`
- `experiments/648_stacked_multicontact_jacobian_harness.py`
- `data/round-648-stacked-multicontact-jacobian-evidence.json`
- `examples/round648_coupled_multicontact/coupled-delassus-query.json`
- `src/coupled_multicontact_delassus.py`
- `build_coupled_multicontact_delassus.py`
- `experiments/648_coupled_multicontact_delassus_harness.py`
- `data/round-648-coupled-multicontact-delassus-evidence.json`
- `examples/round648_coupled_multicontact/monolithic-two-contact-coulomb-query.json`
- `src/monolithic_two_contact_coulomb.py`
- `build_monolithic_two_contact_coulomb.py`
- `experiments/648_monolithic_two_contact_coulomb_harness.py`
- `data/round-648-monolithic-two-contact-coulomb-evidence.json`
- `examples/round648_coupled_multicontact/event-driven-implicit-transition-query.json`
- `src/event_driven_implicit_multicontact_transition.py`
- `build_event_driven_implicit_multicontact_transition.py`
- `experiments/648_event_driven_implicit_multicontact_transition_harness.py`
- `data/round-648-event-driven-implicit-multicontact-transition-evidence.json`
- `examples/round648_coupled_multicontact/contact-lifecycle-audit-query.json`
- `src/multicontact_lifecycle_no_zeno_audit.py`
- `build_multicontact_lifecycle_no_zeno_audit.py`
- `experiments/648_multicontact_lifecycle_no_zeno_audit_harness.py`
- `data/round-648-multicontact-lifecycle-no-zeno-audit-evidence.json`
- `examples/round648_coupled_multicontact/uncertainty-refinement-query.json`
- `src/multicontact_uncertainty_refinement_audit.py`
- `build_multicontact_uncertainty_refinement_audit.py`
- `experiments/648_multicontact_uncertainty_refinement_audit_harness.py`
- `data/round-648-multicontact-uncertainty-refinement-audit-evidence.json`
- `examples/round648_coupled_multicontact/unified-multicontact-transition-request.json`
- `src/unified_coupled_multicontact_provider.py`
- `run_unified_coupled_multicontact.py`
- `experiments/648_unified_coupled_multicontact_provider_harness.py`
- `data/round-648-unified-coupled-multicontact-provider-evidence.json`
- `specs/round648_gate10_packaging_regression_contract.json`
- `experiments/648_packaging_regression_seal_harness.py`
- `data/round-648-packaging-regression-seal-evidence.json`
- `data/round-648-coupled-self-environment-multicontact-progress.json`

Gate 1 binds the sealed Round 647 mesh to two distinct contact manifolds on the same
body and horizon. The topology-admissible self-contact closes at `5 m/s`; a moving
unit-normal plane closes on a different vertex at `12 m/s`. Both endpoint meshes
remain positive with minimum volume `0.0202718 m³`; order and tie semantics are
declared but event times are intentionally not yet certified. Determinism,
relocation, and fail-closed mesh/topology/distinctness/lineage/authority/nonfinite/order
attacks pass 16/16 in test #493. Evidence:
`051557b114229b50339de806063d720ab2e141a0c03c32295f361b0c88f00c62`.

Gate 2 recomputes both affine gaps and certifies sign-changing earliest events at
`0.0083333333 s` and `0.0090272060 s`. The environment-first separation exceeds the
frozen strict margin; a derived exact-time counterfactual reverses input order and
still resolves lexicographically. Determinism, relocation, and fail-closed
threshold/margin/tolerance/order/tie/policy/lineage/authority attacks pass 16/16 in
test #494. Evidence:
`2f464ce2277fa389ac59411e87f0d57e59d217fe3ced4ee360ff73def8468f9f`.

Gate 3 evaluates both constraints at the exact-tie probe, constructs their
right-handed frames, and stacks body-relative kinematics into a rank-six `6 x 21`
Jacobian with moving-plane velocity subtraction. Direct projection, virtual-power
duality, and proper-rotation covariance pass together with fail-closed malformed
state, contract, lineage, and authority attacks. All 16/16 checks and tests #493–495
pass 3/3. Evidence:
`ae85e0dbea4d89ffc94739ac407fabc6dac00a6625a45b1fd45c31b10fdc64c4`.

Gate 4 projects the Gate 3 operator through a positive implicit elastic effective
metric. Its symmetric positive `6 x 6` Delassus operator retains a nonzero reciprocal
cross-contact block that changes both probe responses; mass/contact-space duality is
exact. Metric, threshold, impulse, lineage, and authority attacks fail closed. All
16/16 checks and tests #493–496 pass 4/4. Evidence:
`41da534e3f7f6b31889427ca37d35232cfaf37fe1f0c836a703f4e83f62346bf`.

Gate 5 enumerates joint stick/slide active sets and solves six support equalities,
both unilateral normals, and both Coulomb disks through one coupled operator. The
selected environment-stick/self-slide result closes both normals, satisfies cone and
complementarity bounds, performs negative friction work, and never overwrites one
contact sequentially. All 16/16 checks and tests #493–497 pass 5/5. Evidence:
`6009c12ba1047616a41ef2343cf6348591cafd3e7f63906877edba2920398d6b`.

Gate 6 applies the sealed simultaneous event impulse once, then advances the remaining
horizon using 128 implicit elastic substeps with nonlinear self-contact Jacobian
refresh. Both manifolds persist, all elements remain positive, and final energy is
bounded by moving-plane work. Refinement/manifold/threshold/lineage/authority attacks
fail closed. All 16/16 checks and tests #493–498 pass 6/6. Evidence:
`a8b508f7a0e9e60f47350925bb7e19b3682ee6851cfaf6a271361297de1a3e8c`.

Gate 7 binds affine pre-event gaps and Gate 6 terminal gaps into a hysteretic hybrid
trace. Both contacts create, persist, and release after the declared gap, speed, and
dwell conditions; ties coalesce, transition counts remain finite, and no Zeno sequence
appears. Policy/trace/lineage/authority attacks fail closed. All 16/16 checks and
tests #493–499 pass 7/7. Evidence:
`8e2e5d2b254724df7b10fbc88edf099e208b0c555c08f660bc4d0d8cbc5873c5`.

Gate 8 evaluates four friction corners and four nonlinear refinement levels. The
mixed active set remains stable and dissipative; contact-gap error decreases from
`112.4` to `13.5 micrometers` with first-order-or-better observed convergence.
Interval/schedule/threshold/lineage/authority attacks fail closed. All 16/16 checks
and tests #493–500 pass 8/8. Evidence:
`0e61128ea0e574b83fab73e74c537b8750625fec5930e9895da0c0a7f5fc76fa`.

Gate 9 binds all eight evidence identities and nine structured inputs behind one
zero-code nonvisual provider. A seven-node next state carries event, contact,
lifecycle, and uncertainty certificates; source/relocated CLI receipts match, and
traversal/provider/code/callback/network/authority/evidence attacks fail closed. All
16/16 checks pass. Evidence:
`4c173f958b35d5f7909f670a82c5ebf3d353a62a3867c0722528a7d3568331ec`.

Gate 10 freezes and replays all nine harnesses for 144/144 scientific checks,
verifies byte-exact clean-install parity for nine modules, nine CLIs, and ten
templates, proves source/install functional equivalence, preserves the Round 647
seal, executes the installed zero-code journey, and passes 501/501 registered tests.
All 16/16 seal checks pass. Round 648 closes at 10/10 and 160/160 without promoting
training, hardware, safety, deployment, or physical authority. Evidence:
`775410089dd7f3c46b357b30af1f741a4488c73100bd3ffafd710c0f6dc2a10d`.

# Round 647 sealed: nonlocal self-contact and frictional dynamics

- `docs/rounds/647_nonlocal_self_contact_frictional_dynamics_plan.md`
- `docs/rounds/647_nonlocal_self_contact_frictional_dynamics_progress.md`
- `specs/round647_nonlocal_self_contact_frictional_dynamics.json`
- `examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json`
- `src/nonlocal_tetrahedral_chain_contract.py`
- `build_nonlocal_tetrahedral_chain_contract.py`
- `experiments/647_nonlocal_tetrahedral_chain_contract_harness.py`
- `data/round-647-nonlocal-tetrahedral-chain-contract-evidence.json`
- `examples/round647_nonlocal_self_contact/folded-nonlocal-query.json`
- `src/nonlocal_vertex_triangle_closest_point.py`
- `build_nonlocal_vertex_triangle_closest_points.py`
- `experiments/647_nonlocal_vertex_triangle_closest_point_harness.py`
- `data/round-647-nonlocal-vertex-triangle-closest-point-evidence.json`
- `examples/round647_nonlocal_self_contact/swept-nonlocal-ccd-query.json`
- `src/swept_nonlocal_vertex_face_ccd.py`
- `build_swept_nonlocal_vertex_face_ccd.py`
- `experiments/647_swept_nonlocal_vertex_face_ccd_harness.py`
- `data/round-647-swept-nonlocal-vertex-face-ccd-evidence.json`
- `examples/round647_nonlocal_self_contact/contact-jacobian-query.json`
- `src/nonlocal_contact_frame_jacobian.py`
- `build_nonlocal_contact_frame_jacobian.py`
- `experiments/647_nonlocal_contact_frame_jacobian_harness.py`
- `data/round-647-nonlocal-contact-frame-jacobian-evidence.json`
- `examples/round647_nonlocal_self_contact/monolithic-coulomb-impulse-query.json`
- `src/monolithic_nonlocal_coulomb_impulse.py`
- `build_monolithic_nonlocal_coulomb_impulse.py`
- `experiments/647_monolithic_nonlocal_coulomb_impulse_harness.py`
- `data/round-647-monolithic-nonlocal-coulomb-impulse-evidence.json`
- `examples/round647_nonlocal_self_contact/coupled-implicit-transition-query.json`
- `src/coupled_implicit_nonlocal_contact_transition.py`
- `build_coupled_implicit_nonlocal_contact_transition.py`
- `experiments/647_coupled_implicit_nonlocal_contact_transition_harness.py`
- `data/round-647-coupled-implicit-nonlocal-contact-transition-evidence.json`
- `examples/round647_nonlocal_self_contact/solver-convergence-audit-query.json`
- `src/nonlocal_contact_solver_convergence_audit.py`
- `build_nonlocal_contact_solver_convergence_audit.py`
- `experiments/647_nonlocal_contact_solver_convergence_audit_harness.py`
- `data/round-647-nonlocal-contact-solver-convergence-audit-evidence.json`
- `examples/round647_nonlocal_self_contact/uncertainty-refinement-query.json`
- `src/nonlocal_self_contact_uncertainty_refinement.py`
- `build_nonlocal_self_contact_uncertainty_refinement.py`
- `experiments/647_nonlocal_self_contact_uncertainty_refinement_harness.py`
- `data/round-647-nonlocal-self-contact-uncertainty-refinement-evidence.json`
- `examples/round647_nonlocal_self_contact/unified-self-contact-transition-request.json`
- `src/unified_nonlocal_self_contact_provider.py`
- `run_unified_nonlocal_self_contact.py`
- `experiments/647_unified_nonlocal_self_contact_provider_harness.py`
- `data/round-647-unified-nonlocal-self-contact-provider-evidence.json`
- `specs/round647_gate10_packaging_regression_contract.json`
- `experiments/647_packaging_regression_seal_harness.py`
- `build-round647-seal/round647-complete-junit.xml`
- `data/round-647-packaging-regression-seal-evidence.json`
- `data/round-647-nonlocal-self-contact-frictional-dynamics-progress.json`

Gate 1 establishes a seven-node, four-tetrahedron connected manifold chain. Its
terminal face `[n4,n5,n6]` is nonincident to `n0`, and all three vertex-to-face-node
graph distances equal two, clearing the frozen one-ring exclusion. Positive volumes,
coherent shared-face orientation, ten boundary faces, and exact density-volume mass
pass 16/16 checks in registered test #484. Evidence:
`7f7e1512f421f23ee6d0aaf308d792b4a256a79da3b6d30b60617e883abf6133`.

Gate 2 supplies a positive-orientation folded configuration and fully enumerates the
two topology-admissible vertex–face pairs. Exactly one lies inside the `0.05 m`
threshold: `n0` has an interior terminal-face witness at `0.02513603 m`, with positive
barycentrics and `6.55e-17 m` reconstruction residual. All seven Voronoi regions,
rigid-motion covariance, determinism, and geometry/lineage/authority attacks pass
16/16 in test #485. Evidence:
`162f817ea05de9c6186383d389162a8c4e97c67f82d808803f86f7e8322b79ad`.

Gate 3 proves affine monotone swept separation and certifies the earliest thickness
crossing at `0.0090272059936781 s` in a `2.00e-14 s` sign-changing bracket. Swept
element orientation, near-miss/receding classification, rigid-motion covariance,
determinism, and time/geometry/lineage/authority attacks pass 16/16 in test #486.
Evidence: `cfa9935102c9fffcad38599f457f7d414612806c1d13015f4a10bc6636655bb4`.

Gate 4 constructs a right-handed geometry-derived contact frame and a `3×21`
two-sided Jacobian with 36 nonzeros across the vertex and three barycentric face
nodes. Direct/matrix velocity, geometric gap differentiation, internal impulse
balance, exact power duality, rotation covariance, determinism, and fail-closed
velocity/sweep/lineage/authority cases pass 16/16 in test #487. Evidence:
`df27a167443dc916b67801e7d97030d6f957f120dda0b45859e3c706ecb2db6a`.

Gate 5 simultaneously solves six terminal-face equalities, unilateral normal impact,
and a circular Coulomb disk. Sliding at `mu=0.2` satisfies equality, stationarity,
complementarity, cone saturation, maximum dissipation, energy nonincrease, and
momentum conservation; a `mu=0.3` control sticks. Determinism, dense angular-oracle
agreement, relocation, and friction/equality/regime/lineage/authority attacks pass
16/16 in test #488. Evidence:
`1b77f37b4939fcf950cf36557c171d0419d6bfe8f0eec57ea9fca5710a2e702c`.

Gate 6 assembles exact four-element Neo-Hookean energy, force, and tangent and embeds
them with backward-Euler inertia, six equalities, and nonlocal Coulomb contact in one
KKT transition. Elastic coupling, positive next volumes, zero next gap, residuals,
energy loss, momentum conservation, stiffness scaling, determinism, relocation, and
fail-closed time/material/regime/lineage/authority cases pass 16/16 in test #489.
Evidence: `4725360a880918bc74e39b11ab4916414769d2363c09ab54a73919086491488d`.

Gate 7 replays that coupled transition at four successively halved time steps.
Velocity-limit and contact-impulse errors decrease strictly, with minimum observed
order `1.00000088`; sliding regime, complementarity, KKT residuals, maximum
dissipation, energy loss, momentum conservation, closed contact, and positive
orientation remain inside frozen bounds. Determinism, relocation, and fail-closed
schedule/order/threshold/regime/lineage/authority attacks pass 16/16 in test #490.
Evidence: `2291554c14cb0ffde5efd9eb3dd2a5a5e9bcb7fd9b7b5a3a2735306da1a86139`.

Gate 8 recomputes two signed geometry extrema, two friction extrema, and four coupled
time-step refinements. The geometry offsets bracket earliest contact over
`[0.00882720599,0.00922720599] s` with affine prediction error below `1.22e-17 s`;
both friction extrema remain sliding and dissipative with monotone tangential
impulse; refinement retains first-order convergence, KKT/conservation bounds,
positive orientation, and closed contact. Determinism, relocation, and fail-closed
geometry/friction/schedule/order/threshold/regime/lineage/authority attacks pass
16/16 in test #491. Evidence:
`2c7ca38773b16705b1bd3723bfd3b00231fbb8ffd23abc86594150add92b7e86`.

Gate 9 exposes one confined zero-code nonvisual provider request and CLI. It validates
all eight sealed evidence identities, canonically reloads eight structured inputs,
recomputes closest-point geometry through uncertainty refinement, requires exact
receipt parity, and emits one seven-node next state with collision, contact,
convergence, and uncertainty certificates. Source, deterministic replay, and
relocated CLI outputs agree; traversal, provider/evidence substitution, user-code
injection, and authority escalation fail closed. All 16/16 checks pass in test #492.
Evidence: `a8e13817517f02effdeb854ff7bc14c35c8081d7ae8d8b0fb865e0677a23a855`.

Gate 10 freezes exact Gates 1–9 and Round 646 predecessor identities. Nine focused
harnesses replay 144/144 checks; clean installation is byte-identical for nine
modules, nine CLIs, and nine templates; source/install functional digests match;
strict Python and native builds pass; the installed unified journey reproduces its
source receipt; and the complete suite passes 492/492. Round 647 seals at 10/10 and
160/160. Evidence:
`8589fb44fd76127dbc6be747c71e0a1597b894415694cf2ced34a5aab6192da5`.
No authentic training, external evaluation, simulator/hardware trial, safety,
deployment, or physical-execution claim follows; overall completion remains 94.40%.

# Round 646 sealed: multi-element monolithic constrained mechanics

- `docs/rounds/646_multielement_monolithic_constrained_mechanics_plan.md`
- `docs/rounds/646_multielement_monolithic_constrained_mechanics_progress.md`
- `specs/round646_multielement_monolithic_constrained_mechanics.json`
- `examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json`
- `src/conforming_tetrahedral_mesh_contract.py`
- `build_conforming_tetrahedral_mesh_contract.py`
- `experiments/646_conforming_tetrahedral_mesh_contract_harness.py`
- `data/round-646-conforming-tetrahedral-mesh-contract-evidence.json`
- `examples/round646_multielement_mechanics/global-assembly-request.json`
- `src/global_tetrahedral_mechanics_assembly.py`
- `build_global_tetrahedral_mechanics_assembly.py`
- `experiments/646_global_tetrahedral_mechanics_assembly_harness.py`
- `data/round-646-global-tetrahedral-mechanics-assembly-evidence.json`
- `src/tetrahedral_interface_patch_test.py`
- `build_tetrahedral_interface_patch_test.py`
- `experiments/646_tetrahedral_interface_patch_test_harness.py`
- `data/round-646-tetrahedral-interface-patch-test-evidence.json`
- `examples/round646_multielement_mechanics/rest-assembly-request.json`
- `src/sparse_global_mechanics_operator.py`
- `build_sparse_global_mechanics_operator.py`
- `experiments/646_sparse_global_mechanics_operator_harness.py`
- `data/round-646-sparse-global-mechanics-operator-evidence.json`
- `examples/round646_multielement_mechanics/monolithic-constraint-request.json`
- `src/monolithic_equality_contact_solve.py`
- `build_monolithic_equality_contact_solve.py`
- `experiments/646_monolithic_equality_contact_solve_harness.py`
- `data/round-646-monolithic-equality-contact-solve-evidence.json`
- `examples/round646_multielement_mechanics/surface-friction-quadrature-request.json`
- `src/boundary_face_friction_quadrature.py`
- `build_boundary_face_friction_quadrature.py`
- `experiments/646_boundary_face_friction_quadrature_harness.py`
- `data/round-646-boundary-face-friction-quadrature-evidence.json`
- `examples/round646_multielement_mechanics/self-contact-topology-query.json`
- `src/self_contact_topology_exclusion.py`
- `build_self_contact_topology_exclusion.py`
- `experiments/646_self_contact_topology_exclusion_harness.py`
- `data/round-646-self-contact-topology-exclusion-evidence.json`
- `examples/round646_multielement_mechanics/uncertainty-convergence-request.json`
- `src/mesh_uncertainty_convergence.py`
- `build_mesh_uncertainty_convergence.py`
- `experiments/646_mesh_uncertainty_convergence_harness.py`
- `data/round-646-mesh-uncertainty-convergence-evidence.json`
- `examples/round646_multielement_mechanics/unified-mesh-transition-request.json`
- `src/unified_mesh_transition_provider.py`
- `run_unified_mesh_transition.py`
- `experiments/646_unified_mesh_transition_provider_harness.py`
- `data/round-646-unified-mesh-transition-provider-evidence.json`
- `specs/round646_gate10_packaging_regression_contract.json`
- `experiments/646_packaging_regression_seal_harness.py`
- `data/round-646-complete-regression-junit.xml`
- `data/round-646-packaging-regression-seal-evidence.json`
- `data/round-646-multielement-monolithic-constrained-mechanics-progress.json`

Gate 1 validates a five-node, two-element SI tetrahedral mesh with positive reference
orientation, coherent manifold shared-face incidence, connected adjacency, material
regions, exact density-volume lumped-mass assembly, loads, boundaries, and zero
authority. Sixteen checks and registered test #475 pass. Evidence:
`a90cfabb3bd41d8f0c63f3787225d076243e3790f02f32b14a853d0ce2545022`.
No global force assembly, training, calibrated dynamics, hardware, safety, or
deployment claim follows; overall completion remains 94.40%.

Gate 2 assembles both elements into canonical 15-DOF lumped/consistent mass,
Neo-Hookean energy/internal force, and analytical tangent operators. Mass partition,
force/moment balance, symmetry, translation null modes, exact scatter, and complete
finite differences pass 16/16 in registered test #476. Evidence:
`61ebf36ec16ee76d0ac156d118e750efc78231d3c89369a5bd6c1b14cf337114`.

Gate 3 proves continuous shared-face interpolation and the affine weak-form patch
test. Uniform deformation/stress, internal traction cancellation, analytically
integrated boundary equilibrium, affine reconstruction, and rotation covariance pass
16/16 in registered test #477. Evidence:
`92c1fbf805e6950e5d2d2f4153d57dc0981ab1f95eb05d98d6e02b7f4223e42e`.

Gate 4 emits deterministic CSR stiffness and mass operators and proves exact rest
equilibrium, rank 9/nullity 6, six rigid modes, positive deformation/mass spectra,
topology-correct sparsity, exact matvec parity, and permutation covariance. Sixteen
checks and registered test #478 pass. Evidence:
`60c83599f309ca7b6038c68f0536548eb852e73e58b488dc9f4a856af60b879d`.

Gate 5 places fixed/attachment equalities and unilateral contact in one complete
active-set KKT solve. Unique primal/dual feasibility, complementarity, stationarity,
momentum–impulse balance, energy loss, and covariance pass 16/16 in registered test
#479. Evidence:
`8b62b5c81c5ed19fefb116c961239555abace5f078f10e7e524f7e84c1192a46`.

Gate 6 integrates a Coulomb traction field over a real boundary triangle using
degree-two quadrature, transfers it conservatively through shape functions, and
verifies surface moments, resultant/moment balance, maximum dissipation, friction
regimes, and rotation covariance. Sixteen checks and test #480 pass. Evidence:
`8be7960d4be537aa464485f212343e128d4f980788b8904da9082849822bd123`.

Gate 7 audits all 30 ordered boundary vertex–face pairs, detects three raw folded-mesh
proximities, excludes every incident/one-ring pair, suppresses duplicates, and proves
traversal and rotation invariance. The topology-admissible count is honestly zero on
the minimal mesh. Sixteen checks and test #481 pass. Evidence:
`e6abb995d1e775a0455447bb848b3a7ee36c292fa91c4085c4b2b4d5b5554781`.

Gate 8 compares implicit midpoint against the exact constrained modal solution across
all mass/stiffness corners and four refinements. Energy, reversibility, second-order
convergence, nominal containment, frequency monotonicity, and zero constraint drift
pass 16/16 in test #482. Evidence:
`69b07da1a48133dbc752350ec38c28e959ea9a13678caa92e467c915d101ac73`.

Gate 9 binds the exact eight upstream evidence identities into one declarative,
relocatable, nonvisual provider journey. It recomputes the monolithic constraint,
surface-friction, self-contact, and uncertainty stages and emits one structured
five-node next state. Determinism, confinement, tamper refusal, provider binding,
zero code/callback/network/visual processing, and zero authority pass 16/16 in test
#483. Evidence:
`0eac6286b8f6aa69ca1c216144a2ec8b8b896a1badcfe2eece6c401840dbc65a`.

Gate 10 freezes all nine evidence identities, replays 144/144 focused checks, verifies
byte-exact clean-install parity for nine modules, nine CLIs, and eight templates,
reproduces the installed Gate 9 receipt, preserves the Round 645 seal, and passes
strict builds plus the complete 483/483 JUnit regression. Sixteen seal checks pass;
Round 646 seals at 10/10 and 160/160 without authentic training, external evaluation,
simulator/hardware, safety, deployment, or physical authority. Evidence:
`424fdb3b35ce1dcdce54c65d3af3f9db9e4e91a42d1b3a67f9b8372749189cd2`.

# Round 645 sealed: deformable and closed-chain physical reasoning

- `docs/rounds/645_deformable_closed_chain_physical_reasoning_plan.md`
- `docs/rounds/645_deformable_closed_chain_physical_reasoning_progress.md`
- `specs/round645_deformable_closed_chain_physical_reasoning.json`
- `examples/round645_deformable_reasoning/tetrahedral-state.json`
- `src/deformable_physical_state_contract.py`
- `build_deformable_physical_state_contract.py`
- `experiments/645_deformable_physical_state_contract_harness.py`
- `data/round-645-deformable-physical-state-contract-evidence.json`
- `src/objective_tetrahedral_deformation.py`
- `build_objective_tetrahedral_deformation.py`
- `experiments/645_objective_tetrahedral_deformation_harness.py`
- `data/round-645-objective-tetrahedral-deformation-evidence.json`
- `src/hyperelastic_energy_stress.py`
- `build_hyperelastic_energy_stress.py`
- `experiments/645_hyperelastic_energy_stress_harness.py`
- `data/round-645-hyperelastic-energy-stress-evidence.json`
- `src/tetrahedral_internal_force_tangent.py`
- `build_tetrahedral_internal_force_tangent.py`
- `experiments/645_tetrahedral_internal_force_tangent_harness.py`
- `data/round-645-tetrahedral-internal-force-tangent-evidence.json`
- `src/implicit_deformable_integration.py`
- `build_implicit_deformable_integration.py`
- `experiments/645_implicit_deformable_integration_harness.py`
- `data/round-645-implicit-deformable-integration-evidence.json`
- `examples/round645_deformable_reasoning/contact-plane.json`
- `src/deformable_contact_friction.py`
- `build_deformable_contact_friction.py`
- `experiments/645_deformable_contact_friction_harness.py`
- `data/round-645-deformable-contact-friction-evidence.json`
- `examples/round645_deformable_reasoning/closed-chain-state.json`
- `src/holonomic_closed_chain.py`
- `build_holonomic_closed_chain.py`
- `experiments/645_holonomic_closed_chain_harness.py`
- `data/round-645-holonomic-closed-chain-evidence.json`
- `examples/round645_deformable_reasoning/coupled-constraint-uncertainty.json`
- `src/coupled_constrained_uncertainty.py`
- `build_coupled_constrained_uncertainty.py`
- `experiments/645_coupled_constrained_uncertainty_harness.py`
- `data/round-645-coupled-constrained-uncertainty-evidence.json`
- `examples/round645_deformable_reasoning/unified-transition-request.json`
- `src/unified_deformable_transition_provider.py`
- `run_unified_deformable_transition.py`
- `experiments/645_unified_deformable_transition_provider_harness.py`
- `data/round-645-unified-deformable-transition-provider-evidence.json`
- `specs/round645_gate10_packaging_regression_contract.json`
- `experiments/645_packaging_regression_seal_harness.py`
- `data/round-645-complete-regression-junit.xml`
- `data/round-645-packaging-regression-seal-evidence.json`
- `data/round-645-deformable-closed-chain-physical-reasoning-progress.json`

Gate 1 establishes a strict SI tetrahedral state/material boundary with derived
positive reference volume, density/lumped-mass equality, admissible isotropic
parameters and Lamé constants, explicit boundary conditions and loads, atomic
malformed-state rejection, zero execution authority, and 16/16 passing checks.

# Round 644 sealed: external evidence trust and attestation

- `docs/rounds/644_external_evidence_trust_attestation_plan.md`
- `docs/rounds/644_external_evidence_trust_attestation_progress.md`
- `specs/round644_external_evidence_trust_attestation.json`
- `examples/round644_external_trust/trust-policy.json`
- `src/external_evidence_trust_policy.py`
- `build_external_evidence_trust_policy.py`
- `experiments/644_external_evidence_trust_policy_harness.py`
- `data/round-644-external-evidence-trust-policy-evidence.json`
- `examples/round644_external_trust/campaign-owner-key-activation-request.json`
- `examples/round644_external_trust/campaign-owner-key-proof.json`
- `src/external_campaign_owner_key_activation.py`
- `build_external_campaign_owner_key_activation.py`
- `experiments/644_external_campaign_owner_key_activation_harness.py`
- `data/round-644-external-campaign-owner-key-activation-evidence.json`
- `examples/round644_external_trust/evaluator-key-activation-request.json`
- `examples/round644_external_trust/evaluator-key-proof.json`
- `src/external_evaluator_key_activation.py`
- `build_external_evaluator_key_activation.py`
- `experiments/644_external_evaluator_key_activation_harness.py`
- `data/round-644-external-evaluator-key-activation-evidence.json`
- `examples/round644_external_trust/hardware-safety-key-activation-request.json`
- `examples/round644_external_trust/hardware-safety-key-proofs.json`
- `src/external_hardware_safety_key_activation.py`
- `build_external_hardware_safety_key_activation.py`
- `experiments/644_external_hardware_safety_key_activation_harness.py`
- `data/round-644-external-hardware-safety-key-activation-evidence.json`
- `examples/round644_external_trust/remote-environment-attestation-policy.json`
- `examples/round644_external_trust/remote-environment-attestation.json`
- `examples/round644_external_trust/remote-environment-attestation-signature.json`
- `src/remote_execution_environment_attestation.py`
- `build_remote_execution_environment_attestation.py`
- `experiments/644_remote_execution_environment_attestation_harness.py`
- `data/round-644-remote-execution-environment-attestation-evidence.json`
- `examples/round644_external_trust/anti-fixture-provenance-witness-chain.json`
- `src/anti_fixture_provenance_witness_chain.py`
- `build_anti_fixture_provenance_witness_chain.py`
- `experiments/644_anti_fixture_provenance_witness_chain_harness.py`
- `data/round-644-anti-fixture-provenance-witness-chain-evidence.json`
- `examples/round644_external_trust/trusted-external-training-run-manifest.json`
- `examples/round644_external_trust/trusted-external-training-run-signature.json`
- `src/trusted_external_training_run_intake.py`
- `build_trusted_external_training_run_intake.py`
- `experiments/644_trusted_external_training_run_intake_harness.py`
- `data/round-644-trusted-external-training-run-intake-evidence.json`
- `examples/round644_external_trust/trusted-eval-sim-hardware-evidence-bundle.json`
- `examples/round644_external_trust/trusted-evidence-track-proofs.json`
- `src/trusted_eval_sim_hardware_evidence_intake.py`
- `build_trusted_eval_sim_hardware_evidence_intake.py`
- `experiments/644_trusted_eval_sim_hardware_evidence_intake_harness.py`
- `data/round-644-trusted-eval-sim-hardware-evidence-intake-evidence.json`
- `examples/round644_external_trust/zero-code-trusted-evidence-journey.json`
- `src/zero_code_trusted_evidence_journey.py`
- `build_zero_code_trusted_evidence_journey.py`
- `experiments/644_zero_code_trusted_evidence_journey_harness.py`
- `data/round-644-zero-code-trusted-evidence-journey-evidence.json`
- `specs/round644_gate10_packaging_regression_contract.json`
- `experiments/644_packaging_regression_seal_harness.py`
- `data/round-644-complete-regression-junit.xml`
- `data/round-644-packaging-regression-seal-evidence.json`
- `data/round-644-external-evidence-trust-attestation-progress.json`

Gate 1 binds the Round 643 seal into an Ed25519-only external evidence trust policy
with four separated roles, two distinct future external-root owners, mandatory fresh
revocation status, and no repository self-anchor. Deterministic candidate fixtures
remain explicitly untrusted with zero verified external-root signatures. Quorum,
revocation, ownership, fingerprint, promotion, seal, and authority attacks fail
closed. Sixteen checks and test #457 pass. Evidence:
`b11a176fea9d0818162e80721fe3436e30b04d03f2134590118be3333eb1ec23`.

Gate 2 verifies campaign-owner proof of possession over an exact content-bound
activation request. The role, owner, Ed25519 key, fingerprint, validity interval,
nonce, and two-root quorum are immutable. Lineage, role, fingerprint, quorum,
attestation, origin, authority, and signature attacks fail closed. Sixteen checks and
test #458 pass. The repository fixture has 0/2 external-root attestations and remains
unactivated. Evidence:
`fa65851f8721b09d8b7cd77904ca89734935deb45dddbb787df8ab1b117e1099`.

Gate 3 binds an independently owned evaluator key to Gate 2 and verifies Ed25519 proof
of possession over exact request bytes. Campaign/evaluator owner collapse, lineage,
role, fingerprint, quorum, target authority, origin, and signature attacks fail
closed. Sixteen checks and test #459 pass. The request remains at 0/2 external-root
attestations with zero target openings and no production trust. Evidence:
`06f11928a7e4b4d4952057fe12c43f2d153a8ac3976ce23bf30765d5d39236db`.
# Active frontier

- [Round 664 virtual-xArm push hybrid dynamics plan](rounds/664_virtual_xarm_push_hybrid_dynamics_plan.md)
  — stopped at Gate 2 after 31/31 checks. The source is immutable and nonvisual,
  but its generic 4-D state/3-D action cannot be linked to an authoritative generator,
  so roles, targets, inference, and training remain unopened.
