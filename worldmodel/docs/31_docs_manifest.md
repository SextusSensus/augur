# Docs Manifest

This manifest records the documentation foundation currently present in the
`worldmodel` folder.

Audit date: 2026-08-08

## Folder Boundary

Implementation has restarted. Expected structure now includes `src/`,
`experiments/`, `data/`, and `docs/rounds/` in addition to the README and design
documentation.

## Manifest

| File | Purpose |
| --- | --- |
| `README.md` | High-level project framing and artifact map. |
| `docs/00_docs_index.md` | Reading order, grouped navigation, staged sequence, and current state. |
| `docs/01_project_foundation.md` | Project identity, math/physics grounding, uses, and completion standard. |
| `docs/02_build_roadmap.md` | Phased path from specification to frontier-style evaluation. |
| `docs/03_reference_bar.md` | Current frontier reference families and capability expectations. |
| `docs/04_evaluation_matrix.md` | Capability proof obligations and completion gate. |
| `docs/05_core_contracts.md` | Stable worldmodel contract requirements. |
| `docs/06_gauntlet_protocol.md` | Prompt/harness protocol and anti-cheating rules. |
| `docs/07_first_implementation_plan.md` | First coding round plan for core contracts. |
| `docs/08_milestone_checklist.md` | Milestone status and not-complete conditions. |
| `docs/09_architecture_decisions.md` | Accepted architecture decisions, including Python for Round 1 contracts. |
| `docs/10_glossary.md` | Project terminology. |
| `docs/11_source_provenance.md` | Source links behind the reference bar. |
| `docs/12_model_requirements.md` | Explicit model requirements. |
| `docs/13_traceability_map.md` | Requirement-to-evidence traceability. |
| `docs/14_canonical_scenarios.md` | Reusable future harness scenarios. |
| `docs/15_metrics_and_baselines.md` | Metrics, baselines, and claim strength levels. |
| `docs/16_minimum_viable_model_slice.md` | First implementation slice and honest boundary. |
| `docs/rounds/660_cross_task_aloha_insertion_transfer_plan.md` | Sealed cross-task transfer, independent-calibration, negative-transfer detection, and conditional-adaptation gauntlet. |
| `docs/rounds/661_real_franka_cross_embodiment_dynamics_plan.md` | Active real-Franka source qualification, typed cross-embodiment dynamics, transfer, adaptation, and held-out evaluation gauntlet. |
| `docs/17_evidence_ledger.md` | Evidence recording standard. |
| `docs/18_design_risk_register.md` | Failure modes, warning signs, and mitigations. |
| `docs/19_architecture_blueprint.md` | Intended system layers and ownership boundaries. |
| `docs/20_ready_to_code_checklist.md` | Gate for safely restarting Round 1. |
| `docs/21_round_01_gauntlet_prompt.md` | Prompt template for Round 1 implementation. |
| `docs/22_frontier_comparison_protocol.md` | Frontier comparison and source-refresh protocol. |
| `docs/23_current_state_audit.md` | Timestamped audit of current implementation and evidence state. |
| `docs/24_round_02_math_physics_plan.md` | Round 2 plan for grounded quantities and constraints. |
| `docs/25_round_03_planning_counterfactual_plan.md` | Round 3 plan for candidate futures and plan revision. |
| `docs/26_round_04_physical_virtual_transfer_plan.md` | Round 4 plan for physical/virtual transfer. |
| `docs/27_round_05_collaboration_plan.md` | Round 5 plan for multi-actor collaboration. |
| `docs/28_round_06_frontier_evaluation_plan.md` | Round 6 plan for frontier-style evaluation and completion audit. |
| `docs/29_implementation_backlog.md` | Ordered implementation backlog. |
| `docs/30_implementation_handoff_brief.md` | Compact handoff for the next coding session. |
| `docs/31_docs_manifest.md` | This manifest. |
| `docs/32_assumptions_and_open_questions.md` | Accepted assumptions, open questions, and architecture-changing decisions. |
| `docs/33_docs_change_control.md` | Rules for future docs edits and when docs-only work should stop. |
| `docs/34_research_paper.md` | Publication-grade working manuscript for the concept, formal method, experiments, and evidence. |
| `docs/35_build_and_training_specification.md` | Detailed specification of what must be built and trained, with data, curriculum, evaluation, and deployment gates. |
| `docs/36_self_service_training_platform.md` | Self-service training, open dataset, validation, evaluation, packaging, and ecosystem specification. |
| `docs/37_post_audit_implementation_roadmap.md` | Continued build sequence based on the Round 06 gap audit. |
| `src/contracts.py` | Canonical validated Round 01 contract implementation. |
| `src/__init__.py` | Public contract exports. |
| `experiments/01_contracts_harness.py` | Reproducible Round 01 Gauntlet harness. |
| `data/round-01-contracts.json` | Machine-readable Round 01 evidence. |
| `docs/rounds/01_contracts.md` | Round 01 critic review, acceptance, and limitations. |
| `src/grounding.py` | Round 02 quantities, constraints, uncertainty effects, and deterministic transitions. |
| `experiments/02_grounding_harness.py` | Reproducible Round 02 Gauntlet harness and baseline. |
| `data/round-02-grounding.json` | Machine-readable Round 02 evidence. |
| `docs/rounds/02_grounding.md` | Round 02 critic review, acceptance, and limitations. |
| `src/planning.py` | Round 03 candidate futures, scoring, rejection, dominance, and revision. |
| `experiments/03_planning_harness.py` | Reproducible Round 03 Gauntlet harness and baselines. |
| `data/round-03-planning.json` | Machine-readable Round 03 evidence. |
| `docs/rounds/03_planning.md` | Round 03 critic review, acceptance, and limitations. |
| `src/adapters.py` | Round 04 structured physical/virtual input and action-output adapters. |
| `experiments/04_transfer_harness.py` | Reproducible Round 04 transfer and boundary harness. |
| `data/round-04-transfer.json` | Machine-readable Round 04 evidence. |
| `docs/rounds/04_transfer.md` | Round 04 critic review, acceptance, and limitations. |
| `src/collaboration.py` | Round 05 work graphs, assignments, conflicts, handoffs, and revision. |
| `experiments/05_collaboration_harness.py` | Reproducible Round 05 collaboration and baseline harness. |
| `data/round-05-collaboration.json` | Machine-readable Round 05 evidence. |
| `docs/rounds/05_collaboration.md` | Round 05 critic review, acceptance, and limitations. |
| `experiments/06_completion_audit.py` | Reproducible regression, requirement, and evaluation-matrix audit. |
| `data/round-06-completion-audit.json` | Machine-readable Round 06 audit and non-completion evidence. |
| `docs/rounds/06_completion_audit.md` | Round 06 decision, gap report, critic note, and next work. |
| `src/datasets.py` | Round 07 trajectory/embodiment/manifest contracts, split logic, checksums, persistence, and replay. |
| `src/benchmarks.py` | Deterministic reach/push generation and shared baseline evaluation. |
| `experiments/07_dataset_harness.py` | Round 07 adversarial data, replay, and baseline harness. |
| `data/round-07-dataset.json` | Machine-readable Round 07 evidence. |
| `data/round-07-planar-v0_1/` | Frozen trajectory records, manifest, and dataset card. |
| `docs/rounds/07_dataset_benchmark_replay.md` | Round 07 equations, evidence, acceptance, and limitations. |
| `src/learning.py` | Round 08 tensorization, residual fitting, evaluation, and checkpoint implementation. |
| `configs/round08_residual.json` | Reproducible training candidates, metrics, forbidden features, and pass bars. |
| `experiments/08_learned_dynamics_harness.py` | Split-isolated learned dynamics and anti-cheating harness. |
| `checkpoints/round-08-residual-v0_1.json` | Selected 34-parameter checkpoint with dataset lineage. |
| `data/round-08-learned-dynamics.json` | Machine-readable Round 08 training and evaluation evidence. |
| `docs/rounds/08_learned_dynamics.md` | Round 08 equations, results, critic note, and next proof. |
| `src/probabilistic.py` | Episode-bootstrap ensemble, conformal calibration, shift detection, autoregressive rollout, and checkpointing. |
| `src/belief.py` | Structured observation/history belief fusion and execution dispositions. |
| `configs/round09_probabilistic.json` | Round 09 ensemble, calibration, rollout, shift, and pass thresholds. |
| `experiments/09_probabilistic_rollout_harness.py` | Round 09 multi-step, calibration, shift, belief, and artifact harness. |
| `checkpoints/round-09-ensemble-v0_1.json` | Nine-member calibrated ensemble checkpoint with dataset lineage. |
| `data/round-09-probabilistic-rollout.json` | Machine-readable Round 09 evidence. |
| `docs/rounds/09_probabilistic_rollout.md` | Round 09 method, results, failure boundary, and critic note. |
| `src/control.py` | Learned-model beam MPC, analytical search ablation, hidden-dynamics environment, baselines, and closed-loop evaluation. |
| `configs/round10_mpc.json` | Frozen Round 10 planner, baseline, execution, and acceptance configuration. |
| `experiments/10_model_based_planning_harness.py` | Round 10 candidates, closed-loop baselines, recovery, safety, shift, and counterfactual harness. |
| `data/round-10-model-based-planning.json` | Machine-readable Round 10 planning evidence. |
| `docs/rounds/10_model_based_planning.md` | Round 10 method, results, ablation, limitations, and next proof. |
| `src/transfer.py` | Round 11 benchmark, conditioned transfer model, checkpointing, and external process adapter. |
| `configs/round11_transfer.json` | Frozen Round 11 transfer and acceptance configuration. |
| `experiments/11_cross_embodiment_transfer_harness.py` | Round 11 dataset, transfer, adaptation, isolation, and adversarial harness. |
| `data/round-11-cross-embodiment-transfer.json` | Machine-readable Round 11 evidence. |
| `docs/rounds/11_cross_embodiment_transfer.md` | Round 11 method, results, negative evidence, limitations, and next proof. |
| `src/platform.py` | Round 12 strict project validation, recipe orchestration, evaluation gates, and package export. |
| `train.py` | Configuration-only local training CLI over the shared engine. |
| `schemas/training_project.schema.json` | Public Round 12 JSON project schema. |
| `recipes/structured_transfer_residual_ridge_v1.json` | Versioned supported recipe and capability boundary. |
| `configs/round12_self_service.json` | Reproducible Round 12 training project. |
| `experiments/12_self_service_training_harness.py` | Round 12 end-to-end, reproduction, refusal, and eligibility harness. |
| `data/round-12-self-service-training.json` | Machine-readable Round 12 evidence. |
| `docs/rounds/12_self_service_training.md` | Round 12 method, package, evidence, limits, and next proof. |
| `runtime/independent_runtime.py` | Standalone package-verifying inference, planning, safety, telemetry, and rollback service. |
| `src/runtime.py` | Round 13 process client and protocol constants. |
| `simulators/pybullet_planar_bridge.py` | Standalone third-party PyBullet planar integration. |
| `configs/round13_runtime.json` | Round 13 latency, memory, execution, safety, and transfer gates. |
| `experiments/13_virtual_runtime_harness.py` | Round 13 shadow/active, PyBullet, fault, integrity, and rollback Gauntlet. |
| `data/round-13-virtual-runtime.json` | Machine-readable Round 13A evidence. |
| `docs/rounds/13_virtual_runtime_deployment.md` | Round 13A method, results, failure history, limitations, and remaining gate. |
| `configs/round14_broad_evaluation.json` | Frozen multi-seed, confidence, baseline, ablation, and safety thresholds. |
| `experiments/14_broad_evaluation_harness.py` | Round 14 fresh-seed, all-embodiment, PyBullet, ablation, safety, and completion audit. |
| `data/round-14-broad-evaluation.json` | Per-seed and per-trial Round 14 machine evidence. |
| `docs/rounds/14_broad_evaluation.md` | Round 14 methods, statistics, frontier refresh, limits, and updated claim tier. |
| `src/belief_learning.py` | Learned temporal structured-state estimator, calibration, online features, and artifact validation. |
| `configs/round15_belief.json` | Frozen Round 15 model, corruption, calibration, and acceptance configuration. |
| `experiments/15_learned_belief_harness.py` | Round 15 leakage, inference, calibration, decision, closed-loop, reproduction, and malformed-artifact tests. |
| `checkpoints/round-15-belief-ensemble-v0_1.json` | Round 15 calibrated seven-member ensemble checkpoint. |
| `data/round-15-learned-belief.json` | Complete Round 15 machine-readable evidence. |
| `docs/rounds/15_learned_belief.md` | Round 15 methods, results, negative findings, accepted claim, and limits. |
| `configs/round16_integration.json` | Pre-registered Round 16 external-query and shared-coordination gates. |
| `docs/rounds/16_external_ai_multi_actor_plan.md` | Round 16 protocol, fair baselines, metrics, claim boundary, and implementation decision. |
| `runtime/reasoning_service.py` | Process-external advisory consequence-query facade. |
| `src/integration.py` | Reasoning client, audit verification, and revisioned shared-state store. |
| `experiments/16_external_ai_multi_actor_harness.py` | Round 16 external outcome, coordination, handoff, replay, and refusal Gauntlet. |
| `data/round-16-external-ai-multi-actor.json` | Per-query and per-episode Round 16 machine evidence. |
| `docs/rounds/16_external_ai_multi_actor.md` | Round 16 methods, results, critic, accepted claim, and limits. |
| `configs/round17_learned_collaboration.json` | Frozen Round 17 graph, training, baseline, ablation, and acceptance configuration. |
| `docs/rounds/17_learned_collaboration_plan.md` | Round 17 learned-collaboration question, dataset, models, comparators, gates, and claim boundary. |
| `src/collaboration_learning.py` | Synthetic graph generator, pairwise rankers, execution simulator, and checkpoint validation. |
| `experiments/17_learned_collaboration_harness.py` | Round 17 split, selection, held-out execution, ablation, reproduction, and artifact Gauntlet. |
| `checkpoints/round-17-collaboration-v0_1.json` | Selected compact Round 17 assignment ranker. |
| `data/round-17-learned-collaboration.json` | Per-model, seed, policy, graph, and ablation Round 17 evidence. |
| `docs/rounds/17_learned_collaboration.md` | Round 17 methods, results, critic, accepted claim, and unresolved broad gap. |
| `configs/round18_external_onboarding.json` | Frozen Round 18 unit, provenance, equivalence, training, and refusal gates. |
| `docs/rounds/18_external_dataset_onboarding_plan.md` | Round 18 source boundary, mapping workflow, comparisons, gates, negative cases, and claim limit. |
| `schemas/tabular_trajectory_mapping.schema.json` | Public strict tabular field/unit/value mapping schema. |
| `src/converters.py` | Declarative CSV conversion, unit handling, provenance checks, canonical construction, and report generation. |
| `convert_dataset.py` | Round 18 no-code conversion CLI. |
| `experiments/18_external_dataset_onboarding_harness.py` | Round 18 equivalence, determinism, CLI, training, relocation, and refusal Gauntlet. |
| `data/round-18-external-dataset-onboarding.json` | Complete Round 18 conversion and integration evidence. |
| `docs/rounds/18_external_dataset_onboarding.md` | Round 18 methods, exactness finding, results, critic, and independent-evidence boundary. |
| `configs/round19_independent_structured_data.json` | Pinned Round 19 source, split, model selection, and output configuration. |
| `requirements-external-data.txt` | Pinned optional Parquet dependency for external structured-data onboarding. |
| `requirements-experiments.txt` | Consolidated pinned dependencies for external-data and virtual-runtime Gauntlets. |
| `docs/rounds/19_independent_structured_data_plan.md` | Round 19 preregistered source, semantics, comparisons, gates, and claim boundary. |
| `src/lerobot_adapter.py` | Pinned LeRobot download, provenance, vector schema, temporal validation, and episode splitting. |
| `src/vector_dynamics.py` | Deterministic action-conditioned and action-ablated structured transition learners. |
| `experiments/19_independent_structured_data_harness.py` | Round 19 provenance, prediction, determinism, and refusal Gauntlet. |
| `data/round-19-independent-structured-data.json` | Machine-readable Round 19 evidence. |
| `checkpoints/round-19-vector-dynamics-v0_1.json` | Selected action-conditioned external-data model. |
| `docs/rounds/19_independent_structured_data.md` | Round 19 methods, held-out results, critic, and accepted boundary. |
| `schemas/onboarding_project.schema.json` | Generated Round 20 onboarding project contract. |
| `src/onboarding.py` | Guided template catalog, project validation, training, packaging, and verification. |
| `onboard.py` | Public Round 20 lifecycle CLI. |
| `docs/rounds/20_guided_onboarding_plan.md` | Preregistered automated and human onboarding gates. |
| `experiments/20_guided_onboarding_harness.py` | Hermetic two-workspace CLI, equivalence, relocation, and refusal Gauntlet. |
| `data/round-20-guided-onboarding.json` | Deterministic pilot-readiness evidence. |
| `docs/rounds/20_guided_onboarding.md` | Round 20 result, package contract, critic, and human-gate boundary. |
| `docs/rounds/20_fresh_user_pilot.md` | Independent participant commands, comprehension check, and evidence form. |
| `configs/round21_safety_envelope.json` | Frozen digest-identified synthetic joint/force/proximity safety envelope. |
| `src/safety.py` | Structured safety contracts, predictive equations, fail-closed supervisor, latching, reset, and comparator. |
| `runtime/safety_service.py` | Independent JSON-lines Round 21 safety process. |
| `docs/rounds/21_structured_safety_supervisor_plan.md` | Round 21 preregistered equations, gates, comparators, and compliance boundary. |
| `experiments/21_structured_safety_supervisor_harness.py` | Current/predictive hazards, invalid inputs, latch/reset, oracle, and process Gauntlet. |
| `data/round-21-structured-safety.json` | Deterministic Round 21 safety evidence. |
| `docs/rounds/21_structured_safety_supervisor.md` | Round 21 results, standards context, critic, and HIL boundary. |
| `configs/round22_safety_io.json` | Frozen safety transport, acknowledgement latency, stuck-frame, and braking tolerance configuration. |
| `src/safety_io.py` | Controller frame validation, gateway dispatch, stop ownership, acknowledgement, stuck, and braking monitors. |
| `simulators/safety_hil_emulator.py` | Independent software controller/plant and fault emulator. |
| `docs/rounds/22_safety_io_emulated_hil_plan.md` | Round 22 preregistered interfaces, fault matrix, gates, and physical boundary. |
| `experiments/22_safety_io_emulated_hil_harness.py` | Nominal, transport, channel, acknowledgement, braking, mixed-trace, and reproducibility Gauntlet. |
| `data/round-22-safety-io-emulated-hil.json` | Deterministic Round 22 evidence. |
| `docs/rounds/22_safety_io_emulated_hil.md` | Round 22 results, safety ownership, critic, and physical-HIL boundary. |
| `src/sequence_dynamics.py` | Round 23 agent/environment autoregression, strict rollout API, selection, and diagnostics. |
| `configs/round23_external_long_horizon.json` | Frozen Round 23 horizons, ridge candidates, action tests, and outputs. |
| `experiments/23_external_long_horizon_harness.py` | Round 23 leakage, comparator, shuffle, counterfactual, refusal, and reproduction Gauntlet. |
| `checkpoints/round-23-sequence-dynamics-v0_1.json` | Selected Round 23 conditioned and action-ablated sequence models. |
| `data/round-23-external-long-horizon.json` | Complete machine-readable Round 23 evidence. |
| `docs/rounds/23_external_long_horizon_reasoning_plan.md` | Preregistered Round 23 question, information boundary, gates, and limits. |
| `docs/rounds/23_external_long_horizon_reasoning.md` | Round 23 results, drift finding, critic, and accepted boundary. |
| `src/multi_horizon_dynamics.py` | Round 24 direct endpoint models, leverage scale, and split-conformal calibration. |
| `configs/round24_multi_horizon_uncertainty.json` | Frozen Round 24 partitions, horizons, candidates, calibration, and outputs. |
| `experiments/24_multi_horizon_uncertainty_harness.py` | Round 24 comparison, calibration, leakage, refusal, and deterministic Gauntlet. |
| `checkpoints/round-24-multi-horizon-v0_1.json` | Selected Round 24 horizon-specific models and calibration values. |
| `data/round-24-multi-horizon-uncertainty.json` | Complete machine-readable Round 24 evidence. |
| `docs/rounds/24_multi_horizon_uncertainty_plan.md` | Preregistered Round 24 hypotheses, gates, and claim boundary. |
| `docs/rounds/24_multi_horizon_uncertainty.md` | Round 24 endpoint, uncertainty, negative, reproducibility, and critic report. |
| `src/risk_uncertainty.py` | Round 25 ensemble/local/learned risk scales, calibration, coverage, and selective-risk metrics. |
| `configs/round25_discriminative_uncertainty.json` | Frozen Round 25 partitions, candidates, shift thresholds, gates, and outputs. |
| `experiments/25_discriminative_uncertainty_harness.py` | Round 25 risk selection, target-valid tail, refusal, regression, and reproduction Gauntlet. |
| `checkpoints/round-25-risk-uncertainty-v0_1.json` | Round 25 base model, ensemble, selected local method, and calibration artifact. |
| `data/round-25-discriminative-uncertainty.json` | Complete machine-readable 9/10 failed Round 25 evidence. |
| `docs/rounds/25_discriminative_uncertainty_plan.md` | Preregistered Round 25 question, six-way boundary, metrics, gates, and limits. |
| `docs/rounds/25_discriminative_uncertainty.md` | Round 25 strong ranking result, failed shift hypothesis, critic, and no-claim boundary. |
| `simulators/pybullet_planar_bridge.py` | Backward-compatible Round 26 mass, friction, damping, geometry, latency, and gain controls over the existing bridge. |
| `src/mechanism_reasoning.py` | Round 26 external episode generation, structured context, direct models, strict inference, and mechanism metrics. |
| `configs/round26_latent_mechanism_reasoning.json` | Frozen Round 26 episode counts, horizon, candidates, calibration, and outputs. |
| `experiments/26_latent_mechanism_reasoning_harness.py` | Round 26 paired mechanism, context/oracle, uncertainty, refusal, reproduction, and regression Gauntlet. |
| `checkpoints/round-26-mechanism-reasoning-v0_1.json` | Failed-round context, ablated, oracle, and uncertainty artifacts retained for diagnosis. |
| `data/round-26-latent-mechanism-reasoning.json` | Complete machine-readable 4/10 failed Round 26 evidence. |
| `docs/rounds/26_latent_mechanism_reasoning_plan.md` | Preregistered Round 26 mechanism, context, information, metrics, gates, and limits. |
| `docs/rounds/26_latent_mechanism_reasoning.md` | Round 26 mechanism audit, model/uncertainty negatives, critic, and redesign boundary. |
| `simulators/pybullet_mechanism_bridge.py` | Round 27 gravity/support/persistent-velocity/contact-force research bridge. |
| `src/mechanism_substrate.py` | Round 27 matched trials, strict client, phase metrics, and trace validation. |
| `configs/round27_mechanism_substrate.json` | Frozen Round 27 seeds, effect threshold, energy boundary, and output. |
| `experiments/27_mechanism_substrate_harness.py` | Round 27 450-trial mechanism, direction, telemetry, refusal, and reproduction Gauntlet. |
| `data/round-27-mechanism-substrate.json` | Complete machine-readable 8/10 failed Round 27 evidence. |
| `docs/rounds/27_mechanism_valid_physics_substrate_plan.md` | Preregistered Round 27 physical contract, contrasts, metrics, gates, and limits. |
| `docs/rounds/27_mechanism_valid_physics_substrate.md` | Round 27 five-mechanism acceptance, mass/damping negatives, and learning boundary. |
| `src/context_mechanism_model.py` | Round 28 external context episodes, strict inference, matched ridge models, leverage, and unit-aware metrics. |
| `configs/round28_context_mechanism_identification.json` | Frozen Round 28 source/heldout counts, horizon, candidates, uncertainty, and outputs. |
| `experiments/28_context_mechanism_harness.py` | Round 28 context/ablation/oracle, calibration, refusal, reproduction, and exterior-regime Gauntlet. |
| `checkpoints/round-28-context-mechanism-v0_1.json` | Failed Round 28 models and uncertainty artifacts retained for diagnosis. |
| `data/round-28-context-mechanism-identification.json` | Complete machine-readable 5/10 failed Round 28 evidence. |
| `docs/rounds/28_context_mechanism_identification_plan.md` | Preregistered Round 28 information boundary, regimes, models, uncertainty, gates, and limits. |
| `docs/rounds/28_context_mechanism_identification.md` | Round 28 catastrophic extrapolation, uncertainty contrast, critic, and no-claim boundary. |
| `src/bounded_prediction.py` | Round 29 physical envelope, leverage threshold, explicit statuses, strict fallback, and identity validation. |
| `configs/round29_bounded_prediction.json` | Frozen Round 29 envelope, catastrophic thresholds, Round 28 lineage, and output. |
| `experiments/29_bounded_prediction_harness.py` | Round 29 replay, comparator, containment, risk, refusal, and deterministic Gauntlet. |
| `data/round-29-bounded-prediction.json` | Complete machine-readable 8/10 failed Round 29 evidence. |
| `docs/rounds/29_bounded_prediction_abstention_plan.md` | Preregistered Round 29 threshold provenance, dispatch contract, gates, and limits. |
| `docs/rounds/29_bounded_prediction_abstention.md` | Round 29 full containment, velocity negatives, support critique, and next authority boundary. |

## Next Expected Change

Preregister quantity-specific authority: bounded learned position may dispatch
when validated, while velocity independently falls back unless it clears its
own baseline gate. Replace ill-conditioned raw leverage with reduced,
dimensionally meaningful source support. Audit mass separately under force control and
damping under a low-friction short-coast protocol. In parallel, conduct the fresh-user pilot on the
independently sourced data path. Complete Round 13B only with an independently
safety-owned hardware-in-the-loop or real-robot path; do not infer physical
readiness from simulated success.
# Round 30 artifacts

## Round 42 artifacts

- `configs/round42_probabilistic_contact.json`
- `src/contact_model.py`
- `checkpoints/round-42-probabilistic-contact-v0_1.json`
- `experiments/42_probabilistic_contact_harness.py`
- `data/round-42-probabilistic-contact.json`
- `docs/rounds/42_probabilistic_contact_model_plan.md`
- `docs/rounds/42_probabilistic_contact.md`

## Round 43 artifacts

- `configs/round43_contact_occurrence_authority.json`
- `src/contact_occurrence_contract.py`
- `experiments/43_contact_occurrence_authority_harness.py`
- `data/round-43-contact-occurrence-authority.json`
- `docs/rounds/43_contact_occurrence_authority_plan.md`
- `docs/rounds/43_contact_occurrence_authority.md`

## Round 44 artifacts

- `configs/round44_shared_state_contact_integration.json`
- `experiments/44_shared_state_contact_integration_harness.py`
- `data/round-44-shared-state-contact-integration.json`
- `docs/rounds/44_shared_state_contact_integration_plan.md`
- `docs/rounds/44_shared_state_contact_integration.md`

## Round 45 artifacts

- `configs/round45_action_conditioned_velocity.json`
- `src/action_velocity_model.py`
- `checkpoints/round-45-action-velocity-v0_1.json`
- `experiments/45_action_conditioned_velocity_harness.py`
- `data/round-45-action-conditioned-velocity.json`
- `docs/rounds/45_action_conditioned_velocity_plan.md`
- `docs/rounds/45_action_conditioned_velocity.md`

## Round 46 artifacts

- `configs/round46_joint_physical_forecast.json`
- `src/joint_physical_forecast.py`
- `experiments/46_joint_physical_forecast_harness.py`
- `data/round-46-joint-physical-forecast.json`
- `docs/rounds/46_joint_physical_forecast_plan.md`
- `docs/rounds/46_joint_physical_forecast.md`

## Round 47 artifacts

- `configs/round47_receding_horizon_rollout.json`
- `experiments/47_receding_horizon_rollout_harness.py`
- `data/round-47-receding-horizon-rollout.json`
- `docs/rounds/47_receding_horizon_rollout_plan.md`
- `docs/rounds/47_receding_horizon_rollout.md`

## Round 48 artifacts

- `configs/round48_temporal_support_dispatch.json`
- `src/temporal_support.py`
- `experiments/48_temporal_support_dispatch_harness.py`
- `data/round-48-temporal-support-dispatch.json`
- `docs/rounds/48_temporal_support_dispatch_plan.md`
- `docs/rounds/48_temporal_support_dispatch.md`

## Round 49 artifacts

- `configs/round49_quantity_temporal_dispatch.json`
- `src/quantity_temporal_dispatch.py`
- `experiments/49_quantity_temporal_dispatch_harness.py`
- `data/round-49-quantity-temporal-dispatch.json`
- `docs/rounds/49_quantity_temporal_dispatch_plan.md`
- `docs/rounds/49_quantity_temporal_dispatch.md`

## Round 50 artifacts

- `configs/round50_multitransition_substrate.json`
- `src/temporal_transition_substrate.py`
- `experiments/50_multitransition_substrate_harness.py`
- `data/round-50-multitransition-substrate.json`
- `docs/rounds/50_multitransition_substrate_plan.md`
- `docs/rounds/50_multitransition_substrate.md`

## Round 51 artifacts

- `configs/round51_temporal_transition_model.json`
- `src/temporal_transition_model.py`
- `checkpoints/round-51-temporal-transition-v0_1.json`
- `experiments/51_temporal_transition_model_harness.py`
- `data/round-51-temporal-transition-model.json`
- `docs/rounds/51_temporal_transition_model_plan.md`
- `docs/rounds/51_temporal_transition_model.md`

## Round 41 artifacts

- `configs/round41_force_bearing_contact.json`
- `src/force_contact.py`
- `experiments/41_force_bearing_contact_harness.py`
- `data/round-41-force-bearing-contact.json`
- `docs/rounds/41_force_bearing_contact_plan.md`
- `docs/rounds/41_force_bearing_contact.md`

## Round 40 artifacts

- `configs/round40_contact_substrate.json`
- `src/contact_substrate.py`
- `experiments/40_contact_substrate_harness.py`
- `data/round-40-contact-substrate.json`
- `docs/rounds/40_contact_identification_substrate_plan.md`
- `docs/rounds/40_contact_identification_substrate.md`

## Round 39 artifacts

- `configs/round39_unified_state_contract.json`
- `src/unified_state_model.py`
- `checkpoints/round-39-unified-position-v0_1.json`
- `experiments/39_unified_state_contract_harness.py`
- `data/round-39-unified-state-contract.json`
- `docs/rounds/39_unified_state_contract_plan.md`
- `docs/rounds/39_unified_state_contract.md`

## Round 38 artifacts

- `configs/round38_authoritative_physics_velocity.json`
- `src/authoritative_physics.py`
- `experiments/38_authoritative_physics_velocity_harness.py`
- `data/round-38-authoritative-physics-velocity.json`
- `docs/rounds/38_authoritative_physics_velocity_plan.md`
- `docs/rounds/38_authoritative_physics_velocity.md`

## Round 37 artifacts

- `configs/round37_conditional_velocity_authority.json`
- `src/conditional_velocity.py`
- `experiments/37_conditional_velocity_authority_harness.py`
- `data/round-37-conditional-velocity-authority.json`
- `docs/rounds/37_conditional_velocity_authority_plan.md`
- `docs/rounds/37_conditional_velocity_authority.md`

## Round 36 artifacts

- `configs/round36_mechanism_heldout_velocity.json`
- `src/robust_velocity_selection.py`
- `checkpoints/round-36-mechanism-robust-velocity-v0_1.json`
- `experiments/36_mechanism_heldout_velocity_harness.py`
- `data/round-36-mechanism-heldout-velocity.json`
- `docs/rounds/36_mechanism_heldout_velocity_plan.md`
- `docs/rounds/36_mechanism_heldout_velocity.md`

## Round 35 artifacts

- `configs/round35_physics_residual_velocity.json`
- `src/physics_residual_velocity.py`
- `checkpoints/round-35-physics-residual-velocity-v0_1.json`
- `experiments/35_physics_residual_velocity_harness.py`
- `data/round-35-physics-residual-velocity.json`
- `docs/rounds/35_physics_residual_velocity_plan.md`
- `docs/rounds/35_physics_residual_velocity.md`

## Round 34 artifacts

- `configs/round34_velocity_substrate.json`
- `src/velocity_substrate.py`
- `experiments/34_velocity_substrate_harness.py`
- `data/round-34-velocity-substrate.json`
- `docs/rounds/34_velocity_identification_substrate_plan.md`
- `docs/rounds/34_velocity_identification_substrate.md`

## Round 33 artifacts

- `configs/round33_velocity_head.json`
- `src/velocity_head.py`
- `checkpoints/round-33-velocity-head-v0_1.json`
- `experiments/33_velocity_head_harness.py`
- `data/round-33-velocity-head.json`
- `docs/rounds/33_velocity_head_plan.md`
- `docs/rounds/33_velocity_head.md`

## Round 32 artifacts

- `configs/round32_partial_forecast.json`
- `src/partial_forecast.py`
- `experiments/32_partial_forecast_harness.py`
- `data/round-32-partial-forecast.json`
- `docs/rounds/32_partial_forecast_contract_plan.md`
- `docs/rounds/32_partial_forecast_contract.md`

## Round 31 artifacts

- `configs/round31_invariant_support.json`
- `src/invariant_support.py`
- `experiments/31_invariant_support_harness.py`
- `data/round-31-invariant-support.json`
- `docs/rounds/31_invariant_aware_support_plan.md`
- `docs/rounds/31_invariant_aware_support.md`

- `configs/round30_quantity_authority.json`
- `src/quantity_authority.py`
- `experiments/30_quantity_authority_harness.py`
- `data/round-30-quantity-authority.json`
- `docs/rounds/30_quantity_specific_authority_plan.md`
- `docs/rounds/30_quantity_specific_authority.md`

## Round 52 artifacts

- `configs/round52_teacher_forced_sequence_audit.json`
- `experiments/52_teacher_forced_sequence_audit_harness.py`
- `data/round-52-teacher-forced-sequence-audit.json`
- `docs/rounds/52_frozen_teacher_forced_sequence_audit_plan.md`
- `docs/rounds/52_frozen_teacher_forced_sequence_audit.md`

## Round 53 artifacts

- `configs/round53_object_state_recursive_rollout.json`
- `experiments/53_object_state_recursive_rollout_harness.py`
- `data/round-53-object-state-recursive-rollout.json`
- `docs/rounds/53_object_state_recursive_rollout_plan.md`
- `docs/rounds/53_object_state_recursive_rollout.md`

## Round 54 artifacts

- `src/conditional_impulse_model.py`
- `configs/round54_conditional_impulse_model.json`
- `checkpoints/round-54-conditional-impulse-v0_1.json`
- `experiments/54_conditional_impulse_model_harness.py`
- `data/round-54-conditional-impulse-model.json`
- `docs/rounds/54_conditional_impulse_model_plan.md`
- `docs/rounds/54_conditional_impulse_model.md`

## Round 55 artifacts

- `src/endogenous_history_adapter.py`
- `configs/round55_closed_endogenous_history_rollout.json`
- `checkpoints/round-55-endogenous-history-adapter-v0_1.json`
- `experiments/55_closed_endogenous_history_rollout_harness.py`
- `data/round-55-closed-endogenous-history-rollout.json`
- `docs/rounds/55_closed_endogenous_history_rollout_plan.md`
- `docs/rounds/55_closed_endogenous_history_rollout.md`

## Round 56 artifacts

- `configs/round56_counterfactual_action_ranking.json`
- `experiments/56_counterfactual_action_ranking_harness.py`
- `data/round-56-counterfactual-action-ranking.json`
- `docs/rounds/56_counterfactual_action_ranking_plan.md`
- `docs/rounds/56_counterfactual_action_ranking.md`

## Round 57 artifacts

- `src/causal_effect_adapter.py`
- `configs/round57_causal_effect_factorization.json`
- `checkpoints/round-57-causal-effect-adapter-v0_1.json`
- `experiments/57_causal_effect_factorization_harness.py`
- `data/round-57-causal-effect-factorization.json`
- `docs/rounds/57_causal_effect_factorization_plan.md`
- `docs/rounds/57_causal_effect_factorization.md`

## Round 58 artifacts

- `src/quantity_effect_adapter.py`
- `configs/round58_quantity_specific_effect_factorization.json`
- `checkpoints/round-58-quantity-effect-adapter-v0_1.json`
- `experiments/58_quantity_specific_effect_factorization_harness.py`
- `data/round-58-quantity-specific-effect-factorization.json`
- `docs/rounds/58_quantity_specific_effect_factorization_plan.md`
- `docs/rounds/58_quantity_specific_effect_factorization.md`

## Round 59 artifacts

- `src/paired_effect_classifier.py`
- `configs/round59_paired_effect_classifier.json`
- `checkpoints/round-59-paired-effect-classifiers-v0_1.json`
- `experiments/59_paired_effect_classifier_harness.py`
- `data/round-59-paired-effect-classifier.json`
- `docs/rounds/59_paired_effect_classifier_plan.md`
- `docs/rounds/59_paired_effect_classifier.md`

## Round 60 artifacts

- `src/reference_effect_contract.py`
- `configs/round60_reference_effect_invariant.json`
- `checkpoints/round-60-reference-effect-contract-v0_1.json`
- `experiments/60_reference_effect_invariant_harness.py`
- `data/round-60-reference-effect-invariant.json`
- `docs/rounds/60_reference_effect_invariant_plan.md`
- `docs/rounds/60_reference_effect_invariant.md`

## Round 61 artifacts

- `src/task_objective.py`
- `configs/round61_dimensioned_task_objective.json`
- `checkpoints/round-61-task-objective-v0_1.json`
- `experiments/61_dimensioned_task_objective_harness.py`
- `data/round-61-dimensioned-task-objective.json`
- `docs/rounds/61_dimensioned_task_objective_plan.md`
- `docs/rounds/61_dimensioned_task_objective.md`

## Round 62 artifacts

- `src/decision_regime.py`
- `configs/round62_decision_diversity_substrate.json`
- `checkpoints/round-62-objective-suite-v0_1.json`
- `experiments/62_decision_diversity_substrate_harness.py`
- `data/round-62-decision-diversity-substrate.json`
- `docs/rounds/62_decision_diversity_substrate_plan.md`
- `docs/rounds/62_decision_diversity_substrate.md`

## Round 63 artifacts

- `src/physical_decision_substrate.py`
- `configs/round63_richer_physical_decision_substrate.json`
- `experiments/63_richer_physical_decision_substrate_harness.py`
- `data/round-63-richer-physical-decision-substrate.json`
- `docs/rounds/63_richer_physical_decision_substrate_plan.md`
- `docs/rounds/63_richer_physical_decision_substrate.md`

## Round 64 artifacts

- `src/target_state_objective.py`
- `configs/round64_dimensioned_target_state_objective.json`
- `checkpoints/round-64-target-objective-suite-v0_1.json`
- `experiments/64_dimensioned_target_state_objective_harness.py`
- `data/round-64-dimensioned-target-state-objective.json`
- `docs/rounds/64_dimensioned_target_state_objective_plan.md`
- `docs/rounds/64_dimensioned_target_state_objective.md`

## Round 65 artifacts

- `src/physical_outcome_model.py`
- `configs/round65_goal_conditioned_predicted_selection.json`
- `checkpoints/round-65-physical-outcome-model-v0_1.json`
- `experiments/65_goal_conditioned_predicted_selection_harness.py`
- `data/round-65-goal-conditioned-predicted-selection.json`
- `docs/rounds/65_goal_conditioned_predicted_selection_plan.md`
- `docs/rounds/65_goal_conditioned_predicted_selection.md`

## Round 66 artifacts

- `src/no_interaction_adapter.py`
- `configs/round66_geometric_no_interaction_invariant.json`
- `checkpoints/round-66-no-interaction-contract-v0_1.json`
- `experiments/66_geometric_no_interaction_invariant_harness.py`
- `data/round-66-geometric-no-interaction-invariant.json`
- `docs/rounds/66_geometric_no_interaction_invariant_plan.md`
- `docs/rounds/66_geometric_no_interaction_invariant.md`

## Round 67 artifacts

- `src/planning_tree.py`
- `configs/round67_three_transition_planning_substrate.json`
- `experiments/67_three_transition_planning_substrate_harness.py`
- `data/round-67-three-transition-planning-substrate.json`
- `docs/rounds/67_three_transition_planning_substrate_plan.md`
- `docs/rounds/67_three_transition_planning_substrate.md`

## Round 68 artifacts

- `src/horizon_task_objective.py`
- `configs/round68_horizon_scale_task_contract.json`
- `checkpoints/round-68-horizon-task-suite-v0_1.json`
- `experiments/68_horizon_scale_task_contract_harness.py`
- `data/round-68-horizon-scale-task-contract.json`
- `docs/rounds/68_horizon_scale_task_contract_plan.md`
- `docs/rounds/68_horizon_scale_task_contract.md`

## Round 69 artifacts

- `src/recursive_authority.py`
- `configs/round69_recursive_authority_audit.json`
- `checkpoints/round-69-recursive-support-v0_1.json`
- `experiments/69_recursive_authority_audit_harness.py`
- `data/round-69-recursive-authority-audit.json`
- `docs/rounds/69_recursive_authority_audit_plan.md`
- `docs/rounds/69_recursive_authority_audit.md`

## Round 70 artifacts

- `src/sequential_transition_model.py`
- `configs/round70_complete_sequential_transition_model.json`
- `checkpoints/round-70-sequential-transition-model-v0_1.json`
- `experiments/70_complete_sequential_transition_model_harness.py`
- `data/round-70-complete-sequential-transition-model.json`
- `docs/rounds/70_complete_sequential_transition_model_plan.md`
- `docs/rounds/70_complete_sequential_transition_model.md`

## Round 71 artifacts

- `src/factorized_transition_model.py`
- `configs/round71_factorized_balanced_transition_model.json`
- `checkpoints/round-71-factorized-transition-model-v0_1.json`
- `experiments/71_factorized_balanced_transition_model_harness.py`
- `data/round-71-factorized-balanced-transition-model.json`
- `docs/rounds/71_factorized_balanced_transition_model_plan.md`
- `docs/rounds/71_factorized_balanced_transition_model.md`

## Round 72 artifacts

- `src/interaction_regime_model.py`
- `configs/round72_observable_interaction_regime_model.json`
- `checkpoints/round-72-interaction-regime-model-v0_1.json`
- `experiments/72_observable_interaction_regime_model_harness.py`
- `data/round-72-observable-interaction-regime-model.json`
- `docs/rounds/72_observable_interaction_regime_model_plan.md`
- `docs/rounds/72_observable_interaction_regime_model.md`

## Round 73 artifacts

- `src/temporal_contact_state_model.py`
- `configs/round73_observable_temporal_contact_state.json`
- `checkpoints/round-73-temporal-contact-state-model-v0_1.json`
- `experiments/73_observable_temporal_contact_state_harness.py`
- `data/round-73-observable-temporal-contact-state.json`
- `docs/rounds/73_observable_temporal_contact_state_plan.md`
- `docs/rounds/73_observable_temporal_contact_state.md`

## Round 74 artifacts

- `src/bounded_velocity_residual.py`
- `configs/round74_bounded_velocity_residual.json`
- `checkpoints/round-74-bounded-velocity-residual-v0_1.json`
- `experiments/74_bounded_velocity_residual_harness.py`
- `data/round-74-bounded-velocity-residual.json`
- `docs/rounds/74_bounded_velocity_residual_plan.md`
- `docs/rounds/74_bounded_velocity_residual.md`

## Round 75 artifacts

- `src/constrained_velocity_selection.py`
- `configs/round75_constrained_joint_velocity_selection.json`
- `checkpoints/round-75-constrained-velocity-residual-v0_1.json`
- `experiments/75_constrained_joint_velocity_selection_harness.py`
- `data/round-75-constrained-joint-velocity-selection.json`
- `docs/rounds/75_constrained_joint_velocity_selection_plan.md`
- `docs/rounds/75_constrained_joint_velocity_selection.md`

## Round 76 artifacts

- `src/closed_world_rollout.py`
- `configs/round76_closed_recursive_rollout.json`
- `experiments/76_closed_recursive_rollout_harness.py`
- `data/round-76-closed-recursive-rollout.json`
- `docs/rounds/76_closed_recursive_rollout_plan.md`
- `docs/rounds/76_closed_recursive_rollout.md`

## Round 77 artifacts

- `src/scheduled_closed_training.py`
- `configs/round77_scheduled_closed_state_training.json`
- `checkpoints/round-77-scheduled-closed-model-v0_1.json` (diagnostic only)
- `experiments/77_scheduled_closed_state_training_harness.py`
- `data/round-77-scheduled-closed-state-training.json`
- `docs/rounds/77_scheduled_closed_state_training_plan.md`
- `docs/rounds/77_scheduled_closed_state_training.md`

## Round 78 artifacts

- `configs/round78_iterative_on_policy_aggregation.json`
- `checkpoints/round-78-on-policy-model-v0_1.json` (diagnostic only)
- `experiments/78_iterative_on_policy_aggregation_harness.py`
- `data/round-78-iterative-on-policy-aggregation.json`
- `docs/rounds/78_iterative_on_policy_aggregation_plan.md`
- `docs/rounds/78_iterative_on_policy_aggregation.md`

## Round 79 artifacts

- `configs/round79_held_context_on_policy_selection.json`
- `checkpoints/round-79-held-context-selected-model-v0_1.json` (rollback)
- `experiments/79_held_context_on_policy_selection_harness.py`
- `data/round-79-held-context-on-policy-selection.json`
- `docs/rounds/79_held_context_on_policy_selection_plan.md`
- `docs/rounds/79_held_context_on_policy_selection.md`

## Round 80 artifacts

- `src/episode_physics_latent.py`
- `configs/round80_observable_episode_physics_latent.json`
- `experiments/80_observable_episode_physics_latent_harness.py`
- `data/round-80-observable-episode-physics-latent.json`
- `docs/rounds/80_observable_episode_physics_latent_plan.md`
- `docs/rounds/80_observable_episode_physics_latent.md`

## Round 81 artifacts

- `configs/round81_factorial_mechanism_dataset.json`
- `experiments/81_factorial_mechanism_dataset_harness.py`
- `data/round-81-factorial-mechanism-dataset.json`
- `docs/rounds/81_factorial_mechanism_dataset_plan.md`
- `docs/rounds/81_factorial_mechanism_dataset.md`

## Round 82 artifacts

- `src/calibration_probe.py`
- `configs/round82_causal_calibration_probe.json`
- `checkpoints/round-82-calibration-probe-v0_1.json`
- `experiments/82_causal_calibration_probe_harness.py`
- `data/round-82-causal-calibration-probe.json`
- `docs/rounds/82_causal_calibration_probe_plan.md`
- `docs/rounds/82_causal_calibration_probe.md`

## Round 83 artifacts

- `src/latent_conditioned_transition.py`
- `configs/round83_latent_conditioned_transition.json`
- `checkpoints/round-83-latent-conditioned-transition-v0_1.json` (diagnostic)
- `experiments/83_latent_conditioned_transition_harness.py`
- `data/round-83-latent-conditioned-transition.json`
- `docs/rounds/83_latent_conditioned_transition_plan.md`
- `docs/rounds/83_latent_conditioned_transition.md`

## Round 84 artifacts

- `src/factorized_latent_transition.py`
- `configs/round84_factorized_latent_transition.json`
- `checkpoints/round-84-factorized-latent-transition-v0_1.json`
- `experiments/84_factorized_latent_transition_harness.py`
- `data/round-84-factorized-latent-transition.json`
- `docs/rounds/84_factorized_latent_transition_plan.md`
- `docs/rounds/84_factorized_latent_transition.md`

## Round 85 artifacts

- `src/closed_factorized_rollout.py`
- `configs/round85_closed_post_probe_rollout.json`
- `experiments/85_closed_post_probe_rollout_harness.py`
- `data/round-85-closed-post-probe-rollout.json`
- `docs/rounds/85_closed_post_probe_rollout_plan.md`
- `docs/rounds/85_closed_post_probe_rollout.md`

## Round 86 artifacts

- `configs/round86_long_horizon_uncertainty.json`
- `experiments/86_long_horizon_uncertainty_harness.py`
- `data/round-86-long-horizon-uncertainty.json`
- `docs/rounds/86_long_horizon_uncertainty_plan.md`
- `docs/rounds/86_long_horizon_uncertainty.md`

## Round 87 artifacts

- `src/conservative_state_anchor.py`
- `configs/round87_conservative_state_anchoring.json`
- `checkpoints/round-87-conservative-anchor-v0_1.json`
- `experiments/87_conservative_state_anchoring_harness.py`
- `data/round-87-conservative-state-anchoring.json`
- `docs/rounds/87_conservative_state_anchoring_plan.md`
- `docs/rounds/87_conservative_state_anchoring.md`

## Round 88 artifacts

- `src/terminal_program_objective.py`
- `configs/round88_uncertainty_aware_program_ranking.json`
- `checkpoints/round-88-program-ranker-v0_1.json` (diagnostic only)
- `experiments/88_uncertainty_aware_program_ranking_harness.py`
- `data/round-88-uncertainty-aware-program-ranking.json`
- `docs/rounds/88_uncertainty_aware_program_ranking_plan.md`
- `docs/rounds/88_uncertainty_aware_program_ranking.md`

## Round 89 artifacts

- `src/program_outcome_model.py`
- `configs/round89_program_outcome_correction.json`
- `checkpoints/round-89-program-outcome-v0_1.json` (diagnostic only)
- `experiments/89_program_outcome_correction_harness.py`
- `data/round-89-program-outcome-correction.json`
- `docs/rounds/89_program_outcome_correction_plan.md`
- `docs/rounds/89_program_outcome_correction.md`

## Round 90 artifacts

- `src/ordered_program_outcome.py`
- `configs/round90_ordered_factorized_program_outcome.json`
- `checkpoints/round-90-ordered-factorized-program-outcome-v0_1.json` (diagnostic)
- `experiments/90_ordered_factorized_program_outcome_harness.py`
- `data/round-90-ordered-factorized-program-outcome.json`
- `docs/rounds/90_ordered_factorized_program_outcome_plan.md`
- `docs/rounds/90_ordered_factorized_program_outcome.md`

## Round 91 artifacts

- `src/pairwise_program_ranker.py`
- `configs/round91_antisymmetric_pairwise_ranking.json`
- `checkpoints/round-91-antisymmetric-pairwise-ranker-v0_1.json` (diagnostic)
- `experiments/91_antisymmetric_pairwise_ranking_harness.py`
- `data/round-91-antisymmetric-pairwise-ranking.json`
- `docs/rounds/91_antisymmetric_pairwise_ranking_plan.md`
- `docs/rounds/91_antisymmetric_pairwise_ranking.md`

## Round 92 artifacts

- `src/causal_intervention_ranker.py`
- `configs/round92_causal_intervention_ranking.json`
- `checkpoints/round-92-causal-intervention-ranker-v0_1.json` (diagnostic)
- `experiments/92_causal_intervention_ranking_harness.py`
- `data/round-92-causal-intervention-ranking.json`
- `docs/rounds/92_causal_intervention_ranking_plan.md`
- `docs/rounds/92_causal_intervention_ranking.md`

## Round 93 artifacts

- `src/dimensioned_mechanism_ranker.py`
- `configs/round93_dimensioned_mechanism_bottleneck.json`
- `checkpoints/round-93-dimensioned-mechanism-ranker-v0_1.json` (diagnostic)
- `experiments/93_dimensioned_mechanism_bottleneck_harness.py`
- `data/round-93-dimensioned-mechanism-bottleneck.json`
- `docs/rounds/93_dimensioned_mechanism_bottleneck_plan.md`
- `docs/rounds/93_dimensioned_mechanism_bottleneck.md`

## Round 94 artifacts

- `src/authority_selector.py`
- `configs/round94_authority_constrained_selection.json`
- `checkpoints/round-94-authority-constrained-ranker-v0_1.json` (accepted
  offline fixed-candidate authority)
- `experiments/94_authority_constrained_selection_harness.py`
- `data/round-94-authority-constrained-selection.json`
- `docs/rounds/94_authority_constrained_selection_plan.md`
- `docs/rounds/94_authority_constrained_selection.md`

## Round 95 artifacts

- `src/receding_horizon_controller.py`
- `src/planar_dispatch_supervisor.py`
- `configs/round95_receding_horizon_execution.json`
- `checkpoints/round-95-receding-horizon-controller-v0_1.json` (diagnostic)
- `experiments/95_receding_horizon_execution_harness.py`
- `data/round-95-receding-horizon-execution.json`
- `docs/rounds/95_receding_horizon_execution_plan.md`
- `docs/rounds/95_receding_horizon_execution.md`

## Round 96 artifacts

- `src/state_cost_to_go.py`
- `configs/round96_state_conditioned_cost_to_go.json`
- `checkpoints/round-96-state-cost-to-go-v0_1.json` (diagnostic)
- `experiments/96_state_conditioned_cost_to_go_harness.py`
- `data/round-96-state-conditioned-cost-to-go.json`
- `docs/rounds/96_state_conditioned_cost_to_go_plan.md`
- `docs/rounds/96_state_conditioned_cost_to_go.md`

## Round 97 artifacts

- `src/factorized_state_terminal_outcome.py`
- `configs/round97_factorized_state_terminal_outcome.json`
- `checkpoints/round-97-factorized-state-terminal-outcome-v0_1.json` (diagnostic)
- `experiments/97_factorized_state_terminal_outcome_harness.py`
- `data/round-97-factorized-state-terminal-outcome.json`
- `docs/rounds/97_factorized_state_terminal_outcome_plan.md`
- `docs/rounds/97_factorized_state_terminal_outcome.md`

## Round 98 artifacts

- `src/matched_state_branching.py`
- `configs/round98_matched_state_branching.json`
- `checkpoints/round-98-matched-state-terminal-outcome-v0_1.json` (diagnostic)
- `experiments/98_matched_state_branching_harness.py`
- `data/round-98-matched-state-branching.json`
- `docs/rounds/98_matched_state_branching_plan.md`
- `docs/rounds/98_matched_state_branching.md`

## Round 99 artifacts

- `configs/round99_same_depth_state_branching.json`
- `checkpoints/round-99-same-depth-state-terminal-outcome-v0_1.json` (diagnostic)
- `experiments/99_same_depth_state_branching_harness.py`
- `data/round-99-same-depth-state-branching.json`
- `docs/rounds/99_same_depth_state_branching_plan.md`
- `docs/rounds/99_same_depth_state_branching.md`

## Round 100 artifacts

- `src/block_regularized_terminal_outcome.py`
- `configs/round100_block_regularized_terminal_outcome.json`
- `checkpoints/round-100-block-regularized-terminal-outcome-v0_1.json`
  (diagnostic)
- `experiments/100_block_regularized_terminal_outcome_harness.py`
- `data/round-100-block-regularized-terminal-outcome.json`
- `docs/rounds/100_block_regularized_terminal_outcome_plan.md`
- `docs/rounds/100_block_regularized_terminal_outcome.md`

## Round 101 artifacts

- `src/quantity_specific_terminal_outcome.py`
- `configs/round101_quantity_specific_terminal_heads.json`
- `checkpoints/round-101-quantity-specific-terminal-heads-v0_1.json`
  (diagnostic)
- `experiments/101_quantity_specific_terminal_heads_harness.py`
- `data/round-101-quantity-specific-terminal-heads.json`
- `docs/rounds/101_quantity_specific_terminal_heads_plan.md`
- `docs/rounds/101_quantity_specific_terminal_heads.md`

## Round 102 artifacts

- `src/paired_local_physical_effects.py`
- `configs/round102_paired_local_physical_effects.json`
- `checkpoints/round-102-paired-local-physical-effects-v0_1.json` (diagnostic)
- `experiments/102_paired_local_physical_effects_harness.py`
- `data/round-102-paired-local-physical-effects.json`
- `docs/rounds/102_paired_local_physical_effects_plan.md`
- `docs/rounds/102_paired_local_physical_effects.md`

## Round 103 artifacts

- `src/structured_physical_contrast.py`
- `configs/round103_structured_physical_contrast.json`
- `checkpoints/round-103-structured-physical-contrast-v0_1.json` (diagnostic)
- `experiments/103_structured_physical_contrast_harness.py`
- `data/round-103-structured-physical-contrast.json`
- `docs/rounds/103_structured_physical_contrast_plan.md`
- `docs/rounds/103_structured_physical_contrast.md`

## Round 104 artifacts

- `src/expanded_state_branching.py`
- `configs/round104_expanded_same_depth_interventions.json`
- `checkpoints/round-104-expanded-same-depth-interventions-v0_1.json`
  (diagnostic)
- `experiments/104_expanded_same_depth_interventions_harness.py`
- `data/round-104-expanded-same-depth-interventions.json`
- `docs/rounds/104_expanded_same_depth_interventions_plan.md`
- `docs/rounds/104_expanded_same_depth_interventions.md`

## Round 105 artifacts

- `configs/round105_probe_task_episode_isolation.json`
- `checkpoints/round-105-probe-task-episode-isolation-v0_1.json` (diagnostic)
- `experiments/105_probe_task_episode_isolation_harness.py`
- `data/round-105-probe-task-episode-isolation.json`
- `docs/rounds/105_probe_task_episode_isolation_plan.md`
- `docs/rounds/105_probe_task_episode_isolation.md`

## Round 106 artifacts

- `src/nonlinear_contact_geometry.py`
- `configs/round106_nonlinear_contact_geometry.json`
- `checkpoints/round-106-nonlinear-contact-geometry-v0_1.json` (diagnostic)
- `experiments/106_nonlinear_contact_geometry_harness.py`
- `data/round-106-nonlinear-contact-geometry.json`
- `docs/rounds/106_nonlinear_contact_geometry_plan.md`
- `docs/rounds/106_nonlinear_contact_geometry.md`

## Round 107 artifacts

- `src/sparse_mechanism_state_action.py`
- `configs/round107_sparse_mechanism_state_action.json`
- `data/round-105-reset-isolated-rows-v0_1.json` (sealed dataset)
- `checkpoints/round-107-sparse-mechanism-state-action-v0_1.json` (diagnostic)
- `experiments/107_materialize_reset_isolated_rows.py`
- `experiments/107_sparse_mechanism_state_action_harness.py`
- `data/round-107-sparse-mechanism-state-action.json`
- `docs/rounds/107_sparse_mechanism_state_action_plan.md`
- `docs/rounds/107_sparse_mechanism_state_action.md`

## Round 108 artifacts

- `configs/round108_cross_mechanism_controlled_states.json`
- `checkpoints/round-108-cross-mechanism-controlled-states-v0_1.json`
  (diagnostic)
- `experiments/108_cross_mechanism_controlled_states_harness.py`
- `data/round-108-cross-mechanism-controlled-states.json`
- `docs/rounds/108_cross_mechanism_controlled_states_plan.md`
- `docs/rounds/108_cross_mechanism_controlled_states.md`

## Round 109 artifacts

- `configs/round109_prephysics_state_intervention.json`
- `checkpoints/round-109-prephysics-state-intervention-v0_1.json` (diagnostic)
- `experiments/109_prephysics_state_intervention_harness.py`
- `data/round-109-prephysics-state-intervention.json`
- `docs/rounds/109_prephysics_state_intervention_plan.md`
- `docs/rounds/109_prephysics_state_intervention.md`

## Round 110 artifacts

- `configs/round110_whole_system_ablation.json`
- `checkpoints/round-110-whole-system-ablation-v0_1.json` (diagnostic)
- `experiments/110_whole_system_ablation_harness.py`
- `data/round-110-whole-system-ablation.json`
- `docs/rounds/110_whole_system_ablation_plan.md`
- `docs/rounds/110_whole_system_ablation.md`

## Round 111 artifacts

- `configs/round111_decision_relevant_physical_pairs.json`
- `checkpoints/round-111-decision-relevant-physical-pairs-v0_1.json`
  (diagnostic)
- `experiments/111_decision_relevant_physical_pairs_harness.py`
- `data/round-111-decision-relevant-physical-pairs.json`
- `docs/rounds/111_decision_relevant_physical_pairs_plan.md`
- `docs/rounds/111_decision_relevant_physical_pairs.md`

## Round 112 artifacts

- `configs/round112_residual_gain_calibration.json`
- `src/residual_gain_calibration.py`
- `checkpoints/round-112-residual-gain-calibration-v0_1.json` (accepted)
- `experiments/112_residual_gain_calibration_harness.py`
- `data/round-112-residual-gain-calibration.json`
- `docs/rounds/112_residual_gain_calibration_plan.md`
- `docs/rounds/112_residual_gain_calibration.md`

## Round 113 artifacts

- `simulators/pybullet_dynamic_state_bridge.py`
- `configs/round113_dynamic_state_transfer.json`
- `checkpoints/round-113-dynamic-state-transfer-v0_1.json` (accepted)
- `experiments/113_dynamic_state_transfer_harness.py`
- `data/round-113-dynamic-state-transfer.json`
- `docs/rounds/113_dynamic_state_transfer_plan.md`
- `docs/rounds/113_dynamic_state_transfer.md`

## Round 114 artifacts

- `src/physical_receding_horizon.py`
- `configs/round114_dynamic_receding_horizon.json`
- `checkpoints/round-114-dynamic-receding-horizon-v0_1.json` (diagnostic)
- `experiments/114_dynamic_receding_horizon_harness.py`
- `data/round-114-dynamic-receding-horizon.json`
- `docs/rounds/114_dynamic_receding_horizon_plan.md`
- `docs/rounds/114_dynamic_receding_horizon.md`

## Round 115 artifacts

- `src/recursive_physical_planner.py`
- `configs/round115_recursive_physical_rollout.json`
- `checkpoints/round-115-recursive-physical-rollout-v0_1.json` (diagnostic)
- `experiments/115_recursive_physical_rollout_harness.py`
- `data/round-115-recursive-physical-rollout.json`
- `docs/rounds/115_recursive_physical_rollout_plan.md`
- `docs/rounds/115_recursive_physical_rollout.md`

## Round 116 artifacts

- `configs/round116_teacher_forced_closed_error_audit.json`
- `experiments/116_teacher_forced_closed_error_audit_harness.py`
- `data/round-116-teacher-forced-closed-error-audit.json`
- `docs/rounds/116_teacher_forced_closed_error_audit_plan.md`
- `docs/rounds/116_teacher_forced_closed_error_audit.md`

## Round 117 artifacts

- `src/phase_aware_physical_transition.py`
- `configs/round117_phase_aware_transition.json`
- `checkpoints/round-117-phase-aware-transition-v0_1.json` (diagnostic)
- `experiments/117_phase_aware_transition_harness.py`
- `data/round-117-phase-aware-transition.json`
- `docs/rounds/117_phase_aware_transition_plan.md`
- `docs/rounds/117_phase_aware_transition.md`

## Round 118 artifacts

- `src/inertial_phase_transition.py`
- `configs/round118_inertial_phase_transition.json`
- `checkpoints/round-118-inertial-phase-transition-v0_1.json` (accepted)
- `experiments/118_inertial_phase_transition_harness.py`
- `data/round-118-inertial-phase-transition.json`
- `docs/rounds/118_inertial_phase_transition_plan.md`
- `docs/rounds/118_inertial_phase_transition.md`

## Round 119 artifacts

- `src/closed_inertial_rollout.py`
- `configs/round119_closed_inertial_prediction.json`
- `experiments/119_closed_inertial_prediction_harness.py`
- `data/round-119-closed-inertial-prediction.json`
- `docs/rounds/119_closed_inertial_prediction_plan.md`
- `docs/rounds/119_closed_inertial_prediction.md`

## Round 120 artifacts

- `src/calibrated_inertial_transition.py`
- `src/closed_calibrated_inertial_rollout.py`
- `configs/round120_closed_residual_gain.json`
- `checkpoints/round-120-closed-residual-gain-v0_1.json` (accepted)
- `experiments/120_closed_residual_gain_harness.py`
- `data/round-120-closed-residual-gain.json`
- `docs/rounds/120_closed_residual_gain_plan.md`
- `docs/rounds/120_closed_residual_gain.md`

## Round 121 artifacts

- `src/calibrated_inertial_planner.py`
- `configs/round121_calibrated_receding_horizon.json`
- `checkpoints/round-121-calibrated-receding-horizon-v0_1.json` (diagnostic)
- `experiments/121_calibrated_receding_horizon_harness.py`
- `data/round-121-calibrated-receding-horizon.json`
- `docs/rounds/121_calibrated_receding_horizon_plan.md`
- `docs/rounds/121_calibrated_receding_horizon.md`

## Round 122 artifacts

- `configs/round122_friction_control_failure_audit.json`
- `experiments/122_friction_control_failure_audit_harness.py`
- `data/round-122-friction-control-failure-audit.json`
- `docs/rounds/122_friction_control_failure_audit_plan.md`
- `docs/rounds/122_friction_control_failure_audit.md`

## Round 123 artifacts

- `configs/round123_matched_commitment_audit.json`
- `experiments/123_matched_commitment_audit_harness.py`
- `data/round-123-matched-commitment-audit.json`
- `docs/rounds/123_matched_commitment_audit_plan.md`
- `docs/rounds/123_matched_commitment_audit.md`

## Round 124 artifacts

- `configs/round124_predictor_policy_ranking_audit.json`
- `experiments/124_predictor_policy_ranking_audit_harness.py`
- `data/round-124-predictor-policy-ranking-audit.json`
- `docs/rounds/124_predictor_policy_ranking_audit_plan.md`
- `docs/rounds/124_predictor_policy_ranking_audit.md`

## Round 125 artifacts

- `configs/round125_passive_decay_audit.json`
- `experiments/125_passive_decay_audit_harness.py`
- `data/round-125-passive-decay-audit.json`
- `docs/rounds/125_passive_decay_audit_plan.md`
- `docs/rounds/125_passive_decay_audit.md`

## Round 126 artifacts

- `src/passive_decay_transition.py`
- `src/closed_passive_decay_rollout.py`
- `configs/round126_passive_decay_transition.json`
- `checkpoints/round-126-passive-decay-transition-v0_1.json` (accepted)
- `experiments/126_passive_decay_transition_harness.py`
- `data/round-126-passive-decay-transition.json`
- `docs/rounds/126_passive_decay_transition_plan.md`
- `docs/rounds/126_passive_decay_transition.md`

## Round 127 artifacts

- `src/passive_decay_planner.py`
- `configs/round127_passive_decay_receding_horizon.json`
- `checkpoints/round-127-passive-decay-receding-horizon-v0_1.json` (diagnostic)
- `experiments/127_passive_decay_receding_horizon_harness.py`
- `data/round-127-passive-decay-receding-horizon.json`
- `docs/rounds/127_passive_decay_receding_horizon_plan.md`
- `docs/rounds/127_passive_decay_receding_horizon.md`

## Round 128 artifacts

- `configs/round128_residual_control_gap_audit.json`
- `experiments/128_residual_control_gap_audit_harness.py`
- `data/round-128-residual-control-gap-audit.json`
- `docs/rounds/128_residual_control_gap_audit_plan.md`
- `docs/rounds/128_residual_control_gap_audit.md`

## Round 129 artifacts

- `configs/round129_reflection_equivariance_audit.json`
- `experiments/129_reflection_equivariance_audit_harness.py`
- `data/round-129-reflection-equivariance-audit.json`
- `docs/rounds/129_reflection_equivariance_audit_plan.md`
- `docs/rounds/129_reflection_equivariance_audit.md`

## Round 130 artifacts

- `src/reflection_closed_planner.py`
- `configs/round130_reflection_closed_programs.json`
- `checkpoints/round-130-reflection-closed-programs-v0_1.json` (accepted)
- `experiments/130_reflection_closed_programs_harness.py`
- `data/round-130-reflection-closed-programs.json`
- `docs/rounds/130_reflection_closed_programs_plan.md`
- `docs/rounds/130_reflection_closed_programs.md`

## Round 131 artifacts

- `src/reflection_equivariant_transition.py`
- `src/closed_reflection_equivariant_rollout.py`
- `configs/round131_reflection_equivariant_transition.json`
- `checkpoints/round-131-reflection-equivariant-transition-v0_1.json` (rejected)
- `experiments/131_reflection_equivariant_transition_harness.py`
- `data/round-131-reflection-equivariant-transition.json`
- `docs/rounds/131_reflection_equivariant_transition_plan.md`
- `docs/rounds/131_reflection_equivariant_transition.md`

## Round 132 planned artifacts

- `docs/rounds/132_balanced_lateral_velocity_audit_plan.md`
- `configs/round132_balanced_lateral_velocity_audit.json`
- `experiments/132_balanced_lateral_velocity_audit_harness.py`
- `data/round-132-balanced-lateral-velocity-audit.json`
- `docs/rounds/132_balanced_lateral_velocity_audit.md`

## Round 133 planned artifacts

- `docs/rounds/133_contact_asymmetry_localization_plan.md`
- `configs/round133_contact_asymmetry_localization.json`
- `experiments/133_contact_asymmetry_localization_harness.py`
- `data/round-133-contact-asymmetry-localization.json`
- `docs/rounds/133_contact_asymmetry_localization.md`

## Round 134 planned artifacts

- `docs/rounds/134_solver_ensemble_symmetry_plan.md`
- `simulators/pybullet_solver_dynamic_bridge.py` (diagnostic only)
- `configs/round134_solver_ensemble_symmetry.json`
- `experiments/134_solver_ensemble_symmetry_harness.py`
- `data/round-134-solver-ensemble-symmetry.json`
- `docs/rounds/134_solver_ensemble_symmetry.md`

## Round 135 planned artifacts

- `docs/rounds/135_solver_robust_uncertainty_plan.md`
- `src/solver_robust_uncertainty.py`
- `configs/round135_solver_robust_uncertainty.json`
- `checkpoints/round-135-solver-robust-uncertainty-v0_1.json` (rejected)
- `experiments/135_solver_robust_uncertainty_harness.py`
- `data/round-135-solver-robust-uncertainty.json`
- `docs/rounds/135_solver_robust_uncertainty.md`

## Round 136 planned artifacts

- `docs/rounds/136_program_conditional_uncertainty_plan.md`
- `src/program_conditional_uncertainty.py`
- `configs/round136_program_conditional_uncertainty.json`
- `checkpoints/round-136-program-conditional-uncertainty-v0_1.json` (rejected)
- `experiments/136_program_conditional_uncertainty_harness.py`
- `data/round-136-program-conditional-uncertainty.json`
- `docs/rounds/136_program_conditional_uncertainty.md`

## Round 137 planned artifacts

- `docs/rounds/137_observable_risk_scaled_uncertainty_plan.md`
- `src/observable_risk_uncertainty.py`
- `configs/round137_observable_risk_scaled_uncertainty.json`
- `checkpoints/round-137-observable-risk-scaled-uncertainty-v0_1.json` (rejected)
- `experiments/137_observable_risk_scaled_uncertainty_harness.py`
- `data/round-137-observable-risk-scaled-uncertainty.json`
- `docs/rounds/137_observable_risk_scaled_uncertainty.md`

## Round 138 planned artifacts

- `docs/rounds/138_bounded_nonlinear_conditional_uncertainty_plan.md`
- `src/bounded_conditional_uncertainty.py`
- `configs/round138_bounded_nonlinear_conditional_uncertainty.json`
- `data/round-135-138-factorial-population-v0_1.json`
- `experiments/materialize_round135_factorial_population.py`
- `experiments/138_bounded_nonlinear_conditional_uncertainty_harness.py`
- `checkpoints/round-138-bounded-nonlinear-conditional-uncertainty-v0_1.json` (rejected)
- `data/round-138-bounded-nonlinear-conditional-uncertainty.json`
- `docs/rounds/138_bounded_nonlinear_conditional_uncertainty.md`

## Round 139 planned artifacts

- `docs/rounds/139_source_support_selective_authority_plan.md`
- `src/selective_uncertainty_authority.py`
- `configs/round139_source_support_selective_authority.json`
- `checkpoints/round-139-source-support-selective-authority-v0_1.json` (rejected)
- `experiments/139_source_support_selective_authority_harness.py`
- `data/round-139-source-support-selective-authority.json`
- `docs/rounds/139_source_support_selective_authority.md`

## Round 140 planned artifacts

- `docs/rounds/140_low_friction_noninteraction_source_audit_plan.md`
- `configs/round140_low_friction_noninteraction_source_audit.json`
- `src/geometric_noninteraction.py`
- `experiments/materialize_round140_low_friction_source.py`
- `data/round-140-low-friction-source-population-v0_1.json`
- `data/round-140-low-friction-source-reproduction.json`
- `experiments/140_low_friction_noninteraction_source_audit_harness.py`
- `data/round-140-low-friction-noninteraction-source-audit.json`
- `docs/rounds/140_low_friction_noninteraction_source_audit.md`

## Round 141 planned artifacts

- `docs/rounds/141_noninteraction_invariant_expanded_uncertainty_plan.md`
- `src/noninteraction_composed_uncertainty.py`
- `configs/round141_noninteraction_invariant_expanded_uncertainty.json`
- `experiments/materialize_round141_sealed_low_friction.py`
- `data/round-141-sealed-low-friction-population-v0_1.json`
- `data/round-141-sealed-low-friction-reproduction.json`
- `experiments/141_noninteraction_invariant_expanded_uncertainty_harness.py`
- `checkpoints/round-141-noninteraction-invariant-expanded-uncertainty-v0_1.json` (rejected)
- `data/round-141-noninteraction-invariant-expanded-uncertainty.json`
- `docs/rounds/141_noninteraction_invariant_expanded_uncertainty.md`

## Round 142 planned artifacts

- `docs/rounds/142_low_friction_mechanism_latent_continuity_audit_plan.md`
- `configs/round142_low_friction_mechanism_latent_continuity_audit.json`
- `experiments/142_low_friction_mechanism_latent_continuity_audit_harness.py`
- `data/round-142-low-friction-mechanism-latent-continuity-audit.json`
- `docs/rounds/142_low_friction_mechanism_latent_continuity_audit.md`

## Round 143 planned artifacts

- `docs/rounds/143_probe_space_source_anchor_selection_plan.md`
- `configs/round143_probe_space_source_anchor_selection.json`
- `experiments/143_probe_space_source_anchor_selection_harness.py`
- `data/round-143-probe-space-source-anchor-selection.json`
- `docs/rounds/143_probe_space_source_anchor_selection.md`

## Round 144 planned artifacts

- `docs/rounds/144_probe_space_anchor_source_acquisition_plan.md`
- `configs/round144_probe_space_anchor_source_acquisition.json`
- `experiments/materialize_round144_probe_space_anchor_source.py`
- `data/round-144-probe-space-anchor-source-population-v0_1.json`
- `data/round-144-probe-space-anchor-source-reproduction.json`
- `experiments/144_probe_space_anchor_source_acquisition_harness.py`
- `data/round-144-probe-space-anchor-source-acquisition.json`
- `docs/rounds/144_probe_space_anchor_source_acquisition.md`

## Round 145 planned artifacts

- `docs/rounds/145_anchor_fit_calibration_role_assignment_plan.md`
- `configs/round145_anchor_fit_calibration_role_assignment.json`
- `experiments/145_anchor_fit_calibration_role_assignment_harness.py`
- `data/round-145-anchor-fit-calibration-role-assignment.json`
- `data/round-145-anchor-role-manifest-v0_1.json`
- `docs/rounds/145_anchor_fit_calibration_role_assignment.md`

## Round 146 planned artifacts

- `docs/rounds/146_regime_aware_equivariant_transition_plan.md`
- `src/regime_aware_equivariant_transition.py`
- `configs/round146_regime_aware_equivariant_transition.json`
- `experiments/146_regime_aware_equivariant_transition_harness.py`
- `checkpoints/round-146-regime-aware-equivariant-transition-v0_1.json`
- `data/round-146-regime-aware-equivariant-transition.json`
- `docs/rounds/146_regime_aware_equivariant_transition.md`

## Round 147 planned artifacts

- `docs/rounds/147_reserved_off_grid_transition_validation_plan.md`
- `configs/round147_reserved_off_grid_transition_validation.json`
- `experiments/materialize_round147_reserved_off_grid.py`
- `data/round-147-reserved-off-grid-population-v0_1.json`
- `data/round-147-reserved-off-grid-reproduction.json`
- `experiments/147_reserved_off_grid_transition_validation_harness.py`
- `data/round-147-reserved-off-grid-transition-validation.json`
- `docs/rounds/147_reserved_off_grid_transition_validation.md`

## Round 148 planned artifacts

- `docs/rounds/148_recursive_off_grid_rollout_audit_plan.md`
- `configs/round148_recursive_off_grid_rollout_audit.json`
- `experiments/148_recursive_off_grid_rollout_audit_harness.py`
- `data/round-148-recursive-off-grid-rollout-audit.json`
- `docs/rounds/148_recursive_off_grid_rollout_audit.md`

## Round 149 planned artifacts

- `docs/rounds/149_source_on_policy_state_intervention_acquisition_plan.md`
- `configs/round149_source_on_policy_state_intervention_acquisition.json`
- `experiments/materialize_round149_source_on_policy_interventions.py`
- `data/round-149-source-on-policy-interventions-v0_1.json`
- `data/round-149-source-on-policy-interventions-reproduction.json`
- `experiments/149_source_on_policy_state_intervention_acquisition_harness.py`
- `data/round-149-source-on-policy-state-intervention-acquisition.json`
- `docs/rounds/149_source_on_policy_state_intervention_acquisition.md`

## Round 150 infrastructure plan

- `docs/rounds/150_user_runnable_recursive_training_recipe_plan.md`
- `schemas/recursive_training_project.schema.json`
- `recipes/recursive_physical_transition_v1.json`
- `configs/round150_recursive_training_project.json`
- `src/recursive_training_recipe.py`
- `prepare_recursive_training.py`
- `experiments/150_recursive_training_recipe_infrastructure_harness.py`
- `packages/round-150-resolved-training-plan-v0_1/`
- `data/round-150-recursive-training-recipe-infrastructure.json`
- `docs/rounds/150_user_runnable_recursive_training_recipe.md`
- status: accepted resolve-only recipe and reproducibility/refusal
  infrastructure; no training occurred

## Round 151 onboarding infrastructure

- `schemas/recursive_onboarding_project.schema.json`
- `examples/round151_recursive_onboarding/dataset_manifest.json`
- `examples/round151_recursive_onboarding/embodiment_manifest.json`
- `configs/round151_recursive_onboarding.json`
- `src/recursive_onboarding.py`
- `onboard_recursive.py`
- `experiments/151_recursive_onboarding_dry_run_harness.py`
- `packages/round-151-onboarding-dry-run-v0_1/`
- `data/round-151-recursive-onboarding-dry-run.json`
- `docs/rounds/151_recursive_dataset_embodiment_onboarding.md`
- status: accepted semantic compatibility dry run; no training occurred

## Round 152 record-derived coverage

- `configs/round152_streaming_coverage_manifest.json`
- `src/streaming_coverage.py`
- `derive_coverage_manifest.py`
- `data/round-152-record-derived-dataset-manifest.json`
- `experiments/152_streaming_record_derived_coverage_harness.py`
- `data/round-152-streaming-coverage-manifest.json`
- `docs/rounds/152_streaming_record_derived_coverage.md`
- status: accepted bounded-memory coverage derivation and correct embodiment
  incompatibility refusal; no training occurred

## Round 153 envelope policy

- `configs/round153_out_of_envelope_data_policy.json`
- `src/envelope_policy.py`
- `derive_envelope_policy.py`
- `data/round-153-out-of-envelope-policy-manifest.json`
- `experiments/153_out_of_envelope_data_policy_harness.py`
- `data/round-153-out-of-envelope-data-policy.json`
- `docs/rounds/153_out_of_envelope_physical_data_policy.md`
- status: accepted record-preserving training/deployment envelope separation;
  no training occurred

## Round 154 integrated readiness

- `schemas/integrated_readiness_project.schema.json`
- `configs/round154_integrated_training_readiness.json`
- `src/integrated_readiness.py`
- `readiness.py`
- `experiments/154_integrated_training_readiness_harness.py`
- `packages/round-154-integrated-readiness-v0_1/`
- `data/round-154-integrated-training-readiness.json`
- `docs/rounds/154_integrated_training_readiness_lifecycle.md`
- status: accepted integrated no-training readiness lifecycle

## Round 155 operator-isolated readiness pilot

- `src/integrated_readiness.py`
- `readiness.py`
- `schemas/integrated_readiness_project.schema.json`
- `experiments/155_operator_isolated_readiness_pilot_harness.py`
- `data/round-155-operator-isolated-readiness-pilot.json`
- `docs/rounds/155_operator_isolated_self_service_readiness.md`
- status: accepted automated operator-isolation and self-service mechanics;
  independent-human and genuinely external-input evidence remain open

## Round 156 independent canonical-input expressivity

- `experiments/materialize_round156_independent_canonical_fixture.py`
- `examples/round156_independent_canonical/`
- `src/integrated_readiness.py`
- `experiments/156_independent_canonical_expressivity_harness.py`
- `data/round-156-independent-canonical-expressivity.json`
- `docs/rounds/156_independent_canonical_input_expressivity.md`
- status: accepted new record-backed canonical fixture readiness; transitive
  dataset-artifact ingestion was subsequently addressed by Round 157

## Round 157 transitive portable dataset ingestion

- `schemas/recursive_dataset_manifest.schema.json`
- `src/recursive_onboarding.py`
- `src/integrated_readiness.py`
- `experiments/materialize_round156_independent_canonical_fixture.py`
- `examples/round156_independent_canonical/`
- `experiments/157_transitive_dataset_ingestion_harness.py`
- `data/round-157-transitive-dataset-ingestion.json`
- `docs/rounds/157_transitive_portable_dataset_ingestion.md`
- status: accepted portable transitive ingestion and record integrity;
  generic record-semantic re-derivation remains open

## Round 158 streaming record semantics

- `schemas/canonical_physical_transition.schema.json`
- `schemas/recursive_dataset_manifest_v1_2.schema.json`
- `src/portable_semantics.py`
- `src/recursive_onboarding.py`
- `src/integrated_readiness.py`
- `experiments/materialize_round158_semantic_transition_fixture.py`
- `examples/round158_semantic_transitions/`
- `experiments/158_streaming_record_semantics_harness.py`
- `data/round-158-streaming-record-semantics.json`
- `docs/rounds/158_streaming_record_semantics.md`
- status: accepted bounded-memory record-semantic and envelope re-derivation;
  cross-depth temporal continuity remains open

## Round 159 exact program trajectory continuity

- `schemas/recursive_dataset_manifest_v1_3.schema.json`
- `src/portable_semantics.py`
- `src/recursive_onboarding.py`
- `src/integrated_readiness.py`
- `experiments/materialize_round159_continuous_trajectory_fixture.py`
- `examples/round159_continuous_trajectories/`
- `experiments/159_program_trajectory_continuity_harness.py`
- `data/round-159-program-trajectory-continuity.json`
- `docs/rounds/159_exact_program_trajectory_continuity.md`
- status: accepted exact recurrent program continuity; causal split-group
  isolation remains open

## Round 160 causal split-group isolation

- `schemas/canonical_grouped_physical_transition.schema.json`
- `schemas/recursive_dataset_manifest_v1_4.schema.json`
- `src/portable_semantics.py`
- `src/recursive_onboarding.py`
- `src/integrated_readiness.py`
- `experiments/materialize_round160_causal_split_fixture.py`
- `examples/round160_causal_split_trajectories/`
- `experiments/160_causal_split_isolation_harness.py`
- `data/round-160-causal-split-isolation.json`
- `docs/rounds/160_causal_split_group_isolation.md`
- status: accepted exact causal group/initial state/trajectory content
  isolation; resolution-grounded near-duplicate analysis remains open

## Round 161 resolution-grounded near-duplicate isolation

- `schemas/recursive_dataset_manifest_v1_5.schema.json`
- `src/portable_semantics.py`
- `src/recursive_onboarding.py`
- `src/integrated_readiness.py`
- `experiments/materialize_round161_resolution_split_fixture.py`
- `examples/round161_resolution_split_trajectories/`
- `experiments/161_resolution_grounded_near_duplicate_harness.py`
- `data/round-161-resolution-grounded-near-duplicates.json`
- `docs/rounds/161_resolution_grounded_near_duplicate_isolation.md`
- status: accepted producer-resolution-grounded near-duplicate isolation;
  sealed future-test lifecycle remains open

## Round 162 sealed future-test lifecycle

- `schemas/sealed_evaluation_reservation.schema.json`
- `schemas/integrated_readiness_project_v1_1.schema.json`
- `src/sealed_evaluation.py`
- `src/integrated_readiness.py`
- `evaluation.py`
- `readiness.py`
- `experiments/materialize_round162_sealed_test_fixture.py`
- `examples/round162_sealed_future_test/`
- `experiments/162_sealed_future_test_lifecycle_harness.py`
- `data/round-162-sealed-future-test-lifecycle.json`
- `docs/rounds/162_sealed_future_test_lifecycle.md`
- status: accepted software-custody reservation and evaluation-only opening;
  prediction submission and metric evaluation remain open

## Round 163 prediction submission and metric-only evaluation

- `schemas/prediction_submission.schema.json`
- `schemas/metric_evaluation.schema.json`
- `src/metric_evaluation.py`
- `evaluation.py`
- `experiments/163_prediction_submission_metric_evaluation_harness.py`
- `data/round-163-prediction-submission-metric-evaluation.json`
- `docs/rounds/163_prediction_submission_metric_evaluation_plan.md`
- `docs/rounds/163_prediction_submission_metric_evaluation.md`
- status: accepted candidate/opening-bound external prediction submission and
  dimensioned metric-only evaluation; stratified robustness remains open

## Round 164 candidate-blind stratified evaluation

- `configs/round164_stratified_evaluation.json`
- `schemas/candidate_blind_stratified_evaluation.schema.json`
- `schemas/private_evaluation_lineage.schema.json`
- `src/metric_evaluation.py`
- `evaluation.py`
- `experiments/164_candidate_blind_stratified_evaluation_harness.py`
- `data/round-164-candidate-blind-stratified-evaluation.json`
- `docs/rounds/164_candidate_blind_stratified_evaluation_plan.md`
- `docs/rounds/164_candidate_blind_stratified_evaluation.md`
- status: accepted candidate-blind mechanism/contact reporting; all depth cells
  honestly suppressed below frozen support 15

## Round 165 expanded cluster-aware evaluation

- `experiments/materialize_round165_expanded_future_test_fixture.py`
- `examples/round165_expanded_future_test/`
- `configs/round165_cluster_bootstrap_evaluation.json`
- `schemas/candidate_blind_cluster_bootstrap_evaluation.schema.json`
- `src/metric_evaluation.py`
- `evaluation.py`
- `experiments/165_expanded_cluster_aware_evaluation_harness.py`
- `data/round-165-expanded-cluster-aware-evaluation.json`
- `docs/rounds/165_expanded_cluster_aware_evaluation_plan.md`
- `docs/rounds/165_expanded_cluster_aware_evaluation.md`
- status: accepted expanded analytical support and causal-program bootstrap;
  nominal interval coverage remains unproven

## Round 166 bootstrap coverage audit

- `configs/round166_bootstrap_coverage_audit.json`
- `src/bootstrap_coverage.py`
- `coverage_audit.py`
- `schemas/bootstrap_coverage_report.schema.json`
- `experiments/166_bootstrap_coverage_audit_harness.py`
- `data/round-166-bootstrap-coverage-audit.json`
- `docs/rounds/166_bootstrap_coverage_audit_plan.md`
- `docs/rounds/166_bootstrap_coverage_audit.md`
- status: accepted falsification; percentile and BCa calibrated coverage both
  rejected, descriptive intervals explicitly marked uncalibrated

## Round 167 bounded finite-sample concentration

- `configs/round167_bounded_concentration.json`
- `src/bounded_concentration.py`
- `bounded_coverage_audit.py`
- `schemas/candidate_blind_bounded_concentration.schema.json`
- `evaluation.py`
- `experiments/167_bounded_finite_sample_concentration_harness.py`
- `data/round-167-bounded-finite-sample-concentration.json`
- `docs/rounds/167_bounded_finite_sample_concentration_plan.md`
- `docs/rounds/167_bounded_finite_sample_concentration.md`
- status: finite-sample method accepted under bounded independent-cluster
  assumptions; physical independence and deployment authority remain false

## Round 168 trial, session, and reset provenance

- `src/trial_provenance.py`
- `provenance.py`
- `experiments/materialize_round168_trial_provenance_fixture.py`
- `examples/round168_trial_provenance/`
- `schemas/trial_provenance_input.schema.json`
- `schemas/trial_provenance_package.schema.json`
- `experiments/168_trial_session_reset_provenance_harness.py`
- `data/round-168-trial-session-reset-provenance.json`
- `docs/rounds/168_trial_session_reset_provenance_plan.md`
- `docs/rounds/168_trial_session_reset_provenance.md`
- status: structural portable provenance accepted; self-attestation grants no
  external trust or physical independence authority

## Round 169 external-role trust attestation

- `src/trust_attestation.py`
- `attestation.py`
- `experiments/materialize_round169_trust_attestation_fixture.py`
- `examples/round169_trust_attestation/`
- `schemas/trust_attestation_report.schema.json`
- `experiments/169_external_trust_attestation_harness.py`
- `data/round-169-external-trust-attestation.json`
- `docs/rounds/169_external_trust_attestation_plan.md`
- `docs/rounds/169_external_trust_attestation.md`
- status: cryptographic test-domain root/policy/dual-role chain accepted;
  production root governance and physical-trial authority remain false

## Round 170 fail-closed authority composition

- `src/authority_certificate.py`
- `authority.py`
- `experiments/materialize_round170_authority_fixture.py`
- `examples/round170_authority_composition/`
- `schemas/physical_evaluation_authority_certificate.schema.json`
- `experiments/170_fail_closed_authority_composition_harness.py`
- `data/round-170-fail-closed-authority-composition.json`
- `docs/rounds/170_fail_closed_authority_composition_plan.md`
- `docs/rounds/170_fail_closed_authority_composition.md`
- status: accepted denied analytical certificate; seven premises pass and four
  physical/governance blockers remain explicit

## Round 171 physical and governance onboarding

- `src/physical_onboarding.py`
- `physical_onboarding.py`
- `experiments/materialize_round171_onboarding_fixture.py`
- `examples/round171_physical_onboarding/`
- `schemas/physical_onboarding_audit.schema.json`
- `experiments/171_physical_governance_onboarding_harness.py`
- `data/round-171-physical-governance-onboarding.json`
- `docs/rounds/171_physical_governance_onboarding_plan.md`
- `docs/rounds/171_physical_governance_onboarding.md`
- status: accepted no-code preflight; four analytical substitutes rejected and
  production-shaped submissions remain externally unverified and nongranting

## Round 172 checkpoint-neutral runtime ABI

- `src/runtime_abi.py`, `runtime.py`, `runtime_reference_adapter.py`
- `experiments/materialize_round172_runtime_fixture.py`
- `examples/round172_runtime_abi/`
- `experiments/172_checkpoint_neutral_runtime_abi_harness.py`
- `data/round-172-checkpoint-neutral-runtime-abi.json`
- `docs/rounds/172_checkpoint_neutral_runtime_abi_plan.md`
- `docs/rounds/172_checkpoint_neutral_runtime_abi.md`
- status: accepted proposal-only framework-neutral boundary, 9/9 gates

## Round 173 trainable structured dynamics plugin

- `src/trainable_dynamics_plugin.py`, `trainable_dynamics.py`
- `experiments/materialize_round173_trainable_plugin_fixture.py`
- `examples/round173_trainable_dynamics_plugin/`
- `experiments/173_trainable_dynamics_plugin_harness.py`
- `data/round-173-trainable-dynamics-plugin.json`
- `docs/rounds/173_trainable_dynamics_plugin_plan.md`
- `docs/rounds/173_trainable_dynamics_plugin.md`
- status: accepted synthetic fitting/integration proof, 9/9 gates

## Internal design learning

- `docs/39_internal_reasoning_design_lessons.md`
- status: non-evidentiary design hypotheses; requires primary-source review,
  implementation, and controlled evaluation before entering the claim ledger

## Round 174 multi-horizon causal abstraction

- `src/multi_horizon_causal_abstraction.py`, `causal_abstraction.py`
- `experiments/materialize_round174_causal_abstraction_fixture.py`
- `examples/round174_multi_horizon_causal_abstraction/`
- `experiments/174_multi_horizon_causal_abstraction_harness.py`
- `data/round-174-multi-horizon-causal-abstraction.json`
- `docs/rounds/174_multi_horizon_causal_abstraction_plan.md`
- `docs/rounds/174_multi_horizon_causal_abstraction.md`
- status: accepted analytical mathematical/physics proof, 9/9 gates

## Round 175 held-out causal abstraction calibration

- `src/causal_abstraction_calibration.py`, `causal_calibration.py`
- `experiments/materialize_round175_causal_calibration_fixture.py`
- `examples/round175_heldout_causal_calibration/`
- `experiments/175_heldout_causal_abstraction_calibration_harness.py`
- `data/round-175-heldout-causal-abstraction-calibration.json`
- `docs/rounds/175_heldout_causal_abstraction_calibration_plan.md`
- `docs/rounds/175_heldout_causal_abstraction_calibration.md`
- status: accepted analytical held-out calibration proof, 9/9 gates

## Round 176 trajectory-derived causal quantities

- `src/trajectory_causal_derivation.py`
- `experiments/materialize_round176_trajectory_derivation_fixture.py`
- `examples/round176_trajectory_causal_derivation/`
- `experiments/176_trajectory_derived_causal_quantities_harness.py`
- `data/round-176-trajectory-derived-causal-quantities.json`
- `docs/rounds/176_trajectory_derived_causal_quantities_plan.md`
- `docs/rounds/176_trajectory_derived_causal_quantities.md`
- status: accepted analytical raw-trajectory derivation proof, 9/9 gates

## Round 177 empirical resolution and reference discovery

- `src/empirical_causal_scales.py`
- `experiments/177_empirical_resolution_reference_discovery_harness.py`
- `examples/round177_empirical_scales/`
- `data/round-177-empirical-resolution-reference-discovery.json`
- `docs/rounds/177_empirical_resolution_reference_discovery_plan.md`
- `docs/rounds/177_empirical_resolution_reference_discovery.md`
- status: accepted analytical estimation proof, 9/9 gates

## Round 178 cross-session sensor-scale stability

- `src/sensor_scale_stability.py`
- `experiments/178_cross_session_sensor_scale_stability_harness.py`
- `examples/round178_sensor_scale_stability/`
- `data/round-178-cross-session-sensor-scale-stability.json`
- `docs/rounds/178_cross_session_sensor_scale_stability_plan.md`
- `docs/rounds/178_cross_session_sensor_scale_stability.md`
- status: accepted production-shaped analytical audit, 9/9 gates

## Round 179 calibration traceability composition

- `src/calibration_traceability.py`
- `experiments/179_calibration_traceability_composition_harness.py`
- `examples/round179_calibration_traceability/`
- `data/round-179-calibration-traceability-composition.json`
- `docs/rounds/179_calibration_traceability_composition_plan.md`
- `docs/rounds/179_calibration_traceability_composition.md`
- status: accepted analytical traceability mechanism, 9/9 gates

## Round 180 uncertainty-aware causal persistence

- `src/uncertain_causal_persistence.py`
- `experiments/180_uncertainty_aware_causal_persistence_harness.py`
- `data/round-180-uncertainty-aware-causal-persistence.json`
- `docs/rounds/180_uncertainty_aware_causal_persistence_plan.md`
- `docs/rounds/180_uncertainty_aware_causal_persistence.md`
- status: accepted analytical interval mechanism, 9/9 gates

## Round 181 covariance-aware persistence uncertainty

- `src/covariance_persistence_uncertainty.py`
- `experiments/181_covariance_aware_persistence_uncertainty_harness.py`
- `data/round-181-covariance-aware-persistence-uncertainty.json`
- `docs/rounds/181_covariance_aware_persistence_uncertainty_plan.md`
- `docs/rounds/181_covariance_aware_persistence_uncertainty.md`
- status: accepted analytical covariance mechanism, 9/9 gates

## Round 182 regime-conditional covariance

- `src/regime_conditional_covariance.py`
- `experiments/182_regime_conditional_covariance_harness.py`
- `data/round-182-regime-conditional-covariance.json`
- `docs/rounds/182_regime_conditional_covariance_plan.md`
- `docs/rounds/182_regime_conditional_covariance.md`
- status: accepted analytical conditional mechanism, 9/9 gates

## Round 183 observable regime inference

- `src/observable_regime_inference.py`
- `experiments/183_observable_regime_inference_harness.py`
- `data/round-183-observable-regime-inference.json`
- `docs/rounds/183_observable_regime_inference_plan.md`
- `docs/rounds/183_observable_regime_inference.md`
- status: accepted analytical observable dispatcher, 9/9 gates

## Round 184 overlapping regime uncertainty

- `src/overlapping_regime_uncertainty.py`
- `experiments/184_overlapping_regime_uncertainty_harness.py`
- `data/round-184-overlapping-regime-uncertainty.json`
- `docs/rounds/184_overlapping_regime_uncertainty_plan.md`
- `docs/rounds/184_overlapping_regime_uncertainty.md`
- status: accepted analytical overlap mechanism, 10/10 gates

## Round 185 multi-label regime calibration

- `src/multilabel_regime_calibration.py`
- `experiments/185_multilabel_regime_calibration_harness.py`
- `data/round-185-multilabel-regime-calibration.json`
- `docs/rounds/185_multilabel_regime_calibration_plan.md`
- `docs/rounds/185_multilabel_regime_calibration.md`
- status: accepted analytical calibration mechanism, 10/10 gates

## Round 186 continuous calibration shift audit

- `src/continuous_multilabel_calibration.py`
- `experiments/186_continuous_calibration_shift_audit_harness.py`
- `data/round-186-continuous-calibration-shift-audit.json`
- `docs/rounds/186_continuous_calibration_shift_audit_plan.md`
- `docs/rounds/186_continuous_calibration_shift_audit.md`
- status: accepted analytical shift-audit mechanism, 10/10 gates

## Round 187 label-free shift monitoring

- `src/label_free_shift_monitor.py`
- `experiments/187_label_free_shift_monitoring_harness.py`
- `data/round-187-label-free-shift-monitoring.json`
- `docs/rounds/187_label_free_shift_monitoring_plan.md`
- `docs/rounds/187_label_free_shift_monitoring.md`
- status: accepted analytical online-monitor mechanism, 10/10 gates

## Round 188 sequential shift governance

- `src/sequential_shift_governance.py`
- `experiments/188_sequential_shift_governance_harness.py`
- `data/round-188-sequential-shift-governance.json`
- `docs/rounds/188_sequential_shift_governance_plan.md`
- `docs/rounds/188_sequential_shift_governance.md`
- status: accepted analytical governance mechanism, 10/10 gates

## Round 189 authorized recalibration promotion

- `src/recalibration_promotion.py`
- `experiments/189_authorized_recalibration_promotion_harness.py`
- `data/round-189-authorized-recalibration-promotion.json`
- `docs/rounds/189_authorized_recalibration_promotion_plan.md`
- `docs/rounds/189_authorized_recalibration_promotion.md`
- status: accepted shadow-promotion lifecycle mechanism, 10/10 gates

## Round 190 paired shadow evaluation and rollback qualification

- `src/shadow_evaluation.py`
- `experiments/190_paired_shadow_rollback_harness.py`
- `data/round-190-paired-shadow-rollback.json`
- `docs/rounds/190_paired_shadow_rollback_plan.md`
- `docs/rounds/190_paired_shadow_rollback.md`
- status: accepted analytical shadow/rollback mechanism, 10/10 gates

## Round 191 causal disagreement localization

- `src/causal_disagreement.py`
- `experiments/191_causal_disagreement_localization_harness.py`
- `data/round-191-causal-disagreement-localization.json`
- `data/round-191-causal-localization-report.json`
- `docs/rounds/191_causal_disagreement_localization_plan.md`
- `docs/rounds/191_causal_disagreement_localization.md`
- status: accepted analytical causal-localization mechanism, 10/10 gates

## Round 192 support-aware causal transport

- `src/causal_transport.py`
- `experiments/192_support_aware_causal_transport_harness.py`
- `data/round-192-causal-transport-report.json`
- `data/round-192-support-aware-causal-transport.json`
- `docs/rounds/192_support_aware_causal_transport_plan.md`
- `docs/rounds/192_support_aware_causal_transport.md`
- status: accepted analytical support-aware transport mechanism, 10/10 gates

## Round 193 topology-aware physical support

- `src/topological_support.py`
- `experiments/193_topology_aware_physical_support_harness.py`
- `data/round-193-topological-support-contract.json`
- `data/round-193-topological-support-classification.json`
- `data/round-193-topology-aware-physical-support.json`
- `docs/rounds/193_topology_aware_physical_support_plan.md`
- `docs/rounds/193_topology_aware_physical_support.md`
- status: accepted analytical topology-aware support mechanism, 10/10 gates

## Round 194 source-only topology stability selection

- `src/support_stability.py`
- `experiments/194_source_only_topology_stability_harness.py`
- `data/round-194-topology-stability-selection.json`
- `data/round-194-source-only-topology-stability.json`
- `docs/rounds/194_source_only_topology_stability_plan.md`
- `docs/rounds/194_source_only_topology_stability.md`
- status: accepted analytical source-only parameter selector, 10/10 gates

## Round 195 session-cluster bootstrap topology uncertainty

- `src/topology_bootstrap.py`
- `experiments/195_session_cluster_bootstrap_topology_harness.py`
- `data/round-195-topology-bootstrap-report.json`
- `data/round-195-session-cluster-bootstrap-topology.json`
- `docs/rounds/195_session_cluster_bootstrap_topology_plan.md`
- `docs/rounds/195_session_cluster_bootstrap_topology.md`
- status: accepted analytical cluster-bootstrap uncertainty mechanism, 10/10 gates

## Round 196 source-session contamination breakdown

- `src/topology_contamination.py`
- `experiments/196_session_contamination_breakdown_harness.py`
- `data/round-196-topology-contamination-report.json`
- `data/round-196-session-contamination-breakdown.json`
- `docs/rounds/196_session_contamination_breakdown_plan.md`
- `docs/rounds/196_session_contamination_breakdown.md`
- status: accepted falsification audit, 10/10 gates; 5% breakdown exposed

## Round 197 session-consensus quarantine

- `src/session_consensus.py`
- `experiments/197_session_consensus_quarantine_harness.py`
- `data/round-197-session-consensus-report.json`
- `data/round-197-session-consensus-quarantine.json`
- `docs/rounds/197_session_consensus_quarantine_plan.md`
- `docs/rounds/197_session_consensus_quarantine.md`
- status: accepted corrective analytical selector, 10/10 gates

## Round 198 reproducible physical novelty

- `src/physical_novelty.py`
- `experiments/198_reproducible_physical_novelty_harness.py`
- `data/round-198-known-source-contexts.json`
- `data/round-198-novelty-candidate-contexts.json`
- `data/round-198-known-source-contexts.json`
- `data/round-198-novelty-candidate-contexts.json`
- `data/round-198-physical-novelty-report.json`
- `data/round-198-reproducible-physical-novelty.json`
- `docs/rounds/198_reproducible_physical_novelty_plan.md`
- `docs/rounds/198_reproducible_physical_novelty.md`
- status: accepted analytical novelty adjudicator, 10/10 gates

## Round 199 sealed novelty integration experiment

- `src/novelty_integration.py`
- `experiments/199_sealed_novelty_integration_harness.py`
- `data/round-199-novelty-integration-proposal.json`
- `data/round-199-novelty-integration-evaluation.json`
- `data/round-199-sealed-integration-evaluation-records.json`
- `data/round-199-sealed-integration-evaluation-records.json`
- `data/round-199-sealed-novelty-integration.json`
- `docs/rounds/199_sealed_novelty_integration_plan.md`
- `docs/rounds/199_sealed_novelty_integration.md`
- status: accepted sealed analytical experiment, 10/10 gates; unapplied

## Round 200 interface and catastrophic-forgetting audit

- `src/interface_forgetting.py`
- `experiments/200_interface_forgetting_audit_harness.py`
- `data/round-200-interface-forgetting-report.json`
- `data/round-200-old-retention-records.json`
- `data/round-200-interface-probes.json`
- `data/round-200-old-retention-records.json`
- `data/round-200-interface-probes.json`
- `data/round-200-interface-forgetting-audit.json`
- `docs/rounds/200_interface_forgetting_audit_plan.md`
- `docs/rounds/200_interface_forgetting_audit.md`
- status: accepted analytical retention/interface audit, 10/10 gates

## Round 201 authorized experimental training package

- `src/experimental_training_package.py`
- `recipes/novelty_integration_experiment_v1.json`
- `experiments/201_authorized_experimental_training_package_harness.py`
- `data/round-201-experimental-training-package.json`
- `data/round-201-experimental-training-authorization.json`
- `data/round-201-experimental-training-dry-run.json`
- `data/round-201-authorized-experimental-training-package.json`
- `docs/rounds/201_authorized_experimental_training_package_plan.md`
- `docs/rounds/201_authorized_experimental_training_package.md`
- status: accepted external-operator package infrastructure, 10/10 gates; zero training

## Round 202 signed external result ingestion

- `src/signed_result_ingestion.py`
- `experiments/202_signed_external_result_ingestion_harness.py`
- `data/round-202-external-result-artifacts.json`
- `data/round-202-external-result-trust-registry.json`
- `data/round-202-signed-external-result-manifest.json`
- `data/round-202-verified-external-result.json`
- `data/round-202-signed-external-result-ingestion.json`
- `docs/rounds/202_signed_external_result_ingestion_plan.md`
- `docs/rounds/202_signed_external_result_ingestion.md`
- status: accepted Ed25519 ingestion protocol fixture, 10/10 gates; quarantined

## Round 201 authorized experimental training package

- `src/experimental_training_package.py`
- `recipes/novelty_integration_experiment_v1.json`
- `experiments/201_authorized_experimental_training_package_harness.py`
- `data/round-201-experimental-training-package.json`
- `data/round-201-experimental-training-authorization.json`
- `data/round-201-experimental-training-dry-run.json`
- `data/round-201-authorized-experimental-training-package.json`
- `docs/rounds/201_authorized_experimental_training_package_plan.md`
- `docs/rounds/201_authorized_experimental_training_package.md`
- status: accepted external-operator package infrastructure, 10/10 gates; zero training

## Round 195 session-cluster bootstrap topology uncertainty

- `src/topology_bootstrap.py`
- `experiments/195_session_cluster_bootstrap_topology_harness.py`
- `data/round-195-topology-bootstrap-report.json`
- `data/round-195-session-cluster-bootstrap-topology.json`
- `docs/rounds/195_session_cluster_bootstrap_topology_plan.md`
- `docs/rounds/195_session_cluster_bootstrap_topology.md`
- status: accepted analytical cluster-bootstrap uncertainty mechanism, 10/10 gates
## Round 203 rooted trust, expiration, and revocation

- `src/trust_governance.py`
- `experiments/203_rooted_trust_revocation_harness.py`
- `data/round-203-fixture-trust-root.json`
- `data/round-203-role-certificates.json`
- `data/round-203-certificate-revocation-list.json`
- `data/round-203-resolved-trust-registry.json`
- `data/round-203-rooted-trust-revocation.json`
- `docs/rounds/203_rooted_trust_revocation_plan.md`
- `docs/rounds/203_rooted_trust_revocation.md`
- status: accepted rooted Ed25519 trust fixture, 10/10 gates; result quarantined

## Round 204 dual-control trust-root rotation and recovery

- `src/root_rotation.py`
- `experiments/204_dual_control_root_rotation_harness.py`
- `data/round-204-root-transition.json`
- `data/round-204-rotated-trust-state.json`
- `data/round-204-dual-control-root-rotation.json`
- `docs/rounds/204_dual_control_root_rotation_plan.md`
- `docs/rounds/204_dual_control_root_rotation.md`
- status: accepted hash-linked dual-control rotation fixture, 10/10 gates

## Round 205 witnessed append-only trust journal

- `src/trust_journal.py`
- `experiments/205_witnessed_trust_journal_harness.py`
- `data/round-205-trust-journal.json`
- `data/round-205-witness-checkpoint.json`
- `data/round-205-recovered-trust-state.json`
- `data/round-205-witnessed-trust-journal.json`
- `docs/rounds/205_witnessed_trust_journal_plan.md`
- `docs/rounds/205_witnessed_trust_journal.md`
- status: accepted witnessed restart-recovery fixture, 11/11 gates

## Round 206 cross-client witness consistency

- `src/witness_consistency.py`
- `experiments/206_cross_client_witness_consistency_harness.py`
- `data/round-206-client-observations.json`
- `data/round-206-consistency-report.json`
- `data/round-206-equivocation-report.json`
- `data/round-206-cross-client-witness-consistency.json`
- `docs/rounds/206_cross_client_witness_consistency_plan.md`
- `docs/rounds/206_cross_client_witness_consistency.md`
- status: accepted cross-client prefix/equivocation audit fixture, 11/11 gates

## Round 207 bounded publication and consistency receipts

- `src/publication_receipts.py`
- `experiments/207_bounded_publication_receipts_harness.py`
- `data/round-207-publication-receipts.json`
- `data/round-207-publication-consistency.json`
- `data/round-207-bounded-publication-receipts.json`
- `docs/rounds/207_bounded_publication_receipts_plan.md`
- `docs/rounds/207_bounded_publication_receipts.md`
- status: accepted bounded full-snapshot publication fixture, 11/11 gates

## Round 208 compact Merkle inclusion and consistency proofs

- `src/compact_merkle.py`
- `experiments/208_compact_merkle_proofs_harness.py`
- `data/round-208-signed-mmr-heads.json`
- `data/round-208-inclusion-proofs.json`
- `data/round-208-append-proof.json`
- `data/round-208-compact-merkle-proofs.json`
- `docs/rounds/208_compact_merkle_proofs_plan.md`
- `docs/rounds/208_compact_merkle_proofs.md`
- status: accepted custom compact MMR fixture, 12/12 gates

## Round 209 multi-entry range consistency and vectors

- `src/compact_merkle.py`
- `experiments/209_range_consistency_vectors_harness.py`
- `data/round-209-mmr-test-vectors-v1.json`
- `data/round-209-representative-range-proofs.json`
- `data/round-209-range-consistency-vectors.json`
- `docs/rounds/209_range_consistency_vectors_plan.md`
- `docs/rounds/209_range_consistency_vectors.md`
- status: accepted custom-MMR range extension, 10/10 gates

## Round 210 conservation-constrained collision dynamics

- `src/constrained_collision_dynamics.py`
- `experiments/210_constrained_collision_dynamics_harness.py`
- `data/round-210-collision-benchmark.json`
- `data/round-210-constrained-collision-dynamics.json`
- `docs/rounds/210_constrained_collision_dynamics_plan.md`
- `docs/rounds/210_constrained_collision_dynamics.md`
- status: accepted analytical hybrid physical model, 11/11 gates

## Round 211 coupled multi-contact complementarity

- `src/coupled_contact_dynamics.py`
- `experiments/211_coupled_multicontact_lcp_harness.py`
- `data/round-211-multicontact-benchmark.json`
- `data/round-211-coupled-multicontact-lcp.json`
- `docs/rounds/211_coupled_multicontact_lcp_plan.md`
- `docs/rounds/211_coupled_multicontact_lcp.md`
- status: accepted analytical coupled-contact LCP, 11/11 gates

## Round 212 sustained unilateral contact under forcing

- `src/sustained_contact_dynamics.py`
- `experiments/212_sustained_unilateral_contact_harness.py`
- `data/round-212-sustained-contact-benchmark.json`
- `data/round-212-sustained-unilateral-contact.json`
- `docs/rounds/212_sustained_unilateral_contact_plan.md`
- `docs/rounds/212_sustained_unilateral_contact.md`
- status: accepted analytical sustained-contact projection, 11/11 gates

## Round 213 coupled sustained contact stack

- `src/coupled_sustained_stack.py`
- `experiments/213_coupled_sustained_stack_harness.py`
- `data/round-213-coupled-stack-benchmark.json`
- `data/round-213-coupled-sustained-stack.json`
- `docs/rounds/213_coupled_sustained_stack_plan.md`
- `docs/rounds/213_coupled_sustained_stack.md`
- status: accepted analytical coupled sustained stack, 11/11 gates

## Round 214 sparse projected contact solver

- `src/sparse_contact_solver.py`
- `experiments/214_sparse_projected_contact_solver_harness.py`
- `data/round-214-sparse-projected-contact-solver.json`
- `docs/rounds/214_sparse_projected_contact_solver_plan.md`
- `docs/rounds/214_sparse_projected_contact_solver.md`
- status: accepted tridiagonal projected solver, 10/10 gates through 128 contacts

## Round 215 sparse graph contact solver

- `src/sparse_graph_contact_solver.py`
- `experiments/215_sparse_graph_contact_solver_harness.py`
- `data/round-215-sparse-graph-contact-solver.json`
- `docs/rounds/215_sparse_graph_contact_solver_plan.md`
- `docs/rounds/215_sparse_graph_contact_solver.md`
- status: accepted CSR branching/compliant-cycle solver, 10/10 gates

## Round 216 deadline-aware contact solver

- `src/deadline_contact_solver.py`
- `experiments/216_deadline_aware_contact_solver_harness.py`
- `data/round-216-deadline-calibration.json`
- `data/round-216-deadline-aware-contact-solver.json`
- `docs/rounds/216_deadline_aware_contact_solver_plan.md`
- `docs/rounds/216_deadline_aware_contact_solver.md`
- status: accepted term-budgeted solve/abstention protocol, 11/11 gates

## Round 217 residual-progress early abstention

- `src/residual_progress_forecast.py`
- `experiments/217_residual_progress_early_abstention_harness.py`
- `data/round-217-residual-forecast-calibration.json`
- `data/round-217-residual-progress-early-abstention.json`
- `docs/rounds/217_residual_progress_early_abstention_plan.md`
- `docs/rounds/217_residual_progress_early_abstention.md`
- status: accepted source-calibrated early-abstention protocol, 12/12 gates

## Round 218 condition-supported forecasting

- `src/condition_supported_forecast.py`
- `experiments/218_condition_supported_forecast_harness.py`
- `data/round-218-condition-support-calibration.json`
- `data/round-218-condition-supported-forecast.json`
- `docs/rounds/218_condition_supported_forecast_plan.md`
- `docs/rounds/218_condition_supported_forecast.md`
- status: rejected global in-support multiplier, 10/13 gates; support refusal works

## Round 219 regime-conditional contact forecasting

- `src/regime_conditional_forecast.py`
- `experiments/219_regime_conditional_forecast_harness.py`
- `data/round-219-regime-forecast-calibration.json`
- `data/round-219-regime-conditional-forecast.json`
- `docs/rounds/219_regime_conditional_forecast_plan.md`
- `docs/rounds/219_regime_conditional_forecast.md`
- status: accepted label-free conditional forecast protocol, 12/12 gates

## Round 220 population-calibrated contact forecasting

- `src/population_forecast_calibration.py`
- `experiments/220_population_calibrated_forecast_harness.py`
- `data/round-220-population-forecast-calibration.json`
- `data/round-220-population-calibrated-forecast.json`
- `docs/rounds/220_population_calibrated_forecast_plan.md`
- `docs/rounds/220_population_calibrated_forecast.md`
- status: rejected fixed-pilot population calibration, 4/6; evaluation unopened

## Round 221 adaptive residual-pilot forecasting

- `docs/rounds/221_adaptive_pilot_forecast_plan.md`
- `src/adaptive_residual_forecast.py`
- `experiments/221_adaptive_pilot_forecast_harness.py`
- `data/round-221-adaptive-pilot-calibration.json`
- `data/round-221-adaptive-pilot-forecast.json`
- `docs/rounds/221_adaptive_pilot_forecast.md`
- status: accepted adaptive population forecast, 13/13 gates

## Round 222 frictional cone contact reasoning

- `src/frictional_cone_contact.py`
- `experiments/222_frictional_cone_contact_harness.py`
- `data/round-222-frictional-cone-contact.json`
- `docs/rounds/222_frictional_cone_contact_plan.md`
- `docs/rounds/222_frictional_cone_contact.md`
- status: accepted compliant frictional cone solver, 11/11 gates

## Round 223 impulse-response contact-operator adapter

- `src/contact_operator_adapter.py`
- `experiments/223_impulse_response_operator_adapter_harness.py`
- `data/round-223-impulse-response-operator-adapter.json`
- `docs/rounds/223_impulse_response_operator_adapter_plan.md`
- `docs/rounds/223_impulse_response_operator_adapter.md`
- status: accepted local simulator-style operator transfer, 10/10 gates

## Round 224 PyBullet impulse-response adapter

- `src/pybullet_contact_adapter.py`
- `experiments/224_pybullet_impulse_adapter_harness.py`
- `data/round-224-pybullet-impulse-adapter.json`
- `docs/rounds/224_pybullet_impulse_adapter_plan.md`
- `docs/rounds/224_pybullet_impulse_adapter.md`
- status: accepted external free-transition adapter, 9/9 gates

## Round 225 PyBullet native contact semantics

- `src/pybullet_native_contact.py`
- `experiments/225_pybullet_native_contact_harness.py`
- `data/round-225-pybullet-native-contact.json`
- `docs/rounds/225_pybullet_native_contact_plan.md`
- `docs/rounds/225_pybullet_native_contact.md`
- status: rejected broad native parity, 8/11 gates

## Round 226 normal-first Coulomb impact

- `experiments/226_normal_first_coulomb_harness.py`
- `data/round-226-normal-first-coulomb.json`
- `docs/rounds/226_normal_first_coulomb_plan.md`
- `docs/rounds/226_normal_first_coulomb.md`
- status: physical repair accepted; global native parity rejected, 9/11 gates

## Round 227 speed-supported native parity

- `src/engine_parity_support.py`
- `experiments/227_speed_supported_native_parity_harness.py`
- `data/round-227-speed-support-calibration.json`
- `data/round-227-speed-supported-native-parity.json`
- `docs/rounds/227_speed_supported_native_parity_plan.md`
- `docs/rounds/227_speed_supported_native_parity.md`
- status: conditional support works; timestep scaling rejected, 9/10 gates

## Round 228 displacement-resolution native support

- `docs/rounds/228_displacement_resolution_support_plan.md`
- `experiments/228_displacement_resolution_support_harness.py`
- `data/round-228-displacement-support-calibration.json`
- `data/round-228-displacement-resolution-support.json`
- `docs/rounds/228_displacement_resolution_support.md`
- status: accepted dimensioned native-parity support, 11/11 gates

## Round 229 multi-contact Coulomb complementarity

- `src/multicontact_coulomb.py`
- `experiments/229_multicontact_coulomb_complementarity_harness.py`
- `data/round-229-multicontact-coulomb-complementarity.json`
- `docs/rounds/229_multicontact_coulomb_complementarity_plan.md`
- `docs/rounds/229_multicontact_coulomb_complementarity.md`
- status: accepted compliant planar multi-contact friction, 12/12 gates

## Round 230 persistent frictional contact chain

- `src/persistent_frictional_chain.py`
- `experiments/230_persistent_frictional_chain_harness.py`
- `data/round-230-persistent-frictional-chain.json`
- `docs/rounds/230_persistent_frictional_chain_plan.md`
- `docs/rounds/230_persistent_frictional_chain.md`
- status: mechanics pass; strict static authority rejected, 10/12 gates

## Round 231 adaptive-precision persistent contact

- `docs/rounds/231_adaptive_precision_persistent_plan.md`
- `src/adaptive_precision_chain.py`
- `experiments/231_adaptive_precision_persistent_harness.py`
- `data/round-231-adaptive-precision-persistent.json`
- `docs/rounds/231_adaptive_precision_persistent.md`
- status: accepted certified persistent frictional dynamics, 12/12 gates

## Round 232 observation and system identification

- `src/observed_physical_state.py`
- `experiments/232_observation_system_identification_harness.py`
- `data/round-232-observation-system-identification.json`
- `docs/rounds/232_observation_system_identification_plan.md`
- `docs/rounds/232_observation_system_identification.md`
- status: accepted synthetic bounded observation/identification, 10/10 gates

## Round 230 persistent frictional contact chain

- `src/persistent_frictional_chain.py`
- `experiments/230_persistent_frictional_chain_harness.py`
- `data/round-230-persistent-frictional-chain.json`
- `docs/rounds/230_persistent_frictional_chain_plan.md`
- `docs/rounds/230_persistent_frictional_chain.md`
- status: mechanics pass; strict static authority rejected, 10/12 gates

## Round 231 adaptive-precision persistent contact

- `docs/rounds/231_adaptive_precision_persistent_plan.md`
- `src/adaptive_precision_chain.py`
- `experiments/231_adaptive_precision_persistent_harness.py`
- `data/round-231-adaptive-precision-persistent.json`
- `docs/rounds/231_adaptive_precision_persistent.md`
- status: accepted certified persistent frictional dynamics, 12/12 gates

## Round 226 normal-first Coulomb impact

- `experiments/226_normal_first_coulomb_harness.py`
- `data/round-226-normal-first-coulomb.json`
- `docs/rounds/226_normal_first_coulomb_plan.md`
- `docs/rounds/226_normal_first_coulomb.md`
- status: physical repair accepted; global native parity rejected, 9/11 gates

## Round 225 PyBullet native contact semantics

- `src/pybullet_native_contact.py`
- `experiments/225_pybullet_native_contact_harness.py`
- `data/round-225-pybullet-native-contact.json`
- `docs/rounds/225_pybullet_native_contact_plan.md`
- `docs/rounds/225_pybullet_native_contact.md`
- status: rejected broad native parity, 8/11 gates

## Round 219 regime-conditional contact forecasting

- `src/regime_conditional_forecast.py`
- `experiments/219_regime_conditional_forecast_harness.py`
- `data/round-219-regime-forecast-calibration.json`
- `data/round-219-regime-conditional-forecast.json`
- `docs/rounds/219_regime_conditional_forecast_plan.md`
- `docs/rounds/219_regime_conditional_forecast.md`
- status: accepted label-free conditional forecast protocol, 12/12 gates

## Round 217 residual-progress early abstention

- `src/residual_progress_forecast.py`
- `experiments/217_residual_progress_early_abstention_harness.py`
- `data/round-217-residual-forecast-calibration.json`
- `data/round-217-residual-progress-early-abstention.json`
- `docs/rounds/217_residual_progress_early_abstention_plan.md`
- `docs/rounds/217_residual_progress_early_abstention.md`
- status: accepted source-calibrated early-abstention protocol, 12/12 gates
## Round 233 interval frictional prediction and action

- `src/interval_frictional_action.py`
- `experiments/233_interval_frictional_action_harness.py`
- `data/round-233-interval-frictional-action.json`
- `docs/rounds/233_interval_frictional_action_plan.md`
- `docs/rounds/233_interval_frictional_action.md`
- status: negative overall, 9/10; interval and robust-selection mechanics pass,
  but midpoint-policy unsafety is not demonstrated
## Round 234 midpoint and robust safety divergence

- `src/decision_safety_audit.py`
- `experiments/234_midpoint_robust_divergence_harness.py`
- `data/round-234-midpoint-robust-divergence.json`
- `docs/rounds/234_midpoint_robust_divergence_plan.md`
- `docs/rounds/234_midpoint_robust_divergence.md`
- status: accepted analytical predicate repair and counterexample, 8/8 gates
## Round 235 coupled-contact uncertainty corner audit

- `src/multicontact_uncertainty_audit.py`
- `experiments/235_coupled_uncertainty_corner_audit_harness.py`
- `data/round-235-coupled-uncertainty-corner-audit.json`
- `docs/rounds/235_coupled_uncertainty_corner_audit_plan.md`
- `docs/rounds/235_coupled_uncertainty_corner_audit.md`
- status: negative overall, 8/10; continuous corner sufficiency is refuted and
  continuous certification is withheld
## Round 236 adaptive multi-contact precision

- `src/adaptive_multicontact_precision.py`
- `experiments/236_adaptive_multicontact_precision_harness.py`
- `data/round-236-adaptive-multicontact-precision.json`
- `docs/rounds/236_adaptive_multicontact_precision_plan.md`
- `docs/rounds/236_adaptive_multicontact_precision.md`
- status: negative overall, 8/10; finite numerical hull repaired, population point
  support incomplete
## Round 237 active-set multi-contact fallback

- `src/active_set_multicontact.py`
- `experiments/237_active_set_multicontact_fallback_harness.py`
- `data/round-237-active-set-multicontact-fallback.json`
- `docs/rounds/237_active_set_multicontact_fallback_plan.md`
- `docs/rounds/237_active_set_multicontact_fallback.md`
- status: negative overall, 9/10; small-system support repaired, route-specific
  fallback gate rejected
## Round 238 mode-local continuous reachability

- `src/mode_local_reachability.py`
- `experiments/238_mode_local_continuous_reachability_harness.py`
- `data/round-238-mode-local-continuous-reachability.json`
- `docs/rounds/238_mode_local_continuous_reachability_plan.md`
- `docs/rounds/238_mode_local_continuous_reachability.md`
- status: accepted exact continuous demand-box certificate, 10/10 gates
## Round 239 friction-perturbation reachability

- `src/friction_perturbation_reachability.py`
- `experiments/239_friction_perturbation_reachability_harness.py`
- `data/round-239-friction-perturbation-reachability.json`
- `docs/rounds/239_friction_perturbation_reachability_plan.md`
- `docs/rounds/239_friction_perturbation_reachability.md`
- status: accepted conservative continuous demand/friction certificate, 10/10
## Round 240 operator-perturbation reachability

- `src/operator_perturbation_reachability.py`
- `experiments/240_operator_perturbation_reachability_harness.py`
- `data/round-240-operator-perturbation-reachability.json`
- `docs/rounds/240_operator_perturbation_reachability_plan.md`
- `docs/rounds/240_operator_perturbation_reachability.md`
- status: negative overall, 9/10; operator certificate supported, input-taxonomy
  gate rejected
## Round 241 physical operator derivation

- `src/physical_operator_bounds.py`
- `experiments/241_physical_operator_derivation_harness.py`
- `data/round-241-physical-operator-derivation.json`
- `docs/rounds/241_physical_operator_derivation_plan.md`
- `docs/rounds/241_physical_operator_derivation.md`
- status: accepted physical effective-operator derivation and composition, 10/10
## Round 242 full articulated-inertia operator

- `src/full_inertia_operator_bounds.py`
- `experiments/242_full_inertia_operator_harness.py`
- `data/round-242-full-inertia-operator.json`
- `docs/rounds/242_full_inertia_operator_plan.md`
- `docs/rounds/242_full_inertia_operator.md`
- status: accepted full articulated-inertia inverse/operator certificate, 10/10
## Round 242 full articulated-inertia operator

- `src/full_inertia_operator_bounds.py`
- `experiments/242_full_inertia_operator_harness.py`
- `data/round-242-full-inertia-operator.json`
- `docs/rounds/242_full_inertia_operator_plan.md`
- `docs/rounds/242_full_inertia_operator.md`
- status: accepted full articulated-inertia inverse/operator certificate, 10/10
## Round 243 pose-derived contact Jacobians

- `src/planar_kinematic_jacobian.py`
- `experiments/243_pose_derived_jacobian_harness.py`
- `data/round-243-pose-derived-jacobian.json`
- `docs/rounds/243_pose_derived_jacobian_plan.md`
- `docs/rounds/243_pose_derived_jacobian.md`
- status: accepted planar pose/geometry-derived Jacobian composition, 10/10
## Round 244 spatial kinematic Jacobians

- `src/spatial_kinematic_jacobian.py`
- `experiments/244_spatial_kinematic_jacobian_harness.py`
- `data/round-244-spatial-kinematic-jacobian.json`
- `docs/rounds/244_spatial_kinematic_jacobian_plan.md`
- `docs/rounds/244_spatial_kinematic_jacobian.md`
- status: accepted spatial mixed-joint kinematics, 10/10; 3D dynamics unsupported
## Round 245 spatial Coulomb-disk contact

- `src/spatial_coulomb_contact.py`
- `experiments/245_spatial_coulomb_disk_harness.py`
- `data/round-245-spatial-coulomb-disk.json`
- `docs/rounds/245_spatial_coulomb_disk_plan.md`
- `docs/rounds/245_spatial_coulomb_disk.md`
- status: negative overall, 9/10; 3D disk mechanics pass, KKT aggregation fails
## Round 246 conditional spatial KKT certification

- `src/conditional_spatial_kkt.py`
- `experiments/246_conditional_spatial_kkt_harness.py`
- `data/round-246-conditional-spatial-kkt.json`
- `docs/rounds/246_conditional_spatial_kkt_plan.md`
- `docs/rounds/246_conditional_spatial_kkt.md`
- status: accepted regime-specific 3D contact optimality, 10/10
## Round 247 independent spatial multi-contact

- `src/independent_spatial_multicontact.py`
- `experiments/247_independent_spatial_multicontact_harness.py`
- `data/round-247-independent-spatial-multicontact.json`
- `docs/rounds/247_independent_spatial_multicontact_plan.md`
- `docs/rounds/247_independent_spatial_multicontact.md`
- status: accepted independent 3D contact composition, 10/10
## Round 248 coupled spatial multi-contact

- `docs/rounds/248_coupled_spatial_multicontact_plan.md`
- `src/coupled_spatial_multicontact.py`
- `experiments/248_coupled_spatial_multicontact_harness.py`
- `data/round-248-coupled-spatial-multicontact.json`
- `docs/rounds/248_coupled_spatial_multicontact.md`
- status: accepted weakly coupled spatial best-response fixed points, 12/12;
  strong-coupling completeness and uniqueness unsupported

## Round 249 strong-coupling stress audit

- `docs/rounds/249_strong_coupling_stress_plan.md`
- `experiments/249_strong_coupling_stress_harness.py`
- `data/round-249-strong-coupling-stress.json`
- `docs/rounds/249_strong_coupling_stress.md`
- status: accepted empirical stress audit, 10/10 across 400 SPD systems;
  universal convergence and uniqueness remain unproved

## Round 250 coupled-contact contraction certificate

- `src/coupled_contraction_certificate.py`
- `experiments/250_coupled_contraction_certificate_harness.py`
- `data/round-250-coupled-contraction-certificate.json`
- `docs/rounds/250_coupled_contraction_certificate_plan.md`
- `docs/rounds/250_coupled_contraction_certificate.md`
- status: accepted sufficient uniqueness/convergence certificate, 10/10;
  conservative nonacceptance does not imply divergence

## Round 251 hybrid contact persistence

- `src/contact_persistence.py`
- `experiments/251_contact_persistence_harness.py`
- `data/round-251-contact-persistence.json`
- `docs/rounds/251_contact_persistence_plan.md`
- `docs/rounds/251_contact_persistence.md`
- status: accepted deterministic hysteretic contact memory, 10/10; no impulses,
  rigid-body integration, hardware, or execution authority

## Round 252 causal generalized dynamics

- `src/generalized_dynamics.py`
- `experiments/252_generalized_dynamics_harness.py`
- `data/round-252-generalized-dynamics.json`
- `docs/rounds/252_generalized_dynamics_plan.md`
- `docs/rounds/252_generalized_dynamics.md`
- status: accepted Euclidean generalized state transition, 10/10; manifold
  configurations, hardware, and execution authority unsupported

## Round 253 Lie-group spatial pose

- `src/lie_group_pose.py`
- `experiments/253_lie_group_pose_harness.py`
- `data/round-253-lie-group-pose.json`
- `docs/rounds/253_lie_group_pose_plan.md`
- `docs/rounds/253_lie_group_pose.md`
- status: negative overall, 9/10; SO(3) gates pass, long-rollout Cartesian
  accumulation exceeds threshold

## Round 254 compensated pose state

- `src/compensated_lie_group_pose.py`
- `experiments/254_compensated_pose_harness.py`
- `data/round-254-compensated-pose.json`
- `docs/rounds/254_compensated_pose_plan.md`
- `docs/rounds/254_compensated_pose.md`
- status: negative overall, 9/10; Round 253 case repaired, mixed-scale Kahan
  accumulation remains above threshold

## Round 255 expansion-backed pose

- `src/expansion_lie_group_pose.py`
- `experiments/255_expansion_pose_harness.py`
- `data/round-255-expansion-pose.json`
- `docs/rounds/255_expansion_pose_plan.md`
- `docs/rounds/255_expansion_pose.md`
- status: accepted bounded expansion-backed Lie-group pose, 10/10; both prior
  translation regressions repaired without rewriting evidence

## Round 256 spatial rigid-body wrench dynamics

- `src/spatial_rigid_body_dynamics.py`
- `experiments/256_spatial_rigid_body_dynamics_harness.py`
- `data/round-256-spatial-rigid-body-dynamics.json`
- `docs/rounds/256_spatial_rigid_body_dynamics_plan.md`
- `docs/rounds/256_spatial_rigid_body_dynamics.md`
- status: accepted one-body implicit-midpoint spatial dynamics, 10/10;
  articulated/multi-body constraints and authority unsupported

## Round 257 multi-body internal wrench pairs

- `src/multibody_internal_wrenches.py`
- `experiments/257_multibody_internal_wrenches_harness.py`
- `data/round-257-multibody-internal-wrenches.json`
- `docs/rounds/257_multibody_internal_wrenches_plan.md`
- `docs/rounds/257_multibody_internal_wrenches.md`
- status: accepted atomic Newton-third-law multi-body composition, 10/10;
  interaction impulses remain supplied rather than discovered

## Round 258 state-derived pair collision impulse

- `src/pair_collision_impulse.py`
- `experiments/258_pair_collision_impulse_harness.py`
- `data/round-258-pair-collision-impulse.json`
- `docs/rounds/258_pair_collision_impulse_plan.md`
- `docs/rounds/258_pair_collision_impulse.md`
- status: accepted frictionless full-inertia pair-impact derivation, 10/10;
  collision event detection and friction unsupported

## Round 259 continuous sphere collision event

- `src/sphere_collision_event.py`
- `experiments/259_sphere_collision_event_harness.py`
- `data/round-259-sphere-collision-event.json`
- `docs/rounds/259_sphere_collision_event_plan.md`
- `docs/rounds/259_sphere_collision_event.md`
- status: accepted constant-velocity sphere CCD plus impulse, 10/10;
  general shapes, acceleration, broad phase, and friction unsupported

## Round 260 full-coupling frictional pair impact

- `src/frictional_pair_impact.py`
- `experiments/260_frictional_pair_impact_harness.py`
- `data/round-260-frictional-pair-impact.json`
- `docs/rounds/260_frictional_pair_impact_plan.md`
- `docs/rounds/260_frictional_pair_impact.md`
- status: negative overall, 9/10; full-coupling laws pass, symmetric reduction
  misses tangent precision through refinement tie drift

## Round 261 frictional-impact candidate precision

- `src/frictional_pair_impact_precision.py`
- `experiments/261_frictional_impact_precision_harness.py`
- `data/round-261-frictional-impact-precision.json`
- `docs/rounds/261_frictional_impact_precision_plan.md`
- `docs/rounds/261_frictional_impact_precision.md`
- status: negative overall, 9/10; regression repaired to `2.22e-16`, but
  random-population branch-coverage gate omits constructed grid selection

## Round 262 branch-complete frictional-impact evidence

- `experiments/262_frictional_impact_branch_coverage_harness.py`
- `data/round-262-frictional-impact-branch-coverage.json`
- `docs/rounds/262_frictional_impact_branch_coverage_plan.md`
- `docs/rounds/262_frictional_impact_branch_coverage.md`
- status: accepted unchanged tie-aware solver evidence, 10/10; 64 grid,
  64 refined, 32 stick, and 1,000 seeded population cases

## Round 263 simultaneous frictionless impact graph

- `src/simultaneous_frictionless_impact.py`
- `experiments/263_simultaneous_frictionless_impact_harness.py`
- `data/round-263-simultaneous-frictionless-impact.json`
- `docs/rounds/263_simultaneous_frictionless_impact_plan.md`
- `docs/rounds/263_simultaneous_frictionless_impact.md`
- status: negative overall, 9/10; exact coupled contact equations pass, global
  kinetic passivity fails under independent Newton restitution

## Round 264 proposed globally passive simultaneous impact

- `src/globally_passive_simultaneous_impact.py`
- `experiments/264_globally_passive_simultaneous_impact_harness.py`
- `data/round-264-globally-passive-simultaneous-impact.json`
- `docs/rounds/264_globally_passive_simultaneous_impact_plan.md`
- `docs/rounds/264_globally_passive_simultaneous_impact.md`
- status: negative overall, 8/10; clamped compression demand invalidates the
  global energy proof and no expansion cap is observed

## Round 265 full-velocity passive simultaneous impact

- `src/full_velocity_passive_impact.py`
- `experiments/265_full_velocity_passive_impact_harness.py`
- `data/round-265-full-velocity-passive-impact.json`
- `docs/rounds/265_full_velocity_passive_impact_plan.md`
- `docs/rounds/265_full_velocity_passive_impact.md`
- status: accepted, 10/10; full-velocity compression plus capped global expansion
  is nonpenetrating and globally passive across 500 graphs through eight contacts

## Round 266 budgeted polynomial-work passive impact

- `src/budgeted_passive_impact.py`
- `experiments/266_budgeted_passive_impact_harness.py`
- `data/round-266-budgeted-passive-impact.json`
- `docs/rounds/266_budgeted_passive_impact_plan.md`
- `docs/rounds/266_budgeted_passive_impact.md`
- status: accepted, 10/10; certified iterative backend agrees with exact mechanics
  and reaches active sparse chains through 64 contacts

## Round 267 globally passive simultaneous friction ray

- `src/globally_passive_friction_ray.py`
- `experiments/267_globally_passive_friction_ray_harness.py`
- `data/round-267-globally-passive-friction-ray.json`
- `docs/rounds/267_globally_passive_friction_ray_plan.md`
- `docs/rounds/267_globally_passive_friction_ray.md`
- status: accepted, 10/10; graph-wide tangent descent preserves Coulomb cones,
  coupled normal feasibility, and global passivity through eight contacts

## Round 268 product-cone maximum dissipation

- `src/product_cone_maximum_dissipation.py`
- `experiments/268_product_cone_maximum_dissipation_harness.py`
- `data/round-268-product-cone-maximum-dissipation.json`
- `docs/rounds/268_product_cone_maximum_dissipation_plan.md`
- `docs/rounds/268_product_cone_maximum_dissipation.md`
- status: negative overall, 9/10; physical/KKT gates pass for 497 graphs, while
  three solver-success failures safely abstain

## Round 269 certificate-defined cone termination

- `src/certificate_defined_cone_termination.py`
- `experiments/269_certificate_defined_cone_termination_harness.py`
- `data/round-269-certificate-defined-cone-termination.json`
- `docs/rounds/269_certificate_defined_cone_termination_plan.md`
- `docs/rounds/269_certificate_defined_cone_termination.md`
- status: negative overall, 9/10; three cases recover by KKT certificate, but a
  recovered cone violation exceeds the tighter physical gate

## Round 270 radially polished cone certificate

- `src/radially_polished_cone_certificate.py`
- `experiments/270_radially_polished_cone_certificate_harness.py`
- `data/round-270-radially-polished-cone-certificate.json`
- `docs/rounds/270_radially_polished_cone_certificate_plan.md`
- `docs/rounds/270_radially_polished_cone_certificate.md`
- status: accepted, 10/10; three marginal candidates are uniformly contracted
  and fully recertified while 497 prior successes remain exact

## Round 271 spatial stick-slip memory

- `src/spatial_stick_slip_memory.py`
- `experiments/271_spatial_stick_slip_memory_harness.py`
- `data/round-271-spatial-stick-slip-memory.json`
- `docs/rounds/271_spatial_stick_slip_memory_plan.md`
- `docs/rounds/271_spatial_stick_slip_memory.md`
- status: accepted, 10/10; spatial tangent memory transports across rotating
  normals and classifies stick/slip without inventing impulses

## Round 272 spatial elastoplastic friction

- `src/spatial_elastoplastic_friction.py`
- `experiments/272_spatial_elastoplastic_friction_harness.py`
- `data/round-272-spatial-elastoplastic-friction.json`
- `docs/rounds/272_spatial_elastoplastic_friction_plan.md`
- `docs/rounds/272_spatial_elastoplastic_friction.md`
- status: accepted, 10/10; transported memory produces passive Hookean/Coulomb
  internal tractions with radial plastic return

## Round 273 persistent normal Moreau step

- `src/persistent_normal_moreau_step.py`
- `experiments/273_persistent_normal_moreau_step_harness.py`
- `data/round-273-persistent-normal-moreau-step.json`
- `docs/rounds/273_persistent_normal_moreau_step_plan.md`
- `docs/rounds/273_persistent_normal_moreau_step.md`
- status: negative overall, 9/10; persistent mechanics pass, but the reduction
  compares against pre-free-stage rather than free-stage velocity

## Round 274 free-stage normal reduction

- `experiments/274_free_stage_normal_reduction_harness.py`
- `data/round-274-free-stage-normal-reduction.json`
- `docs/rounds/274_free_stage_normal_reduction_plan.md`
- `docs/rounds/274_free_stage_normal_reduction.md`
- status: accepted unchanged solver evidence, 10/10; 500 free-stage projections
  match the accepted inelastic law exactly

## Round 275 sequential elastoplastic-Moreau audit

- `src/sequential_elastoplastic_moreau.py`
- `experiments/275_sequential_elastoplastic_moreau_audit_harness.py`
- `data/round-275-sequential-elastoplastic-moreau-audit.json`
- `docs/rounds/275_sequential_elastoplastic_moreau_audit_plan.md`
- `docs/rounds/275_sequential_elastoplastic_moreau_audit.md`
- status: negative overall, 8/10; sequential child composition violates final
  normal feasibility and combined energy despite valid child certificates

## Round 276 joint implicit elastoplastic contact

- `src/joint_implicit_elastoplastic_contact.py`
- `experiments/276_joint_implicit_elastoplastic_contact_harness.py`
- `data/round-276-joint-implicit-elastoplastic-contact.json`
- `docs/rounds/276_joint_implicit_elastoplastic_contact_plan.md`
- `docs/rounds/276_joint_implicit_elastoplastic_contact.md`
- status: negative overall, 9/10; joint mechanics pass on 498 graphs, but an
  exact-zero gate rejects `8.80e-32` dissipation roundoff

## Round 277 tolerance-consistent joint evidence

- `experiments/277_tolerance_consistent_joint_evidence_harness.py`
- `data/round-277-tolerance-consistent-joint-evidence.json`
- `docs/rounds/277_tolerance_consistent_joint_evidence_plan.md`
- `docs/rounds/277_tolerance_consistent_joint_evidence.md`
- status: negative overall, 9/10; tolerance repair is valid, but one fresh
  single-contact graph safely abstains

## Round 278 single-contact regime completeness

- `src/single_contact_regime_audit.py`
- `src/paradox_aware_joint_contact.py`
- `experiments/278_single_contact_regime_completeness_harness.py`
- `data/round-278-single-contact-regime-completeness.json`
- `docs/rounds/278_single_contact_regime_completeness_plan.md`
- `docs/rounds/278_single_contact_regime_completeness.md`
- status: accepted, 10/10; exact regime enumeration classifies the Round 277
  abstention as numerical search failure

## Round 279 exact-assisted joint solver

- `src/joint_implicit_elastoplastic_contact.py`
- `experiments/279_exact_assisted_joint_solver_harness.py`
- `data/round-279-exact-assisted-joint-solver.json`
- `docs/rounds/279_exact_assisted_joint_solver_plan.md`
- `docs/rounds/279_exact_assisted_joint_solver.md`
- status: accepted, 10/10; all frozen and 1,000 fresh one-contact cases certify
  under unchanged physical certificates

## Round 280 multicontact block-regime seeds

- `src/multicontact_block_regime_seed.py`
- `src/joint_implicit_elastoplastic_contact.py`
- `experiments/280_multicontact_block_regime_seed_harness.py`
- `data/round-280-multicontact-block-regime-seeds.json`
- `docs/rounds/280_multicontact_block_regime_seed_plan.md`
- `docs/rounds/280_multicontact_block_regime_seed.md`
- status: accepted exploratory evidence, 10/10; opt-in assistance certifies
  300/300 versus baseline 294/300

## Round 281 multicontact assistance promotion

- `src/joint_implicit_elastoplastic_contact.py`
- `experiments/281_multicontact_assistance_promotion_harness.py`
- `data/round-281-multicontact-assistance-promotion.json`
- `docs/rounds/281_multicontact_assistance_promotion_plan.md`
- `docs/rounds/281_multicontact_assistance_promotion.md`
- status: accepted, 10/10; assistance is default for bounded multicontact solves

## Round 282 non-enumerative contact operator

- `src/non_enumerative_contact_operator.py`
- `experiments/282_non_enumerative_contact_operator_harness.py`
- `data/round-282-non-enumerative-contact-operator.json`
- `docs/rounds/282_non_enumerative_contact_operator_plan.md`
- `docs/rounds/282_non_enumerative_contact_operator.md`
- status: accepted research operator, 10/10; 32/32 through 64 contacts with no
  active-mask enumeration, not yet integrated with bodies

## Round 283 non-enumerative spatial contact step

- `src/non_enumerative_spatial_contact.py`
- `src/non_enumerative_contact_operator.py`
- `experiments/283_non_enumerative_spatial_step_harness.py`
- `data/round-283-non-enumerative-spatial-contact-step.json`
- `docs/rounds/283_non_enumerative_spatial_step_plan.md`
- `docs/rounds/283_non_enumerative_spatial_step.md`
- status: negative overall, 9/10; mechanics pass but exact-zero energy evidence
  conflicts with the declared numerical tolerance

## Round 284 tolerance-consistent non-enumerative spatial evidence

- `experiments/284_tolerance_consistent_non_enumerative_spatial_harness.py`
- `data/round-284-tolerance-consistent-non-enumerative-spatial.json`
- `docs/rounds/284_tolerance_consistent_non_enumerative_spatial_plan.md`
- `docs/rounds/284_tolerance_consistent_non_enumerative_spatial.md`
- status: accepted, 10/10; unchanged certified spatial mechanics are
  conditionally accepted under the declared tolerance


## Round 285 certified contact-solver router

- `src/certified_contact_solver_router.py`
- `experiments/285_certified_contact_solver_router_harness.py`
- `data/round-285-certified-contact-solver-router.json`
- `docs/rounds/285_certified_contact_solver_router_plan.md`
- `docs/rounds/285_certified_contact_solver_router.md`
- status: accepted, 10/10; deterministic cross-check/primary/fallback/large
  routing is accepted for fail-closed simulation

## Round 286 temporal changing-contact world

- `src/contact_memory_reconciliation.py`
- `src/temporal_contact_world.py`
- `experiments/286_temporal_contact_world_harness.py`
- `data/round-286-temporal-changing-contact-world.json`
- `docs/rounds/286_temporal_contact_world_plan.md`
- `docs/rounds/286_temporal_contact_world.md`
- status: negative overall, 9/10; mechanics pass but atomic refusal injection
  was ineffective

## Round 287 atomic temporal transition replay

- `experiments/287_atomic_temporal_transition_replay_harness.py`
- `data/round-287-atomic-temporal-transition-replay.json`
- `docs/rounds/287_atomic_temporal_transition_replay_plan.md`
- `docs/rounds/287_atomic_temporal_transition_replay.md`
- status: accepted, 10/10; hash-frozen temporal mechanics atomically reject a
  guaranteed routing refusal without prior-state mutation

## Round 288 uncertainty-aware contact tracking

- `src/structured_contact_tracker.py`
- `experiments/288_uncertainty_aware_contact_tracking_harness.py`
- `data/round-288-uncertainty-aware-contact-tracking.json`
- `docs/rounds/288_uncertainty_aware_contact_tracking_plan.md`
- `docs/rounds/288_uncertainty_aware_contact_tracking.md`
- status: accepted, 10/10; structured noisy detections retain identity and
  suppress ambiguous physical outputs

## Round 289 observed temporal world

- `src/observed_temporal_world.py`
- `experiments/289_observed_temporal_world_harness.py`
- `data/round-289-observed-temporal-world.json`
- `docs/rounds/289_observed_temporal_world_plan.md`
- `docs/rounds/289_observed_temporal_world.md`
- status: accepted, 10/10; structured uncertain observations atomically update
  the certified temporal simulation world

## Round 290 calibrated contact sensor adapter

- `src/calibrated_contact_sensor_adapter.py`
- `experiments/290_calibrated_contact_sensor_adapter_harness.py`
- `data/round-290-calibrated-contact-sensor-adapter.json`
- `docs/rounds/290_calibrated_contact_sensor_adapter_plan.md`
- `docs/rounds/290_calibrated_contact_sensor_adapter.md`
- status: accepted, 10/10; three calibrated nonvisual semantic modalities fuse
  with provenance and conflict refusal

## Round 291 sensor-driven certified physical world

- `src/sensor_driven_physical_world.py`
- `experiments/291_sensor_driven_physical_world_harness.py`
- `data/round-291-sensor-driven-certified-physical-world.json`
- `docs/rounds/291_sensor_driven_physical_world_plan.md`
- `docs/rounds/291_sensor_driven_physical_world.md`
- status: accepted, 10/10; calibrated nonvisual sensor semantics atomically
  drive the certified temporal physical world

## Round 292 counterfactual wrench-action reasoning

- `src/counterfactual_wrench_action_reasoner.py`
- `experiments/292_counterfactual_wrench_action_reasoning_harness.py`
- `data/round-292-counterfactual-wrench-action-reasoning.json`
- `docs/rounds/292_counterfactual_wrench_action_reasoning_plan.md`
- `docs/rounds/292_counterfactual_wrench_action_reasoning.md`
- status: accepted proposal-only reasoning, 10/10; no execution authority

## Round 293 certified beam wrench planning

- `src/certified_beam_wrench_planner.py`
- `experiments/293_certified_beam_wrench_planning_harness.py`
- `data/round-293-certified-beam-wrench-planning.json`
- `docs/rounds/293_certified_beam_wrench_planning_plan.md`
- `docs/rounds/293_certified_beam_wrench_planning.md`
- status: negative overall, 8/10; planner mechanics pass but two exact evaluation
  expectations are invalid

## Round 294 corrected certified beam-planning evidence

- `experiments/294_corrected_beam_planning_evidence_harness.py`
- `data/round-294-corrected-certified-beam-planning-evidence.json`
- `docs/rounds/294_corrected_beam_planning_evidence_plan.md`
- `docs/rounds/294_corrected_beam_planning_evidence.md`
- status: accepted proposal-only multi-step planning, 10/10; planner source
  unchanged from Round 293

## Round 295 scenario-robust wrench planning

- `src/scenario_robust_wrench_planner.py`
- `experiments/295_scenario_robust_wrench_planning_harness.py`
- `data/round-295-scenario-robust-certified-wrench-planning.json`
- `docs/rounds/295_scenario_robust_wrench_planning_plan.md`
- `docs/rounds/295_scenario_robust_wrench_planning.md`
- status: negative overall, 9/10; robustness passes but exact sequence assertion
  is invalid

## Round 296 corrected scenario-robust planning evidence

- `experiments/296_corrected_scenario_robust_planning_harness.py`
- `data/round-296-corrected-scenario-robust-planning-evidence.json`
- `docs/rounds/296_corrected_scenario_robust_planning_plan.md`
- `docs/rounds/296_corrected_scenario_robust_planning.md`
- status: accepted finite-scenario proposal planning, 10/10; planner source
  unchanged from Round 295

## Round 297 certified robust feedback reasoning

- `src/certified_robust_feedback.py`
- `experiments/297_certified_robust_feedback_harness.py`
- `data/round-297-certified-robust-feedback-reasoning.json`
- `docs/rounds/297_certified_robust_feedback_plan.md`
- `docs/rounds/297_certified_robust_feedback.md`
- status: negative overall, 8/10; one-step certificates lack recursive feasibility

## Round 298 corrected robust feedback evidence

- `experiments/298_corrected_robust_feedback_harness.py`
- `data/round-298-corrected-robust-feedback-evidence.json`
- `docs/rounds/298_corrected_robust_feedback_plan.md`
- `docs/rounds/298_corrected_robust_feedback.md`
- status: negative overall, 8/10; scalar slack fails on the broader state lattice

## Round 299 task-metric robust feedback

- `src/certified_robust_feedback.py`
- `experiments/299_task_metric_feedback_harness.py`
- `data/round-299-task-metric-robust-feedback.json`
- `docs/rounds/299_task_metric_feedback_plan.md`
- `docs/rounds/299_task_metric_feedback.md`
- status: accepted finite-lattice x-task feedback, 10/10; metrics must be PSD and
  supported by the action span

## Round 300 robust CLF-CBF feedback

- `src/certified_safe_feedback.py`
- `experiments/300_robust_clf_cbf_feedback_harness.py`
- `data/round-300-robust-clf-cbf-feedback.json`
- `docs/rounds/300_robust_clf_cbf_feedback_plan.md`
- `docs/rounds/300_robust_clf_cbf_feedback.md`
- status: accepted finite-scenario linear-barrier filtering, 10/10

## Round 301 environment-derived safety barriers

- `src/environment_barrier_derivation.py`
- `experiments/301_environment_derived_barriers_harness.py`
- `data/round-301-environment-derived-barriers.json`
- `docs/rounds/301_environment_derived_barriers_plan.md`
- `docs/rounds/301_environment_derived_barriers.md`
- status: negative overall, 7/10; compliant gaps require solver-coordinate barriers

## Round 302 contact-coordinate safety barriers

- `src/certified_contact_safe_feedback.py`
- `experiments/302_contact_coordinate_barriers_harness.py`
- `data/round-302-contact-coordinate-barriers.json`
- `docs/rounds/302_contact_coordinate_barriers_plan.md`
- `docs/rounds/302_contact_coordinate_barriers.md`
- status: negative overall, 9/10; exact nonsmooth gap covariance gate fails

## Round 303 corrected contact-barrier covariance evidence

- `experiments/303_corrected_contact_barrier_evidence_harness.py`
- `data/round-303-corrected-contact-barrier-evidence.json`
- `docs/rounds/303_corrected_contact_barrier_evidence_plan.md`
- `docs/rounds/303_corrected_contact_barrier_evidence.md`
- status: accepted tracked-contact nonpenetration, 10/10; sources frozen

## Round 304 uncertain swept-volume barriers

- `src/certified_swept_volume_feedback.py`
- `experiments/304_uncertain_swept_volume_barriers_harness.py`
- `data/round-304-uncertain-swept-volume-safety.json`
- `docs/rounds/304_uncertain_swept_volume_barriers_plan.md`
- `docs/rounds/304_uncertain_swept_volume_barriers.md`
- status: negative overall, 9/10; cross-library action-label gate is invalid

## Round 305 corrected swept-volume covariance evidence

- `experiments/305_corrected_swept_volume_evidence_harness.py`
- `data/round-305-corrected-swept-volume-evidence.json`
- `docs/rounds/305_corrected_swept_volume_evidence_plan.md`
- `docs/rounds/305_corrected_swept_volume_evidence.md`
- status: accepted uncertain spherical swept-volume safety, 10/10; source frozen

## Round 306 noncontact obstacle-belief tracking

- `src/noncontact_obstacle_tracker.py`
- `experiments/306_noncontact_obstacle_belief_tracking_harness.py`
- `data/round-306-noncontact-obstacle-belief-tracking.json`
- `docs/rounds/306_noncontact_obstacle_belief_tracking_plan.md`
- `docs/rounds/306_noncontact_obstacle_belief_tracking.md`
- status: accepted persistent spherical noncontact beliefs, 10/10

## Round 307 oriented-ellipsoid swept-volume safety

- `src/certified_ellipsoid_swept_feedback.py`
- `experiments/307_oriented_ellipsoid_swept_volume_harness.py`
- `data/round-307-oriented-ellipsoid-swept-volume.json`
- `docs/rounds/307_oriented_ellipsoid_swept_volume_plan.md`
- `docs/rounds/307_oriented_ellipsoid_swept_volume.md`
- status: accepted fixed-orientation ellipsoid swept-volume safety, 10/10

## Round 308 frame-covariant ellipsoid extent beliefs

- `src/noncontact_extent_tracker.py`
- `experiments/308_frame_covariant_extent_beliefs_harness.py`
- `data/round-308-frame-covariant-extent-beliefs.json`
- `docs/rounds/308_frame_covariant_extent_beliefs_plan.md`
- `docs/rounds/308_frame_covariant_extent_beliefs.md`
- status: accepted persistent estimated SPD ellipsoid extents, 10/10

## Round 309 rotating-ellipsoid swept-volume safety

- `src/certified_rotating_ellipsoid_feedback.py`
- `experiments/309_rotating_ellipsoid_sweep_harness.py`
- `data/round-309-rotating-ellipsoid-sweep.json`
- `docs/rounds/309_rotating_ellipsoid_sweep_plan.md`
- `docs/rounds/309_rotating_ellipsoid_sweep.md`
- status: accepted constant-angular-velocity ellipsoid swept safety, 10/10

## Rounds 310-311 extent-derived rotation state

- `src/extent_rotation_state_estimator.py`
- `experiments/310_extent_rotation_state_estimation_harness.py`
- `data/round-310-extent-rotation-state-estimation.json`
- `docs/rounds/310_extent_rotation_state_estimation_plan.md`
- `docs/rounds/310_extent_rotation_state_estimation.md`
- `experiments/311_corrected_rotation_state_harness.py`
- `data/round-311-corrected-rotation-state-estimation.json`
- `docs/rounds/311_corrected_rotation_state_plan.md`
- `docs/rounds/311_corrected_rotation_state.md`
- status: negative 6/10 then 9/10; angular initialization remains invalid

## Round 312 corrected angular initialization

- `experiments/312_corrected_angular_initialization_harness.py`
- `data/round-312-corrected-angular-initialization.json`
- `docs/rounds/312_corrected_angular_initialization_plan.md`
- `docs/rounds/312_corrected_angular_initialization.md`
- status: accepted identifiable constant-angular-velocity estimation, 10/10

## Round 313 angular-acceleration beliefs

- `src/extent_angular_acceleration_estimator.py`
- `experiments/313_angular_acceleration_beliefs_harness.py`
- `data/round-313-angular-acceleration-beliefs.json`
- `docs/rounds/313_angular_acceleration_beliefs_plan.md`
- `docs/rounds/313_angular_acceleration_beliefs.md`
- status: negative overall, 8/10; reacquisition observability and fixture fail

## Round 314 corrected angular acceleration

- `src/extent_angular_acceleration_estimator.py`
- `src/certified_rotating_ellipsoid_feedback.py`
- `experiments/314_corrected_acceleration_reacquisition_harness.py`
- `data/round-314-corrected-angular-acceleration.json`
- `docs/rounds/314_corrected_acceleration_reacquisition_plan.md`
- `docs/rounds/314_corrected_angular_acceleration.md`
- status: accepted declared constant-angular-acceleration boundary, 10/10

## Round 315 adaptive rotational model mismatch

- `docs/rounds/315_adaptive_rotational_model_mismatch_plan.md`
- `src/adaptive_rotational_model_monitor.py`
- `experiments/315_adaptive_rotational_model_mismatch_harness.py`
- `data/round-315-adaptive-rotational-model-mismatch.json`
- `docs/rounds/315_adaptive_rotational_model_mismatch.md`
- status: negative overall, 9/10; pre-observation causality gate fails

## Round 316 bounded angular-jerk reachable sets

- `docs/rounds/316_bounded_angular_jerk_reachable_set_plan.md`
- `src/certified_rotating_ellipsoid_feedback.py`
- `experiments/316_bounded_angular_jerk_reachable_set_harness.py`
- `data/round-316-bounded-angular-jerk-reachable-set.json`
- `docs/rounds/316_bounded_angular_jerk_reachable_set.md`
- status: accepted conditional bounded-angular-jerk safety, 10/10

## Round 317 angular-jerk bound calibration

- `docs/rounds/317_angular_jerk_bound_calibration_plan.md`
- `src/angular_jerk_conformal_calibration.py`
- `experiments/317_angular_jerk_bound_calibration_harness.py`
- `data/round-317-angular-jerk-bound-calibration.json`
- `docs/rounds/317_angular_jerk_bound_calibration.md`
- status: negative overall, 9/10; exact decimal fixture equality fails

## Round 318 exact jerk-calibration representation

- `docs/rounds/318_exact_jerk_calibration_representation_plan.md`
- `src/integer_angular_jerk_calibration.py`
- `experiments/318_exact_jerk_calibration_representation_harness.py`
- `data/round-318-exact-jerk-calibration-representation.json`
- `docs/rounds/318_exact_jerk_calibration_representation.md`
- status: accepted exact integer jerk calibration and dispatch, 10/10

## Round 319 sensor-derived angular jerk

- `docs/rounds/319_sensor_derived_angular_jerk_plan.md`
- `src/sensor_angular_jerk.py`
- `experiments/319_sensor_derived_angular_jerk_harness.py`
- `data/round-319-sensor-derived-angular-jerk.json`
- `docs/rounds/319_sensor_derived_angular_jerk.md`
- status: accepted synthetic bounded-noise sensor jerk extraction, 10/10

## Round 320 orientation-noise bound calibration

- `docs/rounds/320_orientation_noise_bound_calibration_plan.md`
- `src/orientation_noise_calibration.py`
- `experiments/320_orientation_noise_bound_calibration_harness.py`
- `data/round-320-orientation-noise-bound-calibration.json`
- `docs/rounds/320_orientation_noise_bound_calibration.md`
- status: accepted provenance-bound orientation-noise calibration, 10/10

## Round 321 anytime coverage-drift monitoring

- `docs/rounds/321_anytime_coverage_drift_monitor_plan.md`
- `src/coverage_drift_monitor.py`
- `experiments/321_anytime_coverage_drift_monitor_harness.py`
- `data/round-321-anytime-coverage-drift-monitor.json`
- `docs/rounds/321_anytime_coverage_drift_monitor.md`
- status: accepted labeled anytime-valid drift monitoring, 10/10

## Round 322 delayed-label commitment ledger

- `docs/rounds/322_delayed_label_commitment_ledger_plan.md`
- `src/delayed_label_ledger.py`
- `experiments/322_delayed_label_commitment_ledger_harness.py`
- `data/round-322-delayed-label-commitment-ledger.json`
- `docs/rounds/322_delayed_label_commitment_ledger.md`
- status: accepted delayed-label commitment and censoring semantics, 10/10

## Round 323 no-code calibration bundle

- `docs/rounds/323_no_code_calibration_bundle_plan.md`
- `src/no_code_calibration_bundle.py`
- `experiments/323_no_code_calibration_bundle_harness.py`
- `data/round-323-no-code-calibration-bundle.json`
- `docs/rounds/323_no_code_calibration_bundle.md`
- status: accepted JSON-only calibration bundle compiler, 10/10

## Round 324 portable bundle runtime ABI

- `docs/rounds/324_portable_bundle_runtime_abi_plan.md`
- `src/portable_bundle_runtime.py`
- `experiments/324_portable_bundle_runtime_abi_harness.py`
- `data/round-324-portable-bundle-runtime-abi.json`
- `docs/rounds/324_portable_bundle_runtime_abi.md`
- status: accepted minimal Python portable runtime ABI, 10/10

## Round 325 language-neutral ABI conformance

- `docs/rounds/325_language_neutral_abi_conformance_plan.md`
- `specs/portable_bundle_abi_v1.md`
- `tools/portable_bundle_verifier.mjs`
- `experiments/325_language_neutral_abi_conformance_harness.py`
- `data/round-325-abi-golden-manifest.json`
- `data/round-325-language-neutral-abi-conformance.json`
- `docs/rounds/325_language_neutral_abi_conformance.md`
- status: negative overall, 7/10; numeric wrappers leak into public output

## Round 326 corrected JavaScript public view

- `docs/rounds/326_corrected_javascript_public_view_plan.md`
- `tools/portable_bundle_verifier.mjs`
- `experiments/326_corrected_javascript_public_view_harness.py`
- `data/round-326-abi-conformance-manifest.json`
- `data/round-326-corrected-javascript-public-view.json`
- `docs/rounds/326_corrected_javascript_public_view.md`
- status: accepted Python/JavaScript public configuration conformance, 10/10

## Round 327 C++17 robotics ABI conformance

- `docs/rounds/327_cpp_robotics_abi_conformance_plan.md`
- `native/portable_bundle_verifier.cpp`
- `experiments/327_cpp_robotics_abi_conformance_harness.py`
- `data/round-327-cpp-robotics-abi-conformance.json`
- `docs/rounds/327_cpp_robotics_abi_conformance.md`
- status: accepted Python/JavaScript/C++17 ABI conformance, 10/10

## Round 328 native bounded-jerk safety kernel

- `docs/rounds/328_native_bounded_jerk_safety_kernel_plan.md`
- `native/bounded_jerk_safety_kernel.cpp`
- `experiments/328_native_bounded_jerk_safety_kernel_harness.py`
- `data/round-328-native-bounded-jerk-safety-kernel.json`
- `docs/rounds/328_native_bounded_jerk_safety_kernel.md`
- status: accepted native finite-geometry reference, 10/10

## Round 329 native multi-obstacle action filter

- `docs/rounds/329_native_multi_obstacle_action_filter_plan.md`
- `native/multi_obstacle_action_filter.cpp`
- `experiments/329_native_multi_obstacle_action_filter_harness.py`
- `data/round-329-native-multi-obstacle-action-filter.json`
- `docs/rounds/329_native_multi_obstacle_action_filter.md`
- status: accepted deterministic native all-pairs proposal filter, 10/10

## Round 330 versioned native C action-filter ABI

- `docs/rounds/330_versioned_native_c_action_filter_abi_plan.md`
- `native/worldmodel_action_filter.h`
- `native/worldmodel_action_filter.cpp`
- `native/worldmodel_action_filter_c_consumer.c`
- `experiments/330_versioned_native_c_action_filter_abi_harness.py`
- `data/round-330-versioned-native-c-action-filter-abi.json`
- `docs/rounds/330_versioned_native_c_action_filter_abi.md`
- status: accepted versioned C ABI on MSVC x64, 11/11

## Round 331 cross-toolchain native SDK package

- `docs/rounds/331_cross_toolchain_native_sdk_package_plan.md`
- `.gitignore`
- `CMakeLists.txt`
- `cmake/WorldModelActionFilterConfig.cmake.in`
- `cmake/worldmodel-action-filter-metadata.json.in`
- `examples/native_sdk_consumer/CMakeLists.txt`
- `examples/native_sdk_consumer/main.c`
- `experiments/331_cross_toolchain_native_sdk_package_harness.py`
- `data/round-331-cross-toolchain-native-sdk-package.json`
- `docs/rounds/331_cross_toolchain_native_sdk_package.md`
- status: accepted relocatable MSVC x64 SDK, 10/10; GCC/Clang untested

## Round 332 articulated-body action grouping

- `docs/rounds/332_articulated_body_action_grouping_plan.md`
- `native/worldmodel_action_filter.h`
- `native/worldmodel_action_filter.cpp`
- `native/worldmodel_articulated_filter_c_consumer.c`
- `experiments/332_articulated_body_action_grouping_harness.py`
- `data/round-332-articulated-body-action-grouping.json`
- `docs/rounds/332_articulated_body_action_grouping.md`
- status: accepted grouped articulated-body proposal filter, 10/10

## Round 333 native screw-axis forward kinematics

- `docs/rounds/333_native_screw_axis_forward_kinematics_plan.md`
- `native/worldmodel_kinematics.h`
- `native/worldmodel_kinematics.cpp`
- `native/worldmodel_kinematics_c_consumer.c`
- `experiments/333_native_screw_axis_forward_kinematics_harness.py`
- `data/round-333-native-screw-axis-forward-kinematics.json`
- `docs/rounds/333_native_screw_axis_forward_kinematics.md`
- status: accepted native rigid-tree kinematics, 10/10

## Round 334 conservative joint-interpolation cover

- `docs/rounds/334_conservative_joint_interpolation_cover_plan.md`
- `native/worldmodel_trajectory_cover.h`
- `native/worldmodel_trajectory_cover.cpp`
- `native/worldmodel_trajectory_cover_c_consumer.c`
- `experiments/334_conservative_joint_interpolation_cover_harness.py`
- `data/round-334-conservative-joint-interpolation-cover.json`
- `docs/rounds/334_conservative_joint_interpolation_cover.md`
- status: accepted nested analytic joint-interpolation cover, 10/10

## Round 335 streaming trajectory-cover obstacle filter

- `docs/rounds/335_streaming_trajectory_cover_obstacle_filter_plan.md`
- `native/worldmodel_trajectory_filter.h`
- `native/worldmodel_trajectory_filter.cpp`
- `native/worldmodel_trajectory_filter_c_consumer.c`
- `experiments/335_streaming_trajectory_cover_obstacle_filter_harness.py`
- `data/round-335-streaming-trajectory-cover-obstacle-filter.json`
- `docs/rounds/335_streaming_trajectory_cover_obstacle_filter.md`
- status: accepted full-cover external-obstacle certification, 9/9

## Round 336 articulated self-collision cover

- `docs/rounds/336_articulated_self_collision_cover_plan.md`
- `native/worldmodel_self_collision.h`
- `native/worldmodel_self_collision.cpp`
- `native/worldmodel_self_collision_c_consumer.c`
- `experiments/336_articulated_self_collision_cover_harness.py`
- `data/round-336-articulated-self-collision-cover.json`
- `docs/rounds/336_articulated_self_collision_cover.md`
- status: accepted conservative self-collision rejection, 10/10

## Round 337 unified geometric trajectory certificate

- `docs/rounds/337_unified_geometric_trajectory_certificate_plan.md`
- `native/worldmodel_unified_certificate.h`
- `native/worldmodel_unified_certificate.cpp`
- `native/worldmodel_unified_certificate_c_consumer.c`
- `experiments/337_unified_geometric_trajectory_certificate_harness.py`
- `data/round-337-unified-geometric-trajectory-certificate.json`
- `docs/rounds/337_unified_geometric_trajectory_certificate.md`
- status: accepted atomic geometric composition, 9/9

## Round 338 joint-rate and acceleration feasibility

- `docs/rounds/338_joint_rate_acceleration_feasibility_plan.md`
- `native/worldmodel_rate_feasibility.h`
- `native/worldmodel_rate_feasibility.cpp`
- `native/worldmodel_rate_feasibility_c_consumer.c`
- `experiments/338_joint_rate_acceleration_feasibility_harness.py`
- `data/round-338-joint-rate-acceleration-feasibility.json`
- `docs/rounds/338_joint_rate_acceleration_feasibility.md`
- status: accepted analytic rate/acceleration certificate, 9/9

## Round 339 native rigid-tree inverse dynamics

- `docs/rounds/339_native_rigid_tree_inverse_dynamics_plan.md`
- `native/worldmodel_inverse_dynamics.h`
- `native/worldmodel_inverse_dynamics.cpp`
- `native/worldmodel_inverse_dynamics_c_consumer.c`
- `experiments/339_native_rigid_tree_inverse_dynamics_harness.py`
- `data/round-339-native-rigid-tree-inverse-dynamics.json`
- `docs/rounds/339_native_rigid_tree_inverse_dynamics.md`
- status: accepted native rigid-tree inverse dynamics, 10/10

## Round 340 actuator effort-speed feasibility

- `docs/rounds/340_actuator_effort_speed_feasibility_plan.md`
- `native/worldmodel_actuator_feasibility.h`
- `native/worldmodel_actuator_feasibility.cpp`
- `native/worldmodel_actuator_feasibility_c_consumer.c`
- `experiments/340_actuator_effort_speed_feasibility_harness.py`
- `data/round-340-actuator-effort-speed-feasibility.json`
- `docs/rounds/340_actuator_effort_speed_feasibility.md`
- status: accepted actuator effort-speed feasibility, 10/10

## Round 341 actuator thermal-electrical state

- `docs/rounds/341_actuator_thermal_electrical_state_plan.md`
- `native/worldmodel_electrothermal.h`
- `native/worldmodel_electrothermal.cpp`
- `native/worldmodel_electrothermal_c_consumer.c`
- `experiments/341_actuator_thermal_electrical_state_harness.py`
- `data/round-341-actuator-thermal-electrical-state.json`
- `docs/rounds/341_actuator_thermal_electrical_state.md`
- status: accepted actuator electrothermal state, 10/10

## Round 342 atomic physical-feasibility composition

- `docs/rounds/342_atomic_physical_feasibility_composition_plan.md`
- `native/worldmodel_physical_certificate.h`
- `native/worldmodel_physical_certificate.cpp`
- `native/worldmodel_physical_certificate_c_consumer.c`
- `experiments/342_atomic_physical_feasibility_composition_harness.py`
- `data/round-342-atomic-physical-feasibility-composition.json`
- `docs/rounds/342_atomic_physical_feasibility_composition.md`
- status: accepted atomic physical-feasibility composition, 10/10

## Round 343 shared-bus and battery feasibility

- `docs/rounds/343_shared_bus_battery_feasibility_plan.md`
- `native/worldmodel_shared_bus.h`
- `native/worldmodel_shared_bus.cpp`
- `native/worldmodel_shared_bus_c_consumer.c`
- `experiments/343_shared_bus_battery_feasibility_harness.py`
- `data/round-343-shared-bus-battery-feasibility.json`
- `docs/rounds/343_shared_bus_battery_feasibility.md`
- status: accepted shared-bus/source feasibility, 10/10

## Round 344 floating-base contact feasibility

- `docs/rounds/344_floating_base_contact_feasibility_plan.md`
- `native/worldmodel_floating_contact.h`
- `native/worldmodel_floating_contact.cpp`
- `native/worldmodel_floating_contact_c_consumer.c`
- `experiments/344_floating_base_contact_feasibility_harness.py`
- `data/round-344-floating-base-contact-feasibility.json`
- `docs/rounds/344_floating_base_contact_feasibility.md`
- status: accepted declared-contact floating-base feasibility, 10/10

## Round 345 atomic floating physical certificate

- `docs/rounds/345_atomic_floating_physical_certificate_plan.md`
- `native/worldmodel_floating_physical_certificate.h`
- `native/worldmodel_floating_physical_certificate.cpp`
- `native/worldmodel_floating_physical_certificate_c_consumer.c`
- `experiments/345_atomic_floating_physical_certificate_harness.py`
- `data/round-345-atomic-floating-physical-certificate.json`
- `docs/rounds/345_atomic_floating_physical_certificate.md`
- status: accepted atomic floating whole-body certificate, 10/10

## Round 346 contact-mode transition reasoning

- `docs/rounds/346_contact_mode_transition_reasoning_plan.md`
- `native/worldmodel_contact_mode.h`
- `native/worldmodel_contact_mode.cpp`
- `native/worldmodel_contact_mode_c_consumer.c`
- `experiments/346_contact_mode_transition_reasoning_harness.py`
- `data/round-346-contact-mode-transition-reasoning.json`
- `docs/rounds/346_contact_mode_transition_reasoning.md`
- status: bounded acceptance for independent contact-space blocks, 10/10

## Round 347 coupled spatial contact mobility

- `docs/rounds/347_coupled_spatial_contact_mobility_plan.md`
- `native/worldmodel_coupled_impact.h`
- `native/worldmodel_coupled_impact.cpp`
- `native/worldmodel_coupled_impact_c_consumer.c`
- `experiments/347_coupled_spatial_contact_mobility_harness.py`
- `data/round-347-coupled-spatial-contact-mobility.json`
- `docs/rounds/347_coupled_spatial_contact_mobility.md`
- status: accepted dense coupled instantaneous impact, 10/10

## Round 348 compliant persistent contact dynamics

- `docs/rounds/348_compliant_persistent_contact_dynamics_plan.md`
- `docs/rounds/348_compliant_persistent_contact_dynamics.md`
- `data/round-348-compliant-persistent-contact-dynamics.json`
- `experiments/348_compliant_persistent_contact_dynamics_harness.py`
- `native/worldmodel_compliant_contact.h`
- `native/worldmodel_compliant_contact.cpp`
- `native/worldmodel_compliant_contact_c_consumer.c`
- status: accepted compliant persistent contact dynamics, 12/12

## Round 349 closed-loop contact-load propagation

- `docs/rounds/349_closed_loop_contact_load_propagation_plan.md`
- `docs/rounds/349_closed_loop_contact_load_propagation.md`
- `data/round-349-closed-loop-contact-load-propagation.json`
- `experiments/349_closed_loop_contact_load_pipeline_harness.py`
- `native/worldmodel_contact_load_pipeline.h`
- `native/worldmodel_contact_load_pipeline.cpp`
- `native/worldmodel_contact_load_pipeline_c_consumer.c`
- status: accepted atomic closed-loop contact-load propagation, 12/12

## Round 350 contact-aware joint tracking

- `docs/rounds/350_contact_aware_joint_tracking_plan.md`
- `docs/rounds/350_contact_aware_joint_tracking.md`
- `data/round-350-contact-aware-joint-tracking.json`
- `experiments/350_contact_aware_joint_tracking_harness.py`
- `native/worldmodel_contact_tracking.h`
- `native/worldmodel_contact_tracking.cpp`
- `native/worldmodel_contact_tracking_c_consumer.c`
- status: accepted contact-aware finite-horizon joint tracking, 15/15

## Round 351 finite-scenario robust contact tracking

- `docs/rounds/351_finite_scenario_robust_contact_tracking_plan.md`
- `docs/rounds/351_finite_scenario_robust_contact_tracking.md`
- `data/round-351-finite-scenario-robust-contact-tracking.json`
- `experiments/351_finite_scenario_robust_contact_tracking_harness.py`
- `native/worldmodel_robust_contact_tracking.h`
- `native/worldmodel_robust_contact_tracking.cpp`
- `native/worldmodel_robust_contact_tracking_c_consumer.c`
- status: accepted finite-scenario robust contact tracking, 10/10

## Round 352 observation-driven state reconciliation

- `docs/rounds/352_observation_driven_state_reconciliation_plan.md`
- `docs/rounds/352_observation_driven_state_reconciliation.md`
- `data/round-352-observation-driven-state-reconciliation.json`
- `experiments/352_observation_driven_state_reconciliation_harness.py`
- `native/worldmodel_state_reconciliation.h`
- `native/worldmodel_state_reconciliation.cpp`
- `native/worldmodel_state_reconciliation_c_consumer.c`
- status: accepted explicit two-epoch observation-driven reconciliation, 10/10

## Round 353 time-aligned resource propagation

- `docs/rounds/353_time_aligned_resource_propagation_plan.md`
- `docs/rounds/353_time_aligned_resource_propagation.md`
- `data/round-353-time-aligned-resource-propagation.json`
- `experiments/353_time_aligned_resource_propagation_harness.py`

- `native/worldmodel_time_aligned_propagation.h`
- `native/worldmodel_time_aligned_propagation.cpp`
- `native/worldmodel_time_aligned_propagation_c_consumer.c`
- status: accepted time-aligned resource propagation, 10/10

## Round 354 bounded contact-sensor evidence

- `docs/rounds/354_bounded_contact_sensor_evidence_plan.md`
- `docs/rounds/354_bounded_contact_sensor_evidence.md`
- `data/round-354-bounded-contact-sensor-evidence.json`
- `experiments/354_bounded_contact_sensor_evidence_harness.py`
- `native/worldmodel_contact_sensor_evidence.h`
- `native/worldmodel_contact_sensor_evidence.cpp`
- `native/worldmodel_contact_sensor_evidence_c_consumer.c`
- status: accepted bounded contact-sensor evidence, 10/10

## Round 355 bounded asynchronous contact evidence

- `docs/rounds/355_bounded_asynchronous_contact_evidence_plan.md`
- `docs/rounds/355_bounded_asynchronous_contact_evidence.md`
- `data/round-355-bounded-asynchronous-contact-evidence.json`
- `experiments/355_bounded_asynchronous_contact_evidence_harness.py`
- `native/worldmodel_asynchronous_contact_evidence.h`
- `native/worldmodel_asynchronous_contact_evidence.cpp`
- `native/worldmodel_asynchronous_contact_evidence_c_consumer.c`
- status: accepted bounded asynchronous contact evidence, 10/10

## Round 356 uncertain rotating contact-frame transport

- `docs/rounds/356_uncertain_rotating_contact_frame_transport_plan.md`
- `docs/rounds/356_uncertain_rotating_contact_frame_transport.md`
- `data/round-356-uncertain-rotating-contact-frame-transport.json`
- `experiments/356_uncertain_rotating_contact_frame_transport_harness.py`
- `native/worldmodel_rotating_contact_frame_evidence.h`
- `native/worldmodel_rotating_contact_frame_evidence.cpp`
- `native/worldmodel_rotating_contact_frame_evidence_c_consumer.c`
- status: accepted uncertain rotating contact-frame transport, 10/10

## Round 357 bounded moving-frame contact-point kinematics

- `docs/rounds/357_bounded_moving_frame_contact_point_kinematics_plan.md`
- `docs/rounds/357_bounded_moving_frame_contact_point_kinematics.md`
- `data/round-357-bounded-moving-frame-contact-point-kinematics.json`
- `experiments/357_bounded_moving_frame_contact_point_kinematics_harness.py`
- `native/worldmodel_contact_point_kinematics.h`
- `native/worldmodel_contact_point_kinematics.cpp`
- `native/worldmodel_contact_point_kinematics_c_consumer.c`
- status: accepted bounded moving-frame contact-point kinematics, 10/10

## Round 358 geometry-aware changing-normal gap integration

- `docs/rounds/358_geometry_aware_changing_normal_gap_integration_plan.md`
- `docs/rounds/358_geometry_aware_changing_normal_gap_integration.md`
- `data/round-358-geometry-aware-changing-normal-gap-integration.json`
- `experiments/358_geometry_aware_changing_normal_gap_integration_harness.py`
- `native/worldmodel_geometry_gap_integration.h`
- `native/worldmodel_geometry_gap_integration.cpp`
- `native/worldmodel_geometry_gap_integration_c_consumer.c`
- status: accepted geometry-aware changing-normal gap integration, 10/10

## Round 359 bounded varying geometry residual

- `docs/rounds/359_bounded_varying_geometry_residual_plan.md`
- `docs/rounds/359_bounded_varying_geometry_residual.md`
- `data/round-359-bounded-varying-geometry-residual.json`
- `experiments/359_bounded_varying_geometry_residual_harness.py`
- `native/worldmodel_varying_geometry_residual.h`
- `native/worldmodel_varying_geometry_residual.cpp`
- `native/worldmodel_varying_geometry_residual_c_consumer.c`
- status: accepted bounded varying geometry residual, 10/10

## Round 360 interval-Taylor geometry remainder

- `docs/rounds/360_interval_taylor_geometry_remainder_plan.md`
- `docs/rounds/360_interval_taylor_geometry_remainder.md`
- `data/round-360-interval-taylor-geometry-remainder.json`
- `experiments/360_interval_taylor_geometry_remainder_harness.py`
- `native/worldmodel_geometry_taylor_remainder.h`
- `native/worldmodel_geometry_taylor_remainder.cpp`
- `native/worldmodel_geometry_taylor_remainder_c_consumer.c`
- status: accepted interval-Taylor geometry remainder, 10/10

## Round 361 adaptive Taylor time partition

- `docs/rounds/361_adaptive_taylor_time_partition_plan.md`
- `docs/rounds/361_adaptive_taylor_time_partition.md`
- `data/round-361-adaptive-taylor-time-partition.json`
- `experiments/361_adaptive_taylor_time_partition_harness.py`
- `native/worldmodel_taylor_time_partition.h`
- `native/worldmodel_taylor_time_partition.cpp`
- `native/worldmodel_taylor_time_partition_c_consumer.c`
- status: accepted bounded Taylor time partition, 10/10

## Round 362 partition consistency transitions

- `docs/rounds/362_partition_consistency_transition_plan.md`
- `docs/rounds/362_partition_consistency_transition.md`
- `data/round-362-partition-consistency-transition.json`
- `experiments/362_partition_consistency_transition_harness.py`
- `native/worldmodel_partition_consistency.h`
- `native/worldmodel_partition_consistency.cpp`
- `native/worldmodel_partition_consistency_c_consumer.c`
- status: accepted cross-cell Taylor consistency, 10/10

## Round 363 joint residual-derivative transition sets

- `docs/rounds/363_joint_residual_derivative_set_plan.md`
- `docs/rounds/363_joint_residual_derivative_set.md`
- `data/round-363-joint-residual-derivative-set.json`
- `experiments/363_joint_residual_derivative_set_harness.py`
- `native/worldmodel_joint_residual_set.h`
- `native/worldmodel_joint_residual_set.cpp`
- `native/worldmodel_joint_residual_set_c_consumer.c`
- status: accepted joint residual-derivative affine sets, 10/10

## Round 364 conservative generator order reduction

- `docs/rounds/364_conservative_generator_order_reduction_plan.md`
- status: preregistered; implementation and evidence pending

## Round 519 terminal joint-persistence lineage renewal

- `docs/rounds/519_terminal_joint_persistence_lineage_renewal_plan.md`
- `docs/rounds/519_terminal_joint_persistence_lineage_renewal.md`
- `data/round-519-terminal-joint-persistence-lineage-renewal.json`
- `experiments/519_terminal_joint_persistence_lineage_renewal_harness.py`
- `native/worldmodel_terminal_joint_persistence_lineage_renewal.h`
- `native/worldmodel_terminal_joint_persistence_lineage_renewal.cpp`
- `native/worldmodel_terminal_joint_persistence_lineage_renewal_c_consumer.c`
- status: accepted exact terminal evidence-lineage renewal, all focused gates, 186/186

## Round 520 terminal-lineage-qualified promotion gate

- `docs/rounds/520_terminal_lineage_qualified_promotion_gate_plan.md`
- `docs/rounds/520_terminal_lineage_qualified_promotion_gate.md`
- `data/round-520-terminal-lineage-qualified-promotion-gate.json`
- `experiments/520_terminal_lineage_qualified_promotion_gate_harness.py`
- `native/worldmodel_terminal_lineage_qualified_promotion_gate.h`
- `native/worldmodel_terminal_lineage_qualified_promotion_gate.cpp`
- `native/worldmodel_terminal_lineage_qualified_promotion_gate_c_consumer.c`
- status: accepted scoped terminal-lineage research promotion, all focused gates,
  187/187

## Round 521 promoted model-artifact registration

- `docs/rounds/521_promoted_model_artifact_registration_plan.md`
- `docs/rounds/521_promoted_model_artifact_registration.md`
- `data/round-521-promoted-model-artifact-registration.json`
- `experiments/521_promoted_model_artifact_registration_harness.py`
- `native/worldmodel_promoted_model_artifact_registration.h`
- `native/worldmodel_promoted_model_artifact_registration.cpp`
- `native/worldmodel_promoted_model_artifact_registration_c_consumer.c`
- status: accepted immutable promoted model-candidate registration, all focused gates,
  188/188

## Round 522 embodiment-adapter conformance

- `docs/rounds/522_embodiment_adapter_conformance_plan.md`
- `docs/rounds/522_embodiment_adapter_conformance.md`
- `data/round-522-embodiment-adapter-conformance.json`
- `experiments/522_embodiment_adapter_conformance_harness.py`
- `native/worldmodel_embodiment_adapter_conformance.h`
- `native/worldmodel_embodiment_adapter_conformance.cpp`
- `native/worldmodel_embodiment_adapter_conformance_c_consumer.c`
- status: accepted finite robot/virtual embodiment-adapter conformance, all focused
  gates, 189/189

## Round 523 offline portable inference session

- `docs/rounds/523_offline_portable_inference_session_plan.md`
- `docs/rounds/523_offline_portable_inference_session.md`
- `data/round-523-offline-portable-inference-session.json`
- `experiments/523_offline_portable_inference_session_harness.py`
- `native/worldmodel_offline_portable_inference_session.h`
- `native/worldmodel_offline_portable_inference_session.cpp`
- `native/worldmodel_offline_portable_inference_session_c_consumer.c`
- status: accepted deterministic offline robot/virtual inference composition, all
  focused gates, 190/190

## Round 524 portable model-provider plug-in conformance

- `docs/rounds/524_portable_model_provider_plugin_conformance_plan.md`
- `docs/rounds/524_portable_model_provider_plugin_conformance.md`
- `data/round-524-portable-model-provider-plugin-conformance.json`
- `experiments/524_portable_model_provider_plugin_conformance_harness.py`
- `native/worldmodel_portable_model_provider_plugin_conformance.h`
- `native/worldmodel_portable_model_provider_plugin_conformance.cpp`
- `native/worldmodel_portable_model_provider_plugin_conformance_c_consumer.c`
- status: accepted versioned caller-owned provider plug-in ABI, all focused gates,
  191/191

## Round 525 offline shared-library plug-in loader

- `docs/rounds/525_offline_shared_library_plugin_loader_plan.md`
- `docs/rounds/525_offline_shared_library_plugin_loader.md`
- `data/round-525-offline-shared-library-plugin-loader.json`
- `experiments/525_offline_shared_library_plugin_loader_harness.py`
- `native/worldmodel_offline_shared_library_plugin_loader.h`
- `native/worldmodel_offline_shared_library_plugin_loader.cpp`
- `native/worldmodel_offline_shared_library_plugin_loader_c_consumer.c`
- `native/worldmodel_test_provider_plugin.cpp`
- status: accepted content-addressed local shared-library provider loading, all
  focused gates, 192/192

## Round 526 out-of-process provider containment

- `docs/rounds/526_out_of_process_provider_containment_plan.md`
- `docs/rounds/526_out_of_process_provider_containment.md`
- `data/round-526-out-of-process-provider-containment.json`
- `experiments/526_out_of_process_provider_containment_harness.py`
- `native/worldmodel_out_of_process_provider_containment.h`
- `native/worldmodel_out_of_process_provider_containment.cpp`
- `native/worldmodel_out_of_process_provider_containment_c_consumer.c`
- `native/worldmodel_test_provider_worker.cpp`
- status: accepted Windows-scoped bounded provider process containment, all focused
  gates, 193/193

## Round 527 supervised provider restart and state recovery

- `docs/rounds/527_supervised_provider_restart_recovery_plan.md`
- `docs/rounds/527_supervised_provider_restart_recovery.md`
- `data/round-527-supervised-provider-restart-recovery.json`
- `experiments/527_supervised_provider_restart_recovery_harness.py`
- `experiments/527_checkpoint_restore_wire_harness.py`
- `native/worldmodel_supervised_provider_restart_recovery.h`
- `native/worldmodel_supervised_provider_restart_recovery.cpp`
- `native/worldmodel_supervised_provider_restart_recovery_c_consumer.c`
- status: accepted finite Windows provider restart and state recovery, all focused
  gates, 194/194

## Round 528 multi-failure recovery epochs and circuit reset

- `docs/rounds/528_multi_failure_recovery_epoch_plan.md`
- `docs/rounds/528_multi_failure_recovery_epoch_construction.md`
- `data/round-528-recovery-epoch-structural-construction.json`
- `experiments/528_multi_failure_recovery_epoch_harness.py`
- `experiments/528_worker_failure_boundary_harness.py`
- `data/round-528-worker-failure-boundary-construction.json`
- `native/worldmodel_multi_failure_recovery_epoch.h`
- `native/worldmodel_multi_failure_recovery_epoch.cpp`
- `native/worldmodel_multi_failure_recovery_epoch_c_consumer.c`
- `docs/rounds/528_multi_failure_recovery_epoch.md`
- `data/round-528-multi-failure-recovery-epoch.json`
- `experiments/528_two_failure_epoch_half_open_harness.py`
- status: accepted finite multi-failure recovery epochs and circuit reset, all focused
  gates, 195/195

## Round 529 provider capability negotiation and routing

- `docs/rounds/529_provider_capability_routing_plan.md`
- `docs/rounds/529_provider_capability_routing.md`
- `data/round-529-provider-capability-routing.json`
- `experiments/529_provider_capability_routing_harness.py`
- `native/worldmodel_provider_capability_routing.h`
- `native/worldmodel_provider_capability_routing.cpp`
- `native/worldmodel_provider_capability_routing_c_consumer.c`
- status: accepted deterministic finite provider routing, all focused gates, 196/196

## Round 530 signed provider catalog trust and revocation

- `docs/rounds/530_signed_provider_catalog_trust_revocation_plan.md`
- `docs/rounds/530_signed_provider_catalog_trust_revocation.md`
- `data/round-530-signed-provider-catalog-trust-revocation.json`
- `experiments/530_signed_provider_catalog_trust_revocation_harness.py`
- `native/worldmodel_signed_provider_catalog_trust.h`
- `native/worldmodel_signed_provider_catalog_trust.cpp`
- `native/worldmodel_signed_provider_catalog_trust_c_consumer.c`
- status: accepted offline signed catalog trust and revocation, all focused gates,
  197/197

## Round 531 authenticated provider activation session

- `docs/rounds/531_authenticated_provider_activation_session_plan.md`
- `docs/rounds/531_authenticated_provider_activation_session.md`
- `data/round-531-authenticated-provider-activation-session-construction.json`
- `experiments/531_authenticated_provider_activation_session_harness.py`
- `native/worldmodel_authenticated_provider_activation_session.h`
- `native/worldmodel_authenticated_provider_activation_session.cpp`
- `native/worldmodel_authenticated_provider_activation_session_c_consumer.c`
- `native/worldmodel_authenticated_provider_activation_session_harness.cpp`
- status: accepted authenticated exact-bundle activation, all focused gates, 199/199

## Round 532 cross-platform authenticated activation parity

- `docs/rounds/532_cross_platform_authenticated_activation_plan.md`
- `docs/rounds/532_cross_platform_authenticated_activation_progress.md`
- `data/round-532-cross-platform-activation-backend-construction.json`
- `experiments/532_cross_platform_activation_backend_harness.py`
- `native/worldmodel_activation_file_backend.h`
- `native/worldmodel_activation_file_backend.cpp`
- `native/worldmodel_activation_file_backend_harness.cpp`
- status: sealed; complete Windows and Ubuntu 24.04 builds, 201/201 Windows tests,
  202/202 Linux tests, and robot/virtual OpenSSL-signed catalogs through sealed-
  descriptor `fexecve` verified

## Round 533 structured observation to persistent world state

- `docs/rounds/533_structured_observation_world_state_ingress_plan.md`
- `docs/rounds/533_structured_observation_world_state_ingress_progress.md`
- `data/round-533-structured-observation-world-state-ingress-construction.json`
- `native/worldmodel_structured_observation_world_state_ingress.h`
- `native/worldmodel_structured_observation_world_state_ingress.cpp`
- `native/worldmodel_structured_observation_world_state_ingress_c_consumer.c`
- `native/worldmodel_structured_observation_world_state_ingress_harness.cpp`
- status: sealed deterministic bounded structured-observation fusion, 203/203
  Windows tests, 204/204 Linux tests, independent ABI v196 install-tree consumers,
  195/195 byte-identical installed public headers on both platforms, and real
  ABI v196-to-v127-to-v128-to-v129 ingress/binding/transition/prediction integration

## Round 534 canonical provider-state tensor materialization

- `docs/rounds/534_canonical_provider_state_tensor_materialization_plan.md`
- `docs/rounds/534_canonical_provider_state_tensor_materialization_progress.md`
- `data/round-534-canonical-provider-state-tensor-materialization.json`
- `native/worldmodel_canonical_provider_state_tensor.h`
- `native/worldmodel_canonical_provider_state_tensor.cpp`
- `native/worldmodel_canonical_provider_state_tensor_c_consumer.c`
- `native/worldmodel_canonical_provider_state_tensor_harness.cpp`
- status: sealed explicit typed state-to-provider tensor mapping, 205/205 Windows,
  206/206 Linux, independent ABI v197 install consumers, and 196/196 byte-identical
  installed headers on both platforms

## Round 535 authenticated live provider inference

- `docs/rounds/535_authenticated_live_provider_inference_plan.md`
- `docs/rounds/535_authenticated_live_provider_inference_progress.md`
- `native/worldmodel_authenticated_live_provider_inference.h`
- `native/worldmodel_authenticated_live_provider_inference.cpp`
- `native/worldmodel_live_provider_process_internal.h`
- `native/worldmodel_live_provider_process_windows.cpp`
- `native/worldmodel_live_provider_process_windows_harness.cpp`
- `native/worldmodel_live_provider_process_linux_harness.cpp`
- `data/round-535-authenticated-live-provider-inference.json`
- status: sealed; Windows 213/213, Linux 214/214, robot/virtual authenticated
  unknown-input proposals, symmetric failure containment, independent ABI v198
  installed consumers, and 197/197 byte-identical installed headers on both platforms

## Round 536 live embodiment-action materialization

- `docs/rounds/536_live_embodiment_action_materialization_plan.md`
- `docs/rounds/536_live_embodiment_action_materialization_progress.md`
- `native/worldmodel_live_embodiment_action_materialization.h`
- `native/worldmodel_live_embodiment_action_materialization.cpp`
- `native/worldmodel_live_embodiment_action_materialization_c_consumer.c`
- `native/worldmodel_live_embodiment_action_materialization_harness.cpp`
- `experiments/536_live_embodiment_action_materialization_harness.py`
- `data/round-536-live-embodiment-action-materialization.json`
- status: sealed; Windows 215/215, Linux 216/216, robot/virtual mapping,
  adversarial identity/structure/bounds gates, independent ABI v199 installed
  consumers, and 198/198 byte-identical installed headers on both platforms

## Round 537 live proposal state revalidation

- `docs/rounds/537_live_proposal_state_revalidation_plan.md`
- `docs/rounds/537_live_proposal_state_revalidation_progress.md`
- `native/worldmodel_live_proposal_state_revalidation.h`
- `native/worldmodel_live_proposal_state_revalidation.cpp`
- `native/worldmodel_live_proposal_state_revalidation_c_consumer.c`
- `native/worldmodel_live_proposal_state_revalidation_harness.cpp`
- `data/round-537-live-proposal-state-revalidation.json`
- status: sealed; Windows 217/217, Linux 218/218, robot/virtual current-state
  applicability, complete upstream lineage and adversarial taxonomy, independent ABI
  v200 installed consumers, and 199/199 header parity on both platforms

## Round 538 live temporal action feasibility

- `docs/rounds/538_live_temporal_action_feasibility_plan.md`
- `docs/rounds/538_live_temporal_action_feasibility_progress.md`
- `native/worldmodel_live_temporal_action_feasibility.h`
- `native/worldmodel_live_temporal_action_feasibility.cpp`
- `native/worldmodel_live_temporal_action_feasibility_c_consumer.c`
- `native/worldmodel_live_temporal_action_feasibility_harness.cpp`
- `data/round-538-live-temporal-action-feasibility.json`
- status: sealed; Windows 219/219, Linux 220/220, ABI v201 installed consumers,
  and 200/200 installed-header parity on both platforms

## Round 539 live action-state semantic binding

- `docs/rounds/539_live_action_state_semantic_binding_plan.md`
- `docs/rounds/539_live_action_state_semantic_binding_progress.md`
- `native/worldmodel_live_action_state_semantic_binding.h`
- `native/worldmodel_live_action_state_semantic_binding.cpp`
- `native/worldmodel_live_action_state_semantic_binding_c_consumer.c`
- `native/worldmodel_live_action_state_semantic_binding_harness.cpp`
- `data/round-539-live-action-state-semantic-binding.json`
- status: sealed; Windows 221/221, Linux 222/222, independent ABI v202 installed
  consumers, and 201/201 installed-header parity on both platforms

## Round 540 live robust kinematic reachability

- `docs/rounds/540_live_robust_kinematic_reachability_plan.md`
- `docs/rounds/540_live_robust_kinematic_reachability_progress.md`
- `native/worldmodel_live_robust_kinematic_reachability.h`
- `native/worldmodel_live_robust_kinematic_reachability.cpp`
- `native/worldmodel_live_robust_kinematic_reachability_c_consumer.c`
- `native/worldmodel_live_robust_kinematic_reachability_harness.cpp`
- `data/round-540-live-robust-kinematic-reachability.json`
- status: sealed; Windows 223/223, Linux 224/224, independent ABI v203 installed
  consumers, and 202/202 installed-header parity on both platforms

## Round 541 live action dimensional semantics

- `docs/rounds/541_live_action_dimensional_semantics_plan.md`
- `docs/rounds/541_live_action_dimensional_semantics_progress.md`
- `native/worldmodel_live_action_dimensional_semantics.h`
- `native/worldmodel_live_action_dimensional_semantics.cpp`
- `native/worldmodel_live_action_dimensional_semantics_c_consumer.c`
- `native/worldmodel_live_action_dimensional_semantics_harness.cpp`
- `data/round-541-live-action-dimensional-semantics.json`
- status: sealed; Windows 225/225, Linux 226/226, independent ABI v204 installed
  consumers, and 203/203 installed-header parity on both platforms

## Round 542 live joint-effort demand binding

- `docs/rounds/542_live_joint_effort_demand_binding_plan.md`
- `docs/rounds/542_live_joint_effort_demand_binding_progress.md`
- `native/worldmodel_live_joint_effort_demand_binding.h`
- `native/worldmodel_live_joint_effort_demand_binding.cpp`
- `native/worldmodel_live_joint_effort_demand_binding_c_consumer.c`
- `native/worldmodel_live_joint_effort_demand_binding_harness.cpp`
- `data/round-542-live-joint-effort-demand-binding.json`
- status: sealed; Windows 227/227, Linux 228/228, independent ABI v205 installed
  consumers, and 204/204 installed-header parity on both platforms

## Round 543 live robust actuator-envelope feasibility

- `docs/rounds/543_live_robust_actuator_envelope_feasibility_plan.md`
- `docs/rounds/543_live_robust_actuator_envelope_feasibility_progress.md`
- `native/worldmodel_live_robust_actuator_envelope_feasibility.h`
- `native/worldmodel_live_robust_actuator_envelope_feasibility.cpp`
- `native/worldmodel_live_robust_actuator_envelope_feasibility_c_consumer.c`
- `native/worldmodel_live_robust_actuator_envelope_feasibility_harness.cpp`
- `data/round-543-live-robust-actuator-envelope-feasibility.json`
- status: sealed; Windows 229/229, Linux 230/230, independent ABI v206 installed
  consumers, and 205/205 installed-header parity on both platforms

## Round 544 live affine acceleration witness

- `docs/rounds/544_live_affine_acceleration_witness_plan.md`
- `docs/rounds/544_live_affine_acceleration_witness_progress.md`
- `native/worldmodel_live_affine_acceleration_witness.h`
- `native/worldmodel_live_affine_acceleration_witness.cpp`
- `native/worldmodel_live_affine_acceleration_witness_c_consumer.c`
- `native/worldmodel_live_affine_acceleration_witness_harness.cpp`
- `data/round-544-live-affine-acceleration-witness.json`
- status: sealed; Windows 231/231, Linux 232/232, independent ABI v207 installed
  consumers, and 206/206 installed-header parity on both platforms

## Round 545 live inverse-dynamics input assembly

- `docs/rounds/545_live_inverse_dynamics_input_assembly_plan.md`
- `docs/rounds/545_live_inverse_dynamics_input_assembly_progress.md`
- `native/worldmodel_live_inverse_dynamics_input_assembly.h`
- `native/worldmodel_live_inverse_dynamics_input_assembly.cpp`
- `native/worldmodel_live_inverse_dynamics_input_assembly_c_consumer.c`
- `native/worldmodel_live_inverse_dynamics_input_assembly_harness.cpp`
- `data/round-545-live-inverse-dynamics-input-assembly.json`
- status: sealed; Windows 233/233, Linux 234/234, independent ABI v208 installed
  consumers, and 207/207 installed-header parity on both platforms

## Round 546 live inverse-dynamics effort

- `docs/rounds/546_live_inverse_dynamics_effort_plan.md`
- `docs/rounds/546_live_inverse_dynamics_effort_progress.md`
- `native/worldmodel_live_inverse_dynamics_effort.h`
- `native/worldmodel_live_inverse_dynamics_effort.cpp`
- `native/worldmodel_live_inverse_dynamics_effort_c_consumer.c`
- `native/worldmodel_live_inverse_dynamics_effort_harness.cpp`
- `data/round-546-live-inverse-dynamics-effort.json`
- status: sealed; Windows 235/235, Linux 236/236, independent ABI v209 installed
  consumers, and 208/208 installed-header parity on both platforms

## Round 547 live dynamics actuator feasibility

- `docs/rounds/547_live_dynamics_actuator_feasibility_plan.md`
- `docs/rounds/547_live_dynamics_actuator_feasibility_progress.md`
- `native/worldmodel_live_dynamics_actuator_feasibility.h`
- `native/worldmodel_live_dynamics_actuator_feasibility.cpp`
- `native/worldmodel_live_dynamics_actuator_feasibility_c_consumer.c`
- `native/worldmodel_live_dynamics_actuator_feasibility_harness.cpp`
- `data/round-547-live-dynamics-actuator-feasibility.json`
- status: sealed; Windows 237/237, Linux 238/238, independent ABI v210 installed
  consumers, and 209/209 installed-header parity on both platforms

## Round 548 live interval inverse dynamics

- `docs/rounds/548_live_interval_inverse_dynamics_plan.md`
- `docs/rounds/548_live_interval_inverse_dynamics_progress.md`
- `native/worldmodel_live_interval_inverse_dynamics.h`
- `native/worldmodel_live_interval_inverse_dynamics.cpp`
- `native/worldmodel_live_interval_inverse_dynamics_c_consumer.c`
- `native/worldmodel_live_interval_inverse_dynamics_harness.cpp`
- `data/round-548-live-interval-inverse-dynamics.json`
- status: sealed; Windows 239/239, Linux 240/240, independent ABI v211 installed
  consumers, and 210/210 installed-header parity on both platforms

## Round 549 live robust interval actuator feasibility

- `docs/rounds/549_live_robust_interval_actuator_feasibility_plan.md`
- `docs/rounds/549_live_robust_interval_actuator_feasibility_progress.md`
- `native/worldmodel_live_robust_interval_actuator_feasibility.h`
- `native/worldmodel_live_robust_interval_actuator_feasibility.cpp`
- `native/worldmodel_live_robust_interval_actuator_feasibility_c_consumer.c`
- `native/worldmodel_live_robust_interval_actuator_feasibility_harness.cpp`
- `data/round-549-live-robust-interval-actuator-feasibility.json`
- status: sealed; Windows 241/241, Linux 242/242, independent ABI v212 installed
  consumers, and 211/211 installed-header parity on both platforms

## Round 550 live inverse-dynamics state interval assembly

- `docs/rounds/550_live_inverse_dynamics_state_interval_assembly_plan.md`
- `docs/rounds/550_live_inverse_dynamics_state_interval_assembly_progress.md`
- `native/worldmodel_live_inverse_dynamics_state_intervals.h`
- `native/worldmodel_live_inverse_dynamics_state_intervals.cpp`
- `native/worldmodel_live_inverse_dynamics_state_intervals_c_consumer.c`
- `native/worldmodel_live_inverse_dynamics_state_intervals_harness.cpp`
- `data/round-550-live-inverse-dynamics-state-interval-assembly.json`
- status: sealed; Windows 243/243, Linux 244/244, independent ABI v213 installed
  consumers, and 212/212 installed-header parity on both platforms

## Round 551 live state-and-parameter interval inverse dynamics

- `docs/rounds/551_live_state_parameter_interval_inverse_dynamics_plan.md`
- `docs/rounds/551_live_state_parameter_interval_inverse_dynamics_progress.md`
- `native/worldmodel_live_state_parameter_interval_inverse_dynamics.h`
- `native/worldmodel_live_state_parameter_interval_inverse_dynamics.cpp`
- `native/worldmodel_live_state_parameter_interval_inverse_dynamics_c_consumer.c`
- `native/worldmodel_live_state_parameter_interval_inverse_dynamics_harness.cpp`
- `native/worldmodel_live_interval_trigonometry_harness.cpp`
- `data/round-551-live-state-parameter-interval-inverse-dynamics.json`
- status: sealed; Windows 246/246, Linux 247/247, independent ABI v214 installed
  consumers, and 213/213 installed-header parity on both platforms

## Round 552 live combined-interval actuator feasibility

- `docs/rounds/552_live_combined_interval_actuator_feasibility_plan.md`
- `native/worldmodel_live_combined_interval_actuator_feasibility.h`
- `native/worldmodel_live_combined_interval_actuator_feasibility.cpp`
- `native/worldmodel_live_combined_interval_actuator_feasibility_c_consumer.c`
- `docs/rounds/552_live_combined_interval_actuator_feasibility_progress.md`
- `data/round-552-live-combined-interval-actuator-feasibility.json`
- status: sealed; Windows 248/248, Linux 249/249, independent ABI v215 installed
  consumers, and 214/214 installed-header parity on both platforms; ABI v215 evaluates
  the Cartesian product of ABI v214
  effort and ABI v213 velocity enclosures against the declared actuator model using
  complete endpoint-plus-zero sign-cell candidates and outward-rounded ratios

## Round 553 live partitioned-state actuator feasibility

- `docs/rounds/553_live_partitioned_state_actuator_feasibility_plan.md`
- `docs/rounds/553_live_partitioned_state_actuator_feasibility_progress.md`
- `native/worldmodel_live_partitioned_state_actuator_feasibility.h`
- `native/worldmodel_live_partitioned_state_actuator_feasibility.cpp`
- `native/worldmodel_live_partitioned_state_actuator_feasibility_c_consumer.c`
- `data/round-553-live-partitioned-state-actuator-feasibility.json`
- status: sealed; Windows 250/250, Linux 251/251, focused ASan+UBSan 2/2,
  independent ABI v216 installed consumers, and 215/215 installed-header parity on
  both platforms

## Round 554 live arbitrary-state-cell interval dynamics

- `docs/rounds/554_live_arbitrary_state_cell_interval_dynamics_plan.md`
- `docs/rounds/554_live_arbitrary_state_cell_interval_dynamics_progress.md`
- `native/worldmodel_live_arbitrary_state_cell_interval_dynamics.h`
- `native/worldmodel_live_arbitrary_state_cell_interval_dynamics.cpp`
- `native/worldmodel_live_arbitrary_state_cell_interval_dynamics_c_consumer.c`
- `native/worldmodel_live_state_parameter_interval_dynamics_internal.h`
- `data/round-554-live-arbitrary-state-cell-interval-dynamics.json`
- status: sealed; Windows 252/252, Linux 253/253, focused ASan+UBSan 2/2,
  independent ABI v217 installed consumers, and 216/216 installed-header parity on
  both platforms

## Round 555 live adaptive-state-partition actuator feasibility

- `docs/rounds/555_live_adaptive_state_partition_actuator_feasibility_plan.md`
- `docs/rounds/555_live_adaptive_state_partition_actuator_feasibility_progress.md`
- `native/worldmodel_live_adaptive_state_partition_actuator_feasibility.h`
- `native/worldmodel_live_adaptive_state_partition_actuator_feasibility.cpp`
- `native/worldmodel_live_adaptive_state_partition_actuator_feasibility_c_consumer.c`
- `native/worldmodel_live_interval_actuator_kernel_internal.h`
- `data/round-555-live-adaptive-state-partition-actuator-feasibility.json`
- status: sealed; Windows 254/254, Linux 255/255, focused ASan+UBSan 2/2,
  independent ABI v218 installed consumers, and 217/217 installed-header parity on
  both platforms

## Round 556 live partition-refinement convergence audit

- `docs/rounds/556_live_partition_refinement_convergence_audit_plan.md`
- `docs/rounds/556_live_partition_refinement_convergence_audit_progress.md`
- `native/worldmodel_live_partition_refinement_convergence_audit.h`
- `native/worldmodel_live_partition_refinement_convergence_audit.cpp`
- `native/worldmodel_live_partition_refinement_convergence_audit_c_consumer.c`
- `data/round-556-live-partition-refinement-convergence-audit.json`
- status: sealed; Windows 256/256, Linux 257/257, focused ASan+UBSan 2/2,
  independent ABI v219 installed consumers, and 218/218 public-header parity

## Round 557 live limiting-witness-guided partition

- `docs/rounds/557_live_limiting_witness_guided_partition_plan.md`
- `docs/rounds/557_live_limiting_witness_guided_partition_progress.md`
- `native/worldmodel_live_limiting_witness_guided_partition.h`
- `native/worldmodel_live_limiting_witness_guided_partition.cpp`
- `native/worldmodel_live_limiting_witness_guided_partition_c_consumer.c`
- `native/worldmodel_live_adaptive_leaf_evaluation_internal.h`
- `native/worldmodel_live_adaptive_leaf_evaluation_internal.cpp`
- `data/round-557-live-limiting-witness-guided-partition.json`
- status: sealed; Windows 258/258, Linux 259/259, focused ASan+UBSan 2/2,
  independent ABI v220 installed consumers, and 219/219 public-header parity

## Round 558 live co-limiting-cohort partition

- `docs/rounds/558_live_colimiting_cohort_partition_plan.md`
- `docs/rounds/558_live_colimiting_cohort_partition_progress.md`
- `native/worldmodel_live_colimiting_cohort_partition.h`
- `native/worldmodel_live_colimiting_cohort_partition.cpp`
- `native/worldmodel_live_colimiting_cohort_partition_c_consumer.c`
- `data/round-558-live-colimiting-cohort-partition.json`
- status: sealed; Windows 260/260, Linux 261/261, focused ASan+UBSan 2/2,
  independent ABI v221 installed consumers, and 220/220 public-header parity

## Round 559 live split-bound-reduction lookahead

- `docs/rounds/559_live_split_bound_reduction_lookahead_plan.md`
- `docs/rounds/559_live_split_bound_reduction_lookahead_progress.md`
- `native/worldmodel_live_split_bound_reduction_lookahead.h`
- `native/worldmodel_live_split_bound_reduction_lookahead.cpp`
- `native/worldmodel_live_split_bound_reduction_lookahead_c_consumer.c`
- `data/round-559-live-split-bound-reduction-lookahead.json`
- status: sealed; Windows 262/262, Linux 263/263, focused ASan+UBSan 2/2,
  independent ABI v222 installed consumers, and 221/221 public-header parity

## Round 560 live depth-two split lookahead

- `docs/rounds/560_live_depth_two_split_lookahead_plan.md`
- `docs/rounds/560_live_depth_two_split_lookahead_progress.md`
- `native/worldmodel_live_depth_two_split_lookahead.h`
- `native/worldmodel_live_depth_two_split_lookahead.cpp`
- `native/worldmodel_live_depth_two_split_lookahead_c_consumer.c`
- `data/round-560-live-depth-two-split-lookahead.json`
- status: sealed; Windows 264/264, Linux 265/265, focused ASan+UBSan 2/2,
  independent ABI v223 installed consumers, and 222/222 public-header parity

## Round 561 live alternating depth-two refinement

- `docs/rounds/561_live_alternating_depth_two_refinement_plan.md`
- status: preregistered; ABI v224 will alternate exhaustive one-step search with
  depth-two fallback from each newly realized partition
# Round 561 artifacts

- `docs/rounds/561_live_alternating_depth_two_refinement_plan.md`: preregistered ABI
  v224 objective, gates, falsification conditions, and claim boundary.
- `docs/rounds/561_live_alternating_depth_two_refinement_progress.md`: sealed
  implementation and cross-platform evidence.
- `data/round-561-live-alternating-depth-two-refinement.json`: machine-readable
  verification counts, positive oracle, hashes, and negative claim flags.
- `docs/rounds/562_live_depth_three_escape_plan.md`: next preregistered bounded-horizon
  falsification plan.
# Round 562 artifacts

- `docs/rounds/562_live_depth_three_escape_plan.md`: preregistered ABI v225 gates.
- `docs/rounds/562_live_depth_three_escape_progress.md`: sealed implementation and
  verification record.
- `data/round-562-live-depth-three-plateau-escape.json`: machine-readable evidence.
- `docs/rounds/563_unified_physical_world_transition_interface_plan.md`: next
  consolidation plan for the non-visual model-facing transition boundary.
- `docs/rounds/563_unified_physical_world_transition_interface_progress.md`: sealed
  audit, ABI records, design invariants, reference scenarios, and verification.
- `docs/rounds/564_persistent_multi_observation_world_memory_plan.md`: preregistered
  ABI v227 plan for explicit-association entity/relation memory across observations,
  bounded occlusion, hypothesis aging, retirement, and atomic conflict refusal.
- `docs/rounds/564_persistent_multi_observation_world_memory_progress.md`: sealed ABI
  v227 implementation, lifecycle semantics, claim boundary, and cross-platform gates.
- `data/round-564-persistent-world-memory.json`: machine-readable ABI v227 scenarios,
  negative gates, verification counts, hashes, and progress delta.
- `docs/rounds/565_memory_conditioned_world_transition_cycle_plan.md`: preregistered
  ABI v228 memory-to-prediction lineage, hypothesis-only, immutability, and atomicity
  gates.
- `docs/rounds/565_memory_conditioned_world_transition_cycle_progress.md`: sealed ABI
  v228 behavior, cross-platform evidence, and claim boundary.
- `data/round-565-memory-conditioned-transition.json`: machine-readable ABI v228
  scenarios, failure gates, platform counts, hashes, and progress delta.
- `docs/rounds/566_goal_conditioned_finite_minimax_action_plan.md`: preregistered ABI
  v229 goal semantics, finite robust objective, tie abstention, and claim boundary.
- `docs/rounds/566_goal_conditioned_finite_minimax_action_progress.md`: sealed ABI
  v229 behavior, mathematical result, verification, and claim boundary.
- `data/round-566-goal-conditioned-minimax-action.json`: machine-readable ABI v229
  scenarios, abstentions, failure gates, hashes, and progress delta.
- `docs/rounds/567_observed_receding_horizon_feedback_plan.md`: preregistered ABI
  v230 observation/action feedback, progress mathematics, decisions, and non-claims.
- `docs/rounds/567_observed_receding_horizon_feedback_progress.md`: sealed ABI v230
  decisions, verification evidence, and claim boundary.
- `data/round-567-observed-receding-horizon-feedback.json`: machine-readable ABI
  v230 scenarios, abstentions, failure gates, hashes, and progress delta.
- `docs/rounds/568_goal_directed_velocity_candidate_generation_plan.md`:
  preregistered ABI v231 finite candidate set, identity, invariants, and non-claims.
- `docs/rounds/568_goal_directed_velocity_candidate_generation_progress.md`: sealed
  ABI v231 behavior, verification evidence, and claim boundary.
- `data/round-568-goal-directed-velocity-candidates.json`: machine-readable ABI v231
  scenarios, failure gates, hashes, and progress delta.
# Research-to-product progress artifacts

- `docs/40_research_to_product_progress.md`: fixed category weights, evidence-based
  completion scores, milestone definitions, update rules, and history.
- `data/research-to-product-progress.json`: machine-readable current score and
  category contributions.
- `scripts/validate_research_to_product_progress.py`: dependency-free consistency
  validator for weights, contributions, totals, shorthand, and document parity.
- `docs/rounds/575_virtual_grasp_place_closed_loop_plan.md`: preregistered observed
  grasp/place task, disturbance, retry, replay, and claim-boundary gates.
- `docs/rounds/575_virtual_grasp_place_closed_loop_progress.md`: sealed task result,
  portability correction, verification, progress delta, and remaining milestone gate.
- `data/round-575-virtual-grasp-place-closed-loop.json`: machine-readable scenario,
  verification, non-authority, and completion evidence.
- `docs/rounds/576_two_embodiment_grasp_place_plan.md`: preregistered rectangular
  adapter mathematics, two-body task, mismatch control, and milestone rule.
- `docs/rounds/576_two_embodiment_grasp_place_progress.md`: sealed ABI v236 and shared
  prismatic/wheel task evidence, verification, score delta, and claim boundary.
- `data/round-576-two-embodiment-grasp-place.json`: machine-readable adapter,
  embodiment, task, verification, milestone, and progress evidence.
- `docs/rounds/577_unified_training_job_compiler_plan.md`: preregistered two-recipe,
  checksum, role-isolation, resource, atomicity, and non-training gates.
- `docs/rounds/577_unified_training_job_compiler_progress.md`: sealed compiler,
  relocation, refusal, verification, score, and claim-boundary evidence.
- `data/round-577-unified-training-job-compiler.json`: machine-readable job compiler
  gates, hashes, authority flags, and progress delta.
- `docs/rounds/578_resumable_training_worker_protocol_plan.md`: preregistered worker
  state machine, ownership, checkpoint, recovery, integrity, and non-training gates.
- `docs/rounds/578_resumable_training_worker_protocol_progress.md`: sealed lifecycle,
  tamper/refusal, verification, percentage, and claim-boundary evidence.
- `data/round-578-resumable-training-worker-protocol.json`: machine-readable worker
  lifecycle, integrity, refusals, authority, and progress evidence.
- `docs/rounds/579_training_backend_plugin_conformance_plan.md`: preregistered backend
  identity, handshake, job-binding, timeout, refusal, and non-training gates.
- `docs/rounds/579_training_backend_plugin_conformance_progress.md`: sealed backend
  discovery/binding behavior, verification, score, and claim boundary.
- `data/round-579-training-backend-plugin-conformance.json`: machine-readable backend
  gates, refusals, binding/tree identities, authority, and progress evidence.
- `docs/rounds/580_fit_execution_envelope_plan.md`: preregistered fit lineage, lease,
  role-isolation, atomicity, tamper, and non-training gates.
- `docs/rounds/580_fit_execution_envelope_progress.md`: sealed envelope, controls,
  verification, score delta, and claim boundary.
- `data/round-580-fit-execution-envelope.json`: machine-readable row isolation,
  refusals, authority, artifact identity, and progress evidence.
- `docs/rounds/581_selection_execution_envelope_plan.md`: preregistered validation
  isolation, checkpoint-lineage, lease, refusal, and non-execution gates.
- `docs/rounds/581_selection_execution_envelope_progress.md`: sealed selection
  preparation, synthetic-fixture disclosure, score, and claim boundary.
- `data/round-581-selection-execution-envelope.json`: machine-readable selection
  isolation, checkpoint, refusal, authority, and percentage evidence.
- `docs/rounds/582_calibration_execution_envelope_plan.md`: preregistered calibration
  role isolation, selection-checkpoint lineage, lease, and non-execution gates.
- `docs/rounds/582_calibration_execution_envelope_progress.md`: sealed calibration
  preparation, synthetic-fixture disclosure, score, and limitations.
- `data/round-582-calibration-execution-envelope.json`: machine-readable calibration
  isolation, refusal, checkpoint, authority, and percentage evidence.
- `docs/rounds/583_single_use_final_test_envelope_plan.md`: preregistered one-time
  test-access, calibration-lineage, role-isolation, and non-evaluation gates.
- `docs/rounds/583_single_use_final_test_envelope_progress.md`: sealed worker claim,
  single-use enforcement, verification, score, and limitations.
- `data/round-583-single-use-final-test-envelope.json`: machine-readable test access,
  refusals, checkpoint, authority, and percentage evidence.
- `docs/rounds/584_backend_execution_transport_plan.md`: preregistered framed process,
  resource, identity, artifact, refusal, and non-training transport gates.
- `docs/rounds/584_backend_execution_transport_progress.md`: sealed three-phase
  transport, fixture disclosure, score, verification, and limitations.
- `data/round-584-backend-execution-transport.json`: machine-readable invocations,
  controls, zero-work semantics, authority, and percentage evidence.
- `docs/rounds/585_framework_neutral_trainer_adapter_plan.md`: preregistered learned
  and hybrid tensor, mathematics, optimizer, checkpoint, and provider-binding gates.
- `docs/rounds/585_framework_neutral_trainer_adapter_progress.md`: sealed specs,
  mathematical distinction, verification, score, and non-training boundary.
- `data/round-585-framework-neutral-trainer-adapter.json`: machine-readable specs,
  gates, refusals, zero execution, authority, and percentage evidence.
- `docs/rounds/586_pytorch_zero_step_adapter_plan.md`: preregistered real-framework
  module, loss, optimizer, deterministic initialization, serialization, and zero-step gates.
- `docs/rounds/586_pytorch_zero_step_adapter_progress.md`: sealed PyTorch bindings,
  parameter/checkpoint identities, verification, score, and non-training boundary.
- `data/round-586-pytorch-zero-step-adapter.json`: machine-readable framework,
  bindings, controls, zero-step evidence, authority, and percentage change.
- `docs/rounds/587_self_contained_user_training_launch_plan.md`: preregistered
  self-contained bundle, lineage, preflight, confirmation, and non-training gates.
- `docs/rounds/587_self_contained_user_training_launch_progress.md`: sealed learned
  and hybrid launches, runtime capability, refusal, score, and claim boundary.
- `data/round-587-self-contained-user-training-launch.json`: machine-readable
  launches, gates, refusals, zero execution, authority, and percentage evidence.
- `docs/rounds/588_training_environment_doctor_plan.md`: preregistered strict host
  snapshot, dependency/resource admission, blocked-report, and non-training gates.
- `docs/rounds/588_training_environment_doctor_progress.md`: sealed local readiness,
  blocked cases, verification, score, and authorization boundary.
- `data/round-588-training-environment-doctor.json`: machine-readable snapshots,
  assessments, blocked checks, refusals, zero execution, and percentage evidence.
- `docs/rounds/589_polyhedral_force_closure_plan.md`: preregistered 3D wrench,
  positive-span, force-cap, invariance, counterexample, and non-authority gates.
- `docs/rounds/589_polyhedral_force_closure_progress.md`: sealed force-closure
  mathematics, nominal/counterexample evidence, score, and limitations.
- `data/round-589-polyhedral-force-closure.json`: machine-readable certificate,
  invariances, counterexamples, refusals, claims, and percentage evidence.
- `src/force_aware_attachment_gate.py`: force-aware close proposal and observed
  attachment reconciliation boundary.
- `experiments/590_force_aware_attachment_gate_harness.py`: nominal, retry,
  quarantine, invariance, counterexample, lineage, and tamper verification.
- `docs/rounds/590_force_aware_attachment_gate_plan.md`: preregistered force-aware
  proposal, reconciliation, non-commitment, refusal, and authority gates.
- `docs/rounds/590_force_aware_attachment_gate_progress.md`: sealed behavior,
  identities, verification, score, and claim boundary.
- `data/round-590-force-aware-attachment-gate.json`: machine-readable gates,
  counterexamples, refusals, claims, identities, and percentage evidence.
- `src/observed_attachment_memory.py`: atomic revisioned observed-relation store with
  independent reconciliation and tamper-evident event history.
- `experiments/591_observed_attachment_memory_transaction_harness.py`: commit,
  retry, quarantine, exact-once, atomic-refusal, replay, alias, and tamper gauntlet.
- `docs/rounds/591_observed_attachment_memory_transaction_plan.md`: preregistered
  mutation, quarantine, identity, revision, atomicity, and authority gates.
- `docs/rounds/591_observed_attachment_memory_transaction_progress.md`: sealed
  transaction behavior, identities, verification, score, and limitations.
- `data/round-591-observed-attachment-memory-transaction.json`: machine-readable
  gates, refusals, claims, identities, and percentage evidence.
- `native/worldmodel_observed_attachment_memory.h`: public C ABI v237 relation-memory
  snapshot, proposal, observation, reconciliation, request, certificate, and summary.
- `native/worldmodel_observed_attachment_memory.cpp`: stateless atomic observed-only
  transaction implementation with independent reconciliation.
- `native/worldmodel_observed_attachment_memory_c_consumer.c`: C17 ABI layout check.
- `native/worldmodel_observed_attachment_memory_harness.cpp`: native commit, retry,
  quarantine, exact-once, identity, atomic-refusal, alias, and replay gauntlet.
- `examples/observed_attachment_memory_consumer/`: installed-package C17 example.
- `docs/rounds/592_portable_observed_attachment_memory_abi_plan.md`: preregistered
  ABI, atomicity, packaging, refusal, and non-authority gates.
- `docs/rounds/592_portable_observed_attachment_memory_abi_progress.md`: sealed ABI,
  package, verification, score, and limitation evidence.
- `data/round-592-portable-observed-attachment-memory-abi.json`: machine-readable
  ABI, gates, refusals, package evidence, claims, and percentage change.
- `native/worldmodel_polyhedral_force_closure.h`: public ABI v238 bounded contact,
  wrench-scenario, certificate, ABI v237 proposal, and summary contract.
- `native/worldmodel_polyhedral_force_closure.cpp`: native dimensionless wrench,
  pivoted-rank, two-phase-simplex closure and resistance implementation.
- `native/worldmodel_polyhedral_force_closure_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_polyhedral_force_closure_harness.cpp`: parity constants,
  invariances, counterexamples, refusals, proposal, and non-authority gauntlet.
- `experiments/593_native_polyhedral_force_closure_parity_harness.py`: independent
  Python/native rank, margin, and utilization comparison.
- `examples/polyhedral_force_closure_consumer/`: installed-package C17 example.
- `docs/rounds/593_native_polyhedral_force_closure_abi_plan.md`: preregistered
  mathematical, numerical, ABI, parity, refusal, and authority gates.
- `docs/rounds/593_native_polyhedral_force_closure_abi_progress.md`: sealed ABI,
  parity, package, verification, score, and limitations.
- `data/round-593-native-polyhedral-force-closure-abi.json`: machine-readable
  nominal, parity, invariance, counterexample, refusal, claim, and score evidence.
- `native/worldmodel_force_aware_observed_grasp_cycle.h`: public ABI v239 composed
  request, nested certificate, and summary contract.
- `native/worldmodel_force_aware_observed_grasp_cycle.cpp`: v238 proposal,
  reconciliation, and v237 observed-memory causal composition.
- `native/worldmodel_force_aware_observed_grasp_cycle_c_consumer.c`: C17 layout check.
- `native/worldmodel_force_aware_observed_grasp_cycle_harness.cpp`: attachment,
  retry, rejection, quarantine, lineage, atomicity, replay, and refusal gauntlet.
- `examples/force_aware_observed_grasp_cycle_consumer/`: installed-package C17 example.
- `docs/rounds/594_native_force_aware_observed_grasp_cycle_plan.md`: preregistered
  causal composition, nested identity, atomicity, packaging, and authority gates.
- `docs/rounds/594_native_force_aware_observed_grasp_cycle_progress.md`: sealed ABI,
  behavior, identities, verification, score, and limitations.
- `data/round-594-native-force-aware-observed-grasp-cycle.json`: machine-readable
  composition, gates, refusals, claims, verification, and score evidence.
- `native/worldmodel_minimum_jerk_grasp_trajectory_synthesis.h`: public ABI v244
  goal, duration-family, nested decision certificate, and summary contract.
- `native/worldmodel_minimum_jerk_grasp_trajectory_synthesis.cpp`: analytic
  minimum-jerk generation and v242/v243 composition.
- `native/worldmodel_minimum_jerk_grasp_trajectory_synthesis_c_consumer.c`: C17
  layout consumer.
- `native/worldmodel_minimum_jerk_grasp_trajectory_synthesis_harness.cpp`: analytic,
  physical, invariance, abstention, identity, and refusal gauntlet.
- `examples/minimum_jerk_grasp_trajectory_synthesis_consumer/`: installed-package
  C17 example.
- `docs/rounds/599_minimum_jerk_grasp_trajectory_synthesis_plan.md`: preregistered
  construction, equations, acceptance gates, and claim boundary.
- `docs/rounds/599_minimum_jerk_grasp_trajectory_synthesis_progress.md`: sealed ABI,
  nominal behavior, verification, score, and limitations.
- `data/round-599-minimum-jerk-grasp-trajectory-synthesis.json`: machine-readable
  analytic, physical, refusal, package, claim, and score evidence.
- `native/worldmodel_robot_grasp_velocity_realizability.h`: public ABI v245 robot,
  sampled Jacobian/bounds, witness, certificate, and summary contract.
- `native/worldmodel_robot_grasp_velocity_realizability.cpp`: rigid-grasp twist,
  exhaustive bounded active-set, residual verification, and re-ranking composition.
- `native/worldmodel_robot_grasp_velocity_realizability_c_consumer.c`: C17 layout
  consumer.
- `native/worldmodel_robot_grasp_velocity_realizability_harness.cpp`: analytic,
  embodiment, invariance, monotonicity, abstention, identity, and refusal gauntlet.
- `examples/robot_grasp_velocity_realizability_consumer/`: installed-package C17
  example.
- `docs/rounds/600_robot_grasp_trajectory_velocity_realizability_plan.md`:
  preregistered equations, gates, and claim boundary.
- `docs/rounds/600_robot_grasp_trajectory_velocity_realizability_progress.md`: sealed
  ABI, behavior, verification, score, and limitations.
- `data/round-600-robot-grasp-trajectory-velocity-realizability.json`: machine-readable
  solver, behavior, refusal, package, claim, and score evidence.
- `native/worldmodel_position_consistent_grasp_path.h`: public ABI v246 path,
  kinematic-model, refinement, result, certificate, and summary contract.
- `native/worldmodel_position_consistent_grasp_path.cpp`: native FK, pose, limit,
  velocity-consistency, refinement, and final-decision composition.
- `native/worldmodel_position_consistent_grasp_path_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_position_consistent_grasp_path_harness.cpp`: nominal, replay,
  refinement, invariance, mismatch, limit, identity, and refusal gauntlet.
- `native/worldmodel_position_consistent_grasp_path_branch_harness.cpp`: rotation,
  disconnected/wrap branch, and singularity exclusions.
- `examples/position_consistent_grasp_path_consumer/`: installed-package C17 example.
- `docs/rounds/601_position_consistent_robot_grasp_path_plan.md`: preregistered
  equations, gates, and claim boundary.
- `docs/rounds/601_position_consistent_robot_grasp_path_progress.md`: sealed behavior,
  verification, score, and limitations.
- `data/round-601-position-consistent-robot-grasp-path.json`: machine-readable path,
  refinement, exclusion, packaging, claim, and score evidence.
- `native/worldmodel_swept_robot_environment_collision.h`: public ABI v247 obstacle,
  exemption, trivalent candidate, certificate, and summary contract.
- `native/worldmodel_swept_robot_environment_collision.cpp`: terminal cover, exact
  capsule distance, self/environment filtering, and final decision composition.
- `native/worldmodel_swept_robot_environment_collision_c_consumer.c`: C17 layout
  consumer.
- `native/worldmodel_swept_robot_environment_collision_harness.cpp`: safe, interior,
  unresolved, sphere/AABB, self-collision, refinement, monotonicity, and refusal tests.
- `native/worldmodel_swept_robot_environment_collision_invariance_harness.cpp`:
  obstacle-order, rigid-frame, and endpoint collision tests.
- `examples/swept_robot_environment_collision_consumer/`: installed C17 example.
- `docs/rounds/602_continuous_swept_robot_environment_collision_plan.md`:
  preregistered geometry, gates, and claim boundary.
- `docs/rounds/602_continuous_swept_robot_environment_collision_progress.md`: sealed
  semantics, verification, score, and limitations.
- `data/round-602-continuous-swept-robot-environment-collision.json`: machine-readable
  cover, collision, invariance, package, claim, and score evidence.
- `docs/rounds/603_robot_path_acceleration_effort_feasibility_plan.md`:
  preregistered acceleration, inverse-dynamics, actuator-envelope, continuous-proof,
  acceptance, and claim-boundary contract.
- `native/worldmodel_robot_path_acceleration_effort_feasibility.h`: public ABI v248
  collision/dynamics composition, signed limits, trivalent results, and claims.
- `native/worldmodel_robot_path_acceleration_effort_feasibility.cpp`: exact analytic
  acceleration and remainder-bounded inverse-dynamics effort decision gate.
- `native/worldmodel_robot_path_acceleration_effort_feasibility_c_consumer.c`: C17
  layout consumer.
- `native/worldmodel_robot_path_acceleration_effort_feasibility_harness.cpp`: analytic,
  nominal, failure, refinement, identity, and refusal gauntlet.
- `native/worldmodel_robot_path_acceleration_effort_feasibility_invariance_harness.cpp`:
  sampling, limit, frame, and asymmetric-envelope checks.
- `examples/robot_path_acceleration_effort_consumer/`: installed-package C17 example.
- `docs/rounds/603_robot_path_acceleration_effort_feasibility_progress.md`: sealed
  semantics, verification, score, and limitations.
- `data/round-603-robot-path-acceleration-effort-feasibility.json`: machine-readable
  dynamics, packaging, claims, verification, and score evidence.
- `docs/rounds/604_time_indexed_moving_obstacle_uncertainty_plan.md`: preregistered
  synchronized moving-entity, uncertainty-tube, acceptance, and claim-boundary gate.
- `native/worldmodel_time_indexed_moving_obstacle_uncertainty.h`: public ABI v249
  motion hypotheses, uncertainty tubes, trivalent candidates, and bounded claims.
- `native/worldmodel_time_indexed_moving_obstacle_uncertainty.cpp`: synchronized
  relative-motion covers, nominal witnesses, filtering, and abstention.
- `native/worldmodel_time_indexed_moving_obstacle_uncertainty_c_consumer.c`: C17
  layout consumer.
- `native/worldmodel_time_indexed_moving_obstacle_uncertainty_harness.cpp`: safe,
  crossing, uncertainty, horizon, identity, and refusal gauntlet.
- `native/worldmodel_time_indexed_moving_obstacle_uncertainty_invariance_harness.cpp`:
  time, order, refinement, and rigid-frame invariance checks.
- `examples/time_indexed_moving_obstacle_consumer/`: installed-package C17 example.
- `docs/rounds/604_time_indexed_moving_obstacle_uncertainty_progress.md`: sealed
  semantics, verification, score, and limitations.
- `data/round-604-time-indexed-moving-obstacle-uncertainty.json`: machine-readable
  motion, uncertainty, verification, packaging, claims, and score evidence.
- `docs/rounds/605_causal_start_time_wait_replan_decision_plan.md`: preregistered
  start-time counterfactual, wait/risk objective, decision, and claim-boundary gate.
- `native/worldmodel_causal_start_time_wait_replan_decision.h`: public ABI v250
  schedule alternatives, cost terms, execute/wait/replan decisions, and claims.
- `native/worldmodel_causal_start_time_wait_replan_decision.cpp`: delayed prediction
  propagation, full v249 recomputation, admissibility, ranking, and abstention.
- `native/worldmodel_causal_start_time_wait_replan_decision_c_consumer.c`: C17 layout
  consumer.
- `native/worldmodel_causal_start_time_wait_replan_decision_harness.cpp`: execute,
  wait, replan, uncertainty, monotonicity, identity, and refusal gauntlet.
- `native/worldmodel_causal_start_time_wait_replan_decision_invariance_harness.cpp`:
  schedule, time, refinement, and rigid-frame invariance checks.
- `examples/causal_start_time_decision_consumer/`: installed-package C17 example.
- `docs/rounds/605_causal_start_time_wait_replan_decision_progress.md`: sealed
  semantics, verification, score, and limitations.
- `data/round-605-causal-start-time-wait-replan-decision.json`: machine-readable
  counterfactual, decision, verification, packaging, claims, and score evidence.
- `docs/rounds/606_observation_driven_schedule_revalidation_plan.md`: preregistered
  fresh-evidence proposal recomputation, revision, and claim-boundary gate.
- `native/worldmodel_observation_driven_schedule_revalidation.h`: public ABI v251
  prior/new epoch, semantic revision, embedded fresh certificate, and claims.
- `native/worldmodel_observation_driven_schedule_revalidation.cpp`: full old/new
  recomputation, freshness, immutable comparison, revision, and cancellation proposal.
- `native/worldmodel_observation_driven_schedule_revalidation_c_consumer.c`: C17
  layout consumer.
- `native/worldmodel_observation_driven_schedule_revalidation_harness.cpp`: unchanged,
  blocked, cleared, cancel, freshness, identity, and refusal gauntlet.
- `native/worldmodel_observation_driven_schedule_revalidation_invariance_harness.cpp`:
  schedule, time, refinement, and rigid-frame invariance checks.
- `examples/observation_driven_revalidation_consumer/`: installed-package C17 example.
- `docs/rounds/606_observation_driven_schedule_revalidation_progress.md`: sealed
  semantics, verification, score, and limitations.
- `data/round-606-observation-driven-schedule-revalidation.json`: machine-readable
  revalidation, verification, packaging, claims, and score evidence.
- `docs/rounds/607_tracked_object_observation_motion_hypothesis_adapter_plan.md`:
  preregistered tracked-state, covariance inflation, integration, and claim boundary.
- `native/worldmodel_tracked_object_observation_motion_hypothesis_adapter.h`: public ABI v252 contract.
- `native/worldmodel_tracked_object_observation_motion_hypothesis_adapter.cpp`: PSD validation, time propagation, and ABI v249 output.
- `native/worldmodel_tracked_object_observation_motion_hypothesis_adapter_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_tracked_object_observation_motion_hypothesis_adapter_harness.cpp`: covariance, integration, and refusal gauntlet.
- `native/worldmodel_tracked_object_observation_motion_hypothesis_adapter_invariance_harness.cpp`: time, rotation, order, and monotonicity checks.
- `examples/tracked_object_adapter_consumer/`: installed-package C17 example.
- `docs/rounds/607_tracked_object_observation_motion_hypothesis_adapter_progress.md`: sealed evidence and limitations.
- `data/round-607-tracked-object-observation-motion-hypothesis-adapter.json`: machine-readable evidence.
- `docs/rounds/608_multi_source_track_fusion_persistence_plan.md`: preregistered conservative fusion and persistence gate.
- `native/worldmodel_multi_source_track_fusion_persistence.h`: public ABI v253 fusion, persistence-state, downstream adapter certificate, and bounded claims.
- `native/worldmodel_multi_source_track_fusion_persistence.cpp`: common-time propagation, covariance intersection, disagreement inflation, and aging logic.
- `native/worldmodel_multi_source_track_fusion_persistence_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_multi_source_track_fusion_persistence_harness.cpp`: fusion, persistence, downstream decision, and refusal gauntlet.
- `native/worldmodel_multi_source_track_fusion_persistence_invariance_harness.cpp`: source-order, time, rigid-frame, and disagreement checks.
- `examples/multi_source_track_fusion_consumer/`: installed-package C17 example.
- `docs/rounds/608_multi_source_track_fusion_persistence_progress.md`: sealed evidence.
- `data/round-608-multi-source-track-fusion-persistence.json`: machine-readable evidence.
- `docs/rounds/609_ambiguity_aware_track_association_plan.md`: preregistered bounded association and ambiguity-abstention gate.
- `native/worldmodel_ambiguity_aware_track_association.h`: public ABI v254 global assignment, alternatives, and claim boundary.
- `native/worldmodel_ambiguity_aware_track_association.cpp`: covariance-weighted gating and bounded permutation search.
- `native/worldmodel_ambiguity_aware_track_association_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_ambiguity_aware_track_association_harness.cpp`: global optimum, ambiguity, downstream decision, and refusal tests.
- `native/worldmodel_ambiguity_aware_track_association_invariance_harness.cpp`: order, time, rotation, and uncertainty tests.
- `examples/track_association_consumer/`: installed-package C consumer.
- `docs/rounds/609_ambiguity_aware_track_association_progress.md`: sealed evidence.
- `data/round-609-ambiguity-aware-track-association.json`: machine-readable evidence.
- `docs/rounds/610_ambiguous_identity_causal_branch_decision_plan.md`: preregistered identity-branch decision gate.
- `native/worldmodel_ambiguous_identity_causal_branch_decision.h`: public ABI v255 robust identity-branch decision contract.
- `native/worldmodel_ambiguous_identity_causal_branch_decision.cpp`: nested association/revalidation recomputation and conservative aggregation.
- `native/worldmodel_ambiguous_identity_causal_branch_decision_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_ambiguous_identity_causal_branch_decision_harness.cpp`: robust, disagreement, unique-reduction, replay, and failure gauntlet.
- `native/worldmodel_ambiguous_identity_causal_branch_decision_invariance_harness.cpp`: branch/time/frame/uncertainty checks.
- `examples/ambiguous_identity_branch_consumer/`: installed-package exported-symbol C17 example.
- `docs/rounds/610_ambiguous_identity_causal_branch_decision_progress.md`: sealed evidence and limitations.
- `data/round-610-ambiguous-identity-causal-branch-decision.json`: machine-readable evidence.
- `docs/rounds/611_multiscan_identity_hypothesis_persistence_plan.md`: preregistered multi-epoch identity-hypothesis gate.
- `native/worldmodel_multiscan_identity_hypothesis_persistence.h`: public ABI v256 bounded parent/child identity-history contract.
- `native/worldmodel_multiscan_identity_hypothesis_persistence.cpp`: conditioned extension, physical pruning, cost retention, and sealed history implementation.
- `native/worldmodel_multiscan_identity_hypothesis_persistence_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_multiscan_identity_hypothesis_persistence_harness.cpp`: multi-epoch evolution, collapse, ABI v255 composition, and refusal gauntlet.
- `native/worldmodel_multiscan_identity_hypothesis_persistence_invariance_harness.cpp`: branch/detection/time/frame/uncertainty checks.
- `examples/multiscan_identity_hypothesis_consumer/`: installed exported-symbol C17 example.
- `docs/rounds/611_multiscan_identity_hypothesis_persistence_progress.md`: sealed evidence and limitations.
- `data/round-611-multiscan-identity-hypothesis-persistence.json`: machine-readable evidence.
- `docs/rounds/612_occlusion_aware_identity_survival_reacquisition_plan.md`: preregistered predicted-only dropout/reacquisition gate.
- `native/worldmodel_occlusion_aware_identity_survival_reacquisition.h`: public ABI v257 bounded occlusion-state and reacquisition contract.
- `native/worldmodel_occlusion_aware_identity_survival_reacquisition.cpp`: nested persistence, retirement, fresh association, and history-lineage implementation.
- `native/worldmodel_occlusion_aware_identity_survival_reacquisition_c_consumer.c`: C layout consumer.
- `native/worldmodel_occlusion_aware_identity_survival_reacquisition_harness.cpp`: survival, retirement, reacquisition, ABI v255 composition, and refusal gauntlet.
- `native/worldmodel_occlusion_aware_identity_survival_reacquisition_invariance_harness.cpp`: parent/detection/time/frame/uncertainty checks.
- `examples/occlusion_identity_reacquisition_consumer/`: installed exported-symbol C example.
- `docs/rounds/612_occlusion_aware_identity_survival_reacquisition_progress.md`: sealed evidence and limitations.
- `data/round-612-occlusion-aware-identity-survival-reacquisition.json`: machine-readable evidence.
- `docs/rounds/613_bounded_multimode_behavior_prediction_plan.md`: preregistered short-horizon physical behavior-mode gate.
- `native/worldmodel_bounded_multimode_behavior_prediction.h`: public ABI v258 finite behavior-mode, sampled trajectory, and conservative obstacle-tube contract.
- `native/worldmodel_bounded_multimode_behavior_prediction.cpp`: exact coast/brake/turn kernel, covariance bounds, lineage, sealing, and refusal implementation.
- `native/worldmodel_bounded_multimode_behavior_prediction_c_consumer.c`: C layout consumer.
- `native/worldmodel_bounded_multimode_behavior_prediction_harness.cpp`: analytical, containment, downstream decision, and failure gauntlet.
- `native/worldmodel_bounded_multimode_behavior_prediction_invariance_harness.cpp`: parent/time/frame/uncertainty checks.
- `examples/bounded_multimode_behavior_consumer/`: installed exported-symbol C consumer.
- `docs/rounds/613_bounded_multimode_behavior_prediction_progress.md`: sealed evidence and limitations.
- `data/round-613-bounded-multimode-behavior-prediction.json`: machine-readable evidence.
- `docs/rounds/614_bounded_joint_scene_behavior_scenarios_plan.md`: preregistered simultaneous multi-object behavior-scenario gate.
- `native/worldmodel_bounded_joint_scene_behavior_scenarios.h`: public ABI v259 complete joint-scene Cartesian contract.
- `native/worldmodel_bounded_joint_scene_behavior_scenarios.cpp`: canonical construction, lineage sealing, capacity refusal, and validation.
- `native/worldmodel_bounded_joint_scene_behavior_scenarios_c_consumer.c`: C layout consumer.
- `native/worldmodel_bounded_joint_scene_behavior_scenarios_harness.cpp`: Cartesian coverage, simultaneous decision, and failure gauntlet.
- `native/worldmodel_bounded_joint_scene_behavior_scenarios_invariance_harness.cpp`: order and uncertainty/mode monotonicity checks.
- `examples/bounded_joint_scene_consumer/`: installed exported-symbol C consumer.
- `docs/rounds/614_bounded_joint_scene_behavior_scenarios_progress.md`: sealed evidence and limitations.
- `data/round-614-bounded-joint-scene-behavior-scenarios.json`: machine-readable evidence.
- `docs/rounds/615_joint_scene_minimax_action_selection_plan.md`: preregistered robust action selection over complete joint scenes.
- `native/worldmodel_joint_scene_minimax_action_selection.h`: public ABI v260 complete candidate-by-scene minimax contract.
- `native/worldmodel_joint_scene_minimax_action_selection.cpp`: nested reconstruction, matrix evaluation, minimax, abstention, and sealing implementation.
- `native/worldmodel_joint_scene_minimax_action_selection_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_joint_scene_minimax_action_selection_harness.cpp`: 96-cell selection, abstention, ordering, and refusal gauntlet.
- `native/worldmodel_joint_scene_minimax_action_selection_invariance_harness.cpp`: uncertainty and added-mode monotonicity checks.
- `examples/joint_scene_minimax_consumer/`: installed exported-symbol C consumer.
- `docs/rounds/615_joint_scene_minimax_action_selection_progress.md`: sealed evidence and limitations.
- `data/round-615-joint-scene-minimax-action-selection.json`: machine-readable evidence.
- `docs/rounds/616_action_conditioned_coupled_scene_transition_plan.md`: preregistered analytical contact-conditioned world-transition gate.
- `docs/rounds/616a_action_conditioned_minimax_bridge_amendment.md`: preregistered provenance-preserving ABI v262 composition amendment.
- `native/worldmodel_action_conditioned_coupled_scene_transition.h`: public ABI v261 swept pair-contact and coupled state-transition contract.
- `native/worldmodel_action_conditioned_coupled_scene_transition.cpp`: contact classification, impulse, momentum, energy, uncertainty, and sealing kernel.
- `native/worldmodel_action_conditioned_coupled_scene_transition_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_action_conditioned_coupled_scene_transition_harness.cpp`: three-action physics and refusal gauntlet.
- `native/worldmodel_action_conditioned_coupled_scene_transition_invariance_harness.cpp`: action-order, time, frame, and friction checks.
- `native/worldmodel_action_conditioned_joint_scene_minimax_bridge.h`: public ABI v262 causal consequence/minimax join contract.
- `native/worldmodel_action_conditioned_joint_scene_minimax_bridge.cpp`: nested reconstruction, identity join, causal cost, minimax, and abstention kernel.
- `native/worldmodel_action_conditioned_joint_scene_minimax_bridge_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_action_conditioned_joint_scene_minimax_bridge_harness.cpp`: selection, tie, uncertainty, tamper, and alias gauntlet.
- `examples/action_conditioned_minimax_consumer/`: installed exported-symbol C consumer.
- `docs/rounds/616_action_conditioned_coupled_scene_transition_progress.md`: sealed evidence and limitations.
- `data/round-616-action-conditioned-coupled-scene-transition.json`: machine-readable evidence.
- `docs/rounds/617_multistep_action_conditioned_scene_rollout_plan.md`: preregistered multi-step causal physical-state rollout gate.
- `docs/rounds/617a_multistep_sequence_minimax_amendment.md`: preregistered complete-sequence robust minimax composition gate.
- `native/worldmodel_multistep_action_conditioned_scene_rollout.h`: public ABI v263 bounded action/observation rollout contract.
- `native/worldmodel_multistep_action_conditioned_scene_rollout.cpp`: parent-state chaining, transition reconstruction, evidence reconciliation, uncertainty, and sealing kernel.
- `native/worldmodel_multistep_action_conditioned_scene_rollout_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_multistep_action_conditioned_scene_rollout_harness.cpp`: lineage, reconciliation, conservation, refusal, and alias gauntlet.
- `native/worldmodel_multistep_action_conditioned_scene_rollout_invariance_harness.cpp`: replay, time, frame, repeated-contact, and uncertainty checks.
- `native/worldmodel_multistep_sequence_minimax_bridge.h`: public ABI v264 complete-sequence robust minimax contract.
- `native/worldmodel_multistep_sequence_minimax_bridge.cpp`: lower-certificate reconstruction, identity join, terminal causal cost, minimax, and abstention kernel.
- `native/worldmodel_multistep_sequence_minimax_bridge_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_multistep_sequence_minimax_bridge_harness.cpp`: later-action decision change, tie, unresolved exclusion, tamper, and alias gauntlet.
- `examples/multistep_sequence_minimax_consumer/`: installed exported-symbol C consumer.
- `docs/rounds/617_multistep_action_conditioned_scene_rollout_progress.md`: sealed evidence and limitations.
- `data/round-617-multistep-action-conditioned-scene-rollout.json`: machine-readable evidence.
- `docs/rounds/618_rotational_action_conditioned_rigid_body_transition_plan.md`: preregistered rotational rigid-body impact gate.
- `native/worldmodel_rotational_action_conditioned_rigid_body_transition.h`: public ABI v265 sealed action-conditioned rigid-body transition contract.
- `native/worldmodel_rotational_action_conditioned_rigid_body_transition.cpp`: lower coupled-impact reconstruction, quaternion propagation, conservation receipts, uncertainty, and sealing kernel.
- `native/worldmodel_rotational_action_conditioned_rigid_body_transition_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_rotational_action_conditioned_rigid_body_transition_harness.cpp`: central reduction, off-center spin, friction, uncertainty, and failure gauntlet.
- `native/worldmodel_rotational_action_conditioned_rigid_body_transition_invariance_harness.cpp`: replay, time, frame, quaternion-sign, and uncertainty checks.
- `examples/rotational_action_transition_consumer/`: installed exported-symbol C consumer.
- `docs/rounds/618_rotational_action_conditioned_rigid_body_transition_progress.md`: sealed evidence and limitations.
- `data/round-618-rotational-action-conditioned-rigid-body-transition.json`: machine-readable evidence.
- `docs/rounds/619_action_conditioned_simultaneous_multicontact_scene_plan.md`: preregistered simultaneous coupled rigid-body contact gate.
- `native/worldmodel_action_conditioned_simultaneous_multicontact_scene.h`: public ABI v266 bounded simultaneous multicontact scene contract.
- `native/worldmodel_action_conditioned_simultaneous_multicontact_scene.cpp`: canonical coupled solve, transition receipts, uncertainty, and sealing kernel.
- `native/worldmodel_action_conditioned_simultaneous_multicontact_scene_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_action_conditioned_simultaneous_multicontact_scene_harness.cpp`: exact reduction, coupled counterexample, friction, conservation, and refusal gauntlet.
- `native/worldmodel_action_conditioned_simultaneous_multicontact_scene_invariance_harness.cpp`: replay, time, frame, quaternion-sign, order, and uncertainty checks.
- `examples/simultaneous_multicontact_scene_consumer/`: installed exported-symbol C17 consumer.
- `docs/rounds/619_action_conditioned_simultaneous_multicontact_scene_progress.md`: sealed evidence and limitations.
- `data/round-619-action-conditioned-simultaneous-multicontact-scene.json`: machine-readable evidence.
- `docs/rounds/620_action_conditioned_sustained_multicontact_state_plan.md`: preregistered sustained support and contact-memory gate.
- `native/worldmodel_action_conditioned_sustained_multicontact_state.h`: public ABI v267 sustained spatial-contact and memory contract.
- `native/worldmodel_action_conditioned_sustained_multicontact_state.cpp`: coupled spatial impulse, support, persistence, uncertainty, and sealing kernel.
- `native/worldmodel_action_conditioned_sustained_multicontact_state_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_action_conditioned_sustained_multicontact_state_harness.cpp`: reduction, stack, support removal, stick/slip, spatial response, and refusal gauntlet.
- `native/worldmodel_action_conditioned_sustained_multicontact_state_invariance_harness.cpp`: replay, order, time, frame, quaternion-sign, refinement, and uncertainty checks.
- `examples/sustained_multicontact_state_consumer/`: installed exported-symbol C17 consumer.
- `docs/rounds/620_action_conditioned_sustained_multicontact_state_progress.md`: sealed evidence and limitations.
- `data/round-620-action-conditioned-sustained-multicontact-state.json`: machine-readable evidence.
- `docs/rounds/621_action_conditioned_articulated_contact_dynamics_plan.md`: preregistered articulated joint/contact dynamics gate.
- `docs/rounds/621a_fixed_base_scope_amendment.md`: pre-seal boundary separating fixed-base v268 from floating 6+n dynamics.
- `native/worldmodel_action_conditioned_articulated_contact_dynamics.h`: public ABI v268 fixed-base articulated transition contract.
- `native/worldmodel_action_conditioned_articulated_contact_dynamics.cpp`: mass/bias reconstruction, FK/Jacobian, generalized contact, work, limits, and sealing kernel.
- `native/worldmodel_action_conditioned_articulated_contact_dynamics_c_consumer.c`: C17 layout consumer.
- `native/worldmodel_action_conditioned_articulated_contact_dynamics_harness.cpp`: reduction, pendulum, two-link, contact, work, and refusal gauntlet.
- `native/worldmodel_action_conditioned_articulated_contact_dynamics_invariance_harness.cpp`: replay, time, joint-axis, order, uncertainty, limit, and atomic checks.
- `examples/articulated_contact_dynamics_consumer/`: installed exported-symbol C17 consumer.
- `docs/rounds/621_action_conditioned_articulated_contact_dynamics_progress.md`: sealed evidence and limitations.
- `data/round-621-action-conditioned-articulated-contact-dynamics.json`: machine-readable evidence.
- `docs/rounds/622_floating_base_articulated_contact_dynamics_plan.md`: preregistered coupled floating 6+n gate.
- `docs/rounds/622_floating_base_articulated_contact_dynamics_progress.md`: sealed ABI v269 coupled floating 6+n evidence and claim boundary.
- `data/round-622-floating-base-articulated-contact-dynamics-progress.json`: machine-readable sealed Round 622 evidence.
- `docs/rounds/623_independent_floating_articulated_physics_engine_validation_plan.md`: preregistered independent-engine comparison protocol.
- `docs/rounds/623_independent_floating_articulated_physics_engine_validation_progress.md`: sealed PyBullet DIRECT versus ABI v269 evidence.
- `specs/round623_floating_articulated_scenarios.json`: frozen unit/frame-bearing independent-engine scenarios.
- `simulators/round623_pybullet_floating_articulated_worker.py`: isolated PyBullet DIRECT measurement process.
- `data/round-623-independent-floating-articulated-physics-engine-validation.json`: authoritative cross-engine evidence.
- `docs/rounds/624_independent_runtime_safety_shadow_deployment_plan.md`: preregistered independent gateway and virtual deployment gates.
- `docs/rounds/624_independent_runtime_safety_shadow_deployment_progress.md`: sealed runtime safety and shadow/virtual-active evidence.
- `configs/round624_runtime_safety_shadow_deployment.json`: frozen identities, timing, envelopes, latch, reset, audit, and authority configuration.
- `schemas/round624_runtime_frame.schema.json`: six framed runtime transaction families.
- `runtime/round624_independent_safety_gateway.py`: isolated fail-closed gateway process.
- `runtime/round624_virtual_process_transport.py`: bounded untrusted-process fault classifier.
- `experiments/624_independent_runtime_safety_shadow_deployment_harness.py`: frame, process, latch, audit, PyBullet, invariance, and install Gauntlet.
- `data/round-624-independent-runtime-safety-shadow-deployment.json`: authoritative source/runtime evidence.
- `data/round-624-independent-runtime-safety-shadow-deployment-progress.json`: machine-readable sealed Round 624 progress and claim boundary.
- `docs/rounds/625_persistent_closed_loop_virtual_embodiment_plan.md`: preregistered persistent measured-state feedback gate.
- `docs/rounds/625_persistent_closed_loop_virtual_embodiment_progress.md`: sealed Round 625 measured-feedback, contact, adversarial, install, and regression evidence.
- `data/round-625-persistent-closed-loop-virtual-embodiment-progress.json`: machine-readable sealed Round 625 ledger and claim boundary.
- `specs/round625_persistent_closed_loop_virtual_embodiment.json`: frozen episode plus disclosed finite-horizon and contact-geometry amendments.
- `native/worldmodel_round625_abi269_state_rollout_runner.cpp`: arbitrary-state ABI v269 transition and native beam-planning runner.
- `runtime/round625_closed_loop_virtual_controller.py`: persistent reasoner-gateway-plant feedback controller.
- `simulators/round625_stateful_pybullet_plant.py`: independent stateful PyBullet DIRECT virtual plant.
- `experiments/625_persistent_closed_loop_virtual_embodiment_harness.py`: order, covariance, refinement, state non-advance, and fault-latch Gauntlet.
- `data/round-625-persistent-closed-loop-amended-nominal.json`: authoritative passing nominal 30-cycle evidence.
- `data/round-625-persistent-closed-loop-contact-bearing.json`: authoritative passing contact-bearing evidence.
- `data/round-625-persistent-closed-loop-adversarial-matrix.json`: authoritative invariance, refinement, and fail-closed evidence.
- `docs/rounds/626_live_multisensor_environment_state_ingestion_plan.md`: preregistered asynchronous nonvisual sensor-to-state gates.
- `docs/rounds/626_live_multisensor_environment_state_ingestion_progress.md`: sealed Round 626 timing, covariance, fusion, ABI, gateway, fault, install, and regression evidence.
- `data/round-626-live-multisensor-environment-state-ingestion-progress.json`: machine-readable sealed Round 626 ledger and claim boundary.
- `specs/round626_live_multisensor_environment_state_ingestion.json`: frozen clocks, frames, modalities, fusion, limits, and authority protocol.
- `schemas/round626_live_sensor_frame.schema.json`: exact-field live telemetry envelope schema.
- `simulators/round626_asynchronous_virtual_sensor_producer.py`: independent deterministic unequal-rate virtual sensor producer.
- `runtime/round626_atomic_multisensor_synchronizer.py`: fail-closed clock, sequence, covariance, freshness, and atomic state synchronizer.
- `runtime/round626_environment_state_abi_bridge.py`: synchronized-state clearance/contact gate and ABI v269 planning bridge.
- `experiments/626_live_multisensor_environment_state_ingestion_harness.py`: 30-snapshot, covariance, transform, timing, process-fault, ABI, gateway, and install Gauntlet.
- `data/round-626-live-multisensor-environment-state-ingestion.json`: authoritative source evidence, byte-identical to installed execution.
- `docs/rounds/627_declarative_company_robot_adapter_plan.md`: preregistered company adapter portability and conformance gates.
- `docs/rounds/627_declarative_company_robot_adapter_progress.md`: sealed Round 627 mapping, gateway, fault, install, and regression evidence.
- `data/round-627-declarative-company-robot-adapter-progress.json`: machine-readable sealed Round 627 ledger and claim boundary.
- `specs/round627_declarative_company_robot_adapter.json`: frozen canonical two-joint contract and Alpha/Beta declarative mappings.
- `schemas/round627_vendor_adapter_frame.schema.json`: exact vendor telemetry/command envelope schema.
- `runtime/round627_declarative_robot_adapter.py`: configuration-only bidirectional telemetry/action adapter.
- `simulators/round627_virtual_vendor_device.py`: independent Alpha/Beta virtual vendor process.
- `experiments/627_declarative_company_robot_adapter_harness.py`: parity, gateway lifecycle, fault, transform, and install Gauntlet.
- `data/round-627-declarative-company-robot-adapter.json`: authoritative source evidence.
- `data/round-627-declarative-company-robot-adapter-installed.json`: byte-identical installed-package evidence.
- `docs/rounds/628_capability_bound_variable_embodiment_gateway_plan.md`: preregistered variable-dimension manifest, capability, typed-action, and gateway gates.
- `docs/rounds/628_capability_bound_variable_embodiment_gateway_progress.md`: sealed Round 628 evidence, score movement, limitations, and hashes.
- `data/round-628-capability-bound-variable-embodiment-gateway-progress.json`: machine-readable sealed Round 628 ledger.
- `specs/round628_variable_embodiments.json`: frozen two-embodiment, four-vendor topology, channel, capability, timing, and authority source.
- `schemas/round628_variable_embodiment_source.schema.json`: deeply exact source-manifest schema.
- `schemas/round628_compiled_manifest.schema.json`: exact compiled-manifest schema.
- `schemas/round628_runtime_lifecycle_frame.schema.json`: exact ten-family runtime lifecycle-frame union.
- `runtime/round628_embodiment_manifest_compiler.py`: deterministic topology, dimension, capability, vendor, and authority compiler.
- `experiments/628_capability_bound_manifest_compiler_harness.py`: replay, semantic-order, and 16-class compiler refusal Gauntlet.
- `data/round-628-compiled-variable-embodiments.json`: current deterministic compiled manifest artifact.
- `data/round-628-manifest-compiler-evidence.json`: current focused passing compiler evidence.
- `runtime/round628_capability_negotiator.py`: immutable capability intersection, expiry, and lifecycle binder.
- `runtime/round628_typed_variable_embodiment_adapter.py`: manifest-bound variable telemetry and typed-action mapper.
- `simulators/round628_variable_vendor_device.py`: independent four-layout virtual device implementation.
- `experiments/628_capability_negotiation_harness.py`: two-selection, eight-binding, 20-refusal capability Gauntlet.
- `experiments/628_typed_variable_adapter_harness.py`: 120-state and 16 typed family/vendor conformance Gauntlet.
- `data/round-628-capability-negotiation-evidence.json`: current focused passing negotiation evidence.
- `data/round-628-typed-variable-adapter-evidence.json`: current focused passing adapter/device evidence.
- `runtime/round628_variable_typed_safety_gateway.py`: independent manifest- and selection-bound variable typed gateway.
- `experiments/628_variable_typed_gateway_harness.py`: 16-cycle active lifecycle, four-shadow-hold, and watchdog Gauntlet.
- `data/round-628-variable-typed-gateway-evidence.json`: current focused passing independent gateway evidence.
- `experiments/628_variable_typed_gateway_adversarial_harness.py`: 67-case state, proposal, acknowledgement, outcome, and process-fault Gauntlet.
- `data/round-628-variable-typed-gateway-adversarial-evidence.json`: current passing adversarial evidence.
- `experiments/628_variable_embodiment_transformations_harness.py`: six-class order, sign, unit, and clock transformation Gauntlet.
- `data/round-628-variable-embodiment-transformations-evidence.json`: authoritative passing transformation evidence.
- `data/round-628-manifest-compiler-evidence-installed.json`: byte-identical installed compiler evidence.
- `data/round-628-capability-negotiation-evidence-installed.json`: byte-identical installed negotiation evidence.
- `data/round-628-typed-variable-adapter-evidence-installed.json`: byte-identical installed adapter evidence.
- `data/round-628-variable-typed-gateway-evidence-installed.json`: byte-identical installed gateway evidence.
- `data/round-628-variable-typed-gateway-adversarial-evidence-installed.json`: byte-identical installed adversarial evidence.
- `data/round-628-variable-embodiment-transformations-evidence-installed.json`: byte-identical installed transformation evidence.
- `docs/rounds/629_pinned_ros2_dds_typed_lifecycle_bridge_plan.md`: preregistered actual ROS 2/DDS transport and lifecycle gates.
- `docs/rounds/629_pinned_ros2_dds_typed_lifecycle_bridge_progress.md`: sealed 10/10 ROS 2/DDS evidence, score movement, and limitations.
- `data/round-629-pinned-ros2-dds-typed-lifecycle-bridge-progress.json`: machine-readable sealed Round 629 ledger.
- `specs/round629_ros2_dds_typed_lifecycle_bridge.json`: frozen pinned image, topology, minimums, faults, transformations, and authority boundary.
- `integrations/round629_ros2_ws/src/worldmodel_msgs/`: versioned ten-interface ROS 2 contract and lifecycle package.
- `integrations/round629_ros2_ws/src/worldmodel_ros_bridge/`: fail-closed semantic validation and bridge package.
- `experiments/629_ros2_interface_semantic_validation_harness.py`: eight-family and 35-refusal generated-interface Gauntlet.
- `data/round-629-ros2-interface-semantic-validation.json`: authoritative passing semantic-interface evidence.
- `integrations/round629_ros2_ws/run_live_graph.sh`: bounded four-process ROS graph launcher and introspector.
- `integrations/round629_ros2_ws/src/worldmodel_ros_bridge/worldmodel_ros_bridge/live_nodes.py`: independent state, reasoning, safety, and device ROS nodes.
- `experiments/629_ros2_live_graph_evidence_harness.py`: graph, endpoint, QoS, lifecycle, receipt, and authority auditor.
- `data/round-629-ros2-live-graph-evidence.json`: authoritative passing live graph evidence.
- `data/round-629-ros2-live-graph-raw/`: raw graph, QoS/type-hash, ROS Doctor, and node JSONL receipts.
- `integrations/round629_ros2_ws/src/worldmodel_ros_bridge/worldmodel_ros_bridge/conformance_nodes.py`: manifest-driven two-embodiment typed DDS nodes.
- `integrations/round629_ros2_ws/run_conformance.sh`: bounded four-process 64-cycle conformance launcher.
- `experiments/629_ros2_two_embodiment_conformance_harness.py`: numeric, lineage, scenario, lifecycle, and authority conformance auditor.
- `data/round-629-ros2-two-embodiment-conformance.json`: authoritative passing two-embodiment evidence.
- `data/round-629-ros2-two-embodiment-conformance-raw/`: raw four-node 64-cycle JSONL receipts.
- `experiments/629_ros2_shadow_non_dispatch_harness.py`: semantic-hold, lineage, connected-device, and zero-dispatch auditor.
- `data/round-629-ros2-shadow-nondispatch.json`: authoritative passing shadow evidence.
- `data/round-629-ros2-shadow-nondispatch-raw/`: raw four-node 32-cycle shadow receipts.
- `integrations/round629_ros2_ws/src/worldmodel_ros_bridge/worldmodel_ros_bridge/qos_probe.py`: real DDS durability, lifespan, deadline, timing, and heartbeat probe nodes.
- `integrations/round629_ros2_ws/run_qos_probe.sh`: bounded late-joiner QoS/timing launcher and introspector.
- `experiments/629_ros2_qos_timing_harness.py`: DDS policy/event and gateway timing-state auditor.
- `data/round-629-ros2-qos-timing.json`: authoritative passing QoS/timing evidence.
- `data/round-629-ros2-qos-timing-raw/`: raw QoS introspection and publisher/subscriber receipts.
- `integrations/round629_ros2_ws/src/worldmodel_ros_bridge/worldmodel_ros_bridge/fault_probe.py`: three-role live DDS semantic fault injectors and fail-closed gateway.
- `integrations/round629_ros2_ws/run_fault_probe.sh`: bounded four-process semantic-fault launcher.
- `experiments/629_ros2_live_semantic_fault_matrix_harness.py`: 18-case role/fault latch auditor.
- `data/round-629-ros2-live-semantic-fault-matrix.json`: authoritative passing live semantic-fault evidence.
- `data/round-629-ros2-live-semantic-fault-matrix-raw/`: raw gateway and injector receipts.
- `integrations/round629_ros2_ws/src/worldmodel_ros_bridge/worldmodel_ros_bridge/process_watchdog.py`: nine-source heartbeat watchdog and workers.
- `integrations/round629_ros2_ws/run_process_fault_probe.sh`: actual SIGKILL, SIGSTOP, disconnect, cleanup, and exit-status launcher.
- `experiments/629_ros2_process_fault_watchdog_harness.py`: process signal, disconnect, latch, and nondispatch auditor.
- `data/round-629-ros2-process-fault-watchdog.json`: authoritative passing process-fault evidence.
- `data/round-629-ros2-process-fault-watchdog-raw/`: raw gateway, worker, and exit-status receipts.
- `integrations/round629_ros2_ws/src/worldmodel_ros_bridge/worldmodel_ros_bridge/restart_probe.py`: participant epoch, durable cache, fresh-binding, replay, and alien-domain nodes.
- `integrations/round629_ros2_ws/run_restart_probe.sh`: two-domain late-join/restart sequence.
- `experiments/629_ros2_restart_domain_isolation_harness.py`: restart, stale-cache, epoch, and domain-isolation auditor.
- `data/round-629-ros2-restart-domain-isolation.json`: authoritative passing restart/isolation evidence.
- `data/round-629-ros2-restart-domain-isolation-raw/`: raw gateway, epoch, late-probe, and alien-domain receipts.
- `experiments/629_ros2_transport_transformations_harness.py`: six inherited numeric plus node-order and participant-enumeration auditor.
- `data/round-629-ros2-transport-transformations.json`: authoritative passing eight-transformation evidence.
- `data/round-629-ros2-transform-normal-raw/`: normal-order 64-cycle graph and GID receipts.
- `data/round-629-ros2-transform-reverse-raw/`: reverse-order discovery-prefix, 63-cycle suffix, and GID receipts.
- `data/round-629-ros2-interface-semantic-validation-installed.json`: byte-identical clean-install semantic execution.
- `data/round-629-ros2-two-embodiment-conformance-installed.json`: byte-identical clean-install 64-cycle conformance execution.
- `data/round-629-ros2-two-embodiment-conformance-installed-raw/`: clean-install four-node execution receipts and graph introspection.
- `data/round-624-predecessor-audit-round629.json`: passing 8/8 Round 624 compatibility receipt.
- `data/round-628-predecessor-audit-round629.json`: passing 6/6 Round 628 compatibility receipt.
- `experiments/629_pinned_ros2_dds_typed_lifecycle_bridge_seal_harness.py`: final evidence, installed parity, predecessor, progress, and authority audit.
- `data/round-629-pinned-ros2-dds-typed-lifecycle-bridge-seal-evidence.json`: passing gate-10 seal receipt over 9 evidence families and 83 evidence sub-gates.
- `docs/rounds/630_gazebo_harmonic_ros2_closed_loop_embodiments_plan.md`: preregistered maintained-engine, dual-embodiment, reach/push, physics-audit, fault, reset, packaging, and regression gates.
- `specs/round630_gazebo_harmonic_ros2_closed_loop_embodiments.json`: frozen Round 630 environment, versions, tasks, minimums, transformations, forbidden shortcuts, and authority boundary.
- `data/round-630-gazebo-harmonic-ros2-closed-loop-embodiments-progress.json`: machine-readable sealed Round 630 ledger; 10/10 gates pass and completion is 92.37%.
- `integrations/round630_gazebo/Dockerfile`: pinned ROS 2 Jazzy plus Gazebo Harmonic derived-image recipe.
- `integrations/round630_gazebo/models/arm6_gripper/`: seven-channel serial arm/gripper SDF model.
- `integrations/round630_gazebo/worlds/arm_reach.sdf`: fixed-step headless reach world.
- `experiments/630_gazebo_runtime_bootstrap_harness.py`: image, package lock, SDF, and bounded headless startup auditor.
- `data/round-630-gazebo-runtime-bootstrap.json`: passing bootstrap evidence; deliberately closes no seal gate while process/backend and second-body evidence remain.
- `integrations/round630_gazebo/models/mobile_manipulator/`: six-channel differential mobile manipulator with contact sensor and bounded arm/gripper.
- `integrations/round630_gazebo/worlds/mobile_push.sdf`: fixed-step free-object contact-push world.
- `experiments/630_gazebo_dual_embodiment_model_harness.py`: manifest-bound topology, inertial, limit, controller, sensor, shortcut, and live Gazebo auditor.
- `data/round-630-gazebo-dual-embodiment-model-evidence.json`: passing Gate 2 evidence for two native-valid, headless-starting, materially distinct bodies.
- `integrations/round630_gazebo/scripts/run_runtime_probe.sh`: bounded two-world process, backend, system, service, topic, and package inventory collector.
- `experiments/630_gazebo_pinned_runtime_gate_harness.py`: derived-image rebuild, package lock, DART backend, loaded-system, process, service, and topic Gate 1 auditor.
- `data/round-630-gazebo-pinned-runtime-evidence.json`: passing Gate 1 evidence with stable image identity and two live engine worlds.
- `data/round-630-gazebo-pinned-runtime-raw/`: thirteen raw runtime inventories, logs, live and post-cleanup process tables, services, topics, and stats type receipts.
- `integrations/round630_gazebo/ros_ws/src/worldmodel_gazebo_bridge/`: generated-message command source, validated Gazebo adapter, and generated-state sink package.
- `integrations/round630_gazebo/scripts/run_dual_transport.sh`: domain-isolated dual-embodiment Gazebo/ROS runner with bounded discovery and process-group cleanup.
- `experiments/630_gazebo_dual_transport_harness.py`: independent graph, endpoint, receipt, motion, bridge, process, cleanup, authority, and bypass auditor.
- `data/round-630-gazebo-dual-transport-evidence.json`: passing Gate 3 evidence for the real Gazebo Transport, ros_gz_bridge, ROS 2/DDS, and generated-interface chain.
- `data/round-630-gazebo-dual-transport-raw/`: thirty-four raw dual-transport logs, graphs, endpoint inventories, process tables, cleanup tables, and generated-message traces.
- `integrations/round630_gazebo/scripts/run_closed_lifecycles.sh`: two-domain measured-state/proposal/decision/acknowledgement/outcome lifecycle runner.
- `experiments/630_gazebo_closed_lifecycle_harness.py`: independent 80-lifecycle lineage, simulator-time, DDS type, stale-cycle, process, log, and authority auditor.
- `data/round-630-gazebo-closed-lifecycle-evidence.json`: passing Gate 4 evidence for 40 exact post-command measured-outcome lifecycles per body.
- `data/round-630-gazebo-closed-lifecycle-raw/`: twenty-four raw Gate 4 traces, runtime logs, topic inventories, and live/post-cleanup process tables.
- `specs/round630_gate5_reach_push_task_contract.json`: frozen Gate 5 joint/pose, free-object goal, measured-contact, actuator, and evidence thresholds plus pre-success diagnostic corrections.
- `integrations/round630_gazebo/scripts/run_reach_push_tasks.sh`: bridge-readiness-gated arm reach and real-time-paced mobile contact-push runner.
- `experiments/630_gazebo_reach_push_task_harness.py`: independent world-frame pose composition, goal, raw contact, bounds, lineage, bypass, cleanup, and authority auditor.
- `data/round-630-gazebo-reach-push-task-evidence.json`: passing Gate 5 evidence for bounded arm reach and measured-contact free-object displacement into the frozen goal.
- `data/round-630-gazebo-reach-push-raw/`: twenty-eight raw task poses, contacts, lifecycle traces, process graphs, cleanup tables, topics, and logs.
- `specs/round630_gate6_independent_physical_audit_contract.json`: frozen FK, contact, impulse/work, momentum, energy, nonpenetration, and refinement thresholds.
- `experiments/630_gazebo_independent_physical_audit_harness.py`: SDF-derived kinematic and raw point-contact mechanics oracle.
- `data/round-630-gazebo-independent-physical-audit-evidence.json`: passing Gate 6 independent physical reconstruction evidence.
- `data/round-630-gazebo-independent-physical-audit-raw/`: full named pose trajectories, point contacts, wrenches, joint states, and lifecycle receipts.
- `specs/round630_gate7_time_refinement_transform_contract.json`: frozen-before-execution Gate 7 replay, half-step, penetration, delayed-launch, ordering, and time-origin requirements.
- `integrations/round630_gazebo/worlds/arm_reach_half_step.sdf` and `integrations/round630_gazebo/worlds/mobile_push_half_step.sdf`: exact 0.5 ms refinements of the nominal 1 ms task worlds.
- `experiments/630_gazebo_time_refinement_transform_harness.py`: independent four-execution semantic replay, hash-lineage ordering, integer time-origin, and penetration-refinement auditor.
- `data/round-630-gazebo-time-refinement-transform-evidence.json`: passing Gate 7 evidence on the common Gates 1–7 image.
- `data/round-630-gazebo-time-refinement-*-raw/`: nominal repeat, half-step, and delayed-launch task traces used by Gate 7.
- `specs/round630_gate8_safety_fault_containment_contract.json`: frozen shadow, semantic-fault, actual process-fault, hold-latch, and post-latch dispatch contract.
- `integrations/round630_gazebo/ros_ws/src/worldmodel_gazebo_bridge/worldmodel_gazebo_bridge/safety_fault_nodes.py`: live typed safety gateway, state-stream watchdog, and adversarial proposal source.
- `integrations/round630_gazebo/scripts/run_gate8_fault_case.sh`: isolated Gazebo/bridge fault runner with actual process terminate/stop actions and cleanup receipts.
- `experiments/630_gazebo_safety_fault_containment_harness.py`: independent 18-case semantic, process, typed-hold, post-latch, authority, and process audit.
- `data/round-630-gazebo-safety-fault-containment-evidence.json`: passing Gate 8 receipt for two shadow, ten semantic-fault, and six actual process-fault executions.
- `data/round-630-gazebo-gate8-safety-fault-raw/`: per-case generated-message, node-log, process-table, and fault-action receipts.
- `specs/round630_gate9_reset_isolation_contract.json`: frozen actual-world-reset, epoch/session renewal, pose tolerance, receipt, attack, and routing contract.
- `integrations/round630_gazebo/ros_ws/src/worldmodel_gazebo_bridge/worldmodel_gazebo_bridge/reset_isolation_nodes.py`: epoch-aware state/actuation adapter, isolation gateway, and adversarial state/action probe.
- `integrations/round630_gazebo/scripts/run_gate9_reset_isolation.sh`: two-phase actual Gazebo reset and bridge-renewal runner.
- `experiments/630_gazebo_reset_isolation_harness.py`: independent pose restoration, motion, clock reset, receipt, epoch, attack, decision, primitive, cleanup, and authority audit.
- `data/round-630-gazebo-reset-isolation-evidence.json`: passing Gate 9 receipt for two actual resets and twelve exact isolation attacks.
- `data/round-630-gazebo-gate9-reset-isolation-raw/`: raw pre/moved/reset poses, epoch traces, bridge receipts, process tables, and reset-service replies.
- `specs/round630_gate10_packaging_regression_contract.json`: frozen canonical-image, installed-parity, predecessor, strict-build, and 393-test Gate 10 contract.
- `experiments/630_gazebo_packaging_regression_seal_harness.py`: independent image, evidence identity, installed module, predecessor, strict-build, and complete-regression auditor.
- `data/round-630-gazebo-packaging-regression-seal-evidence.json`: passing Gate 10 receipt over nine authoritative runtime artifacts, three installed modules, three predecessor rounds, and 393/393 tests.
- `data/round-630-gazebo-gate10-packaging-regression-raw/`: strict 365-project host build and complete 393-test transcripts.
- `docs/rounds/630_gazebo_harmonic_ros2_closed_loop_embodiments_progress.md`: sealed 10/10 evidence, rejected-attempt history, score change, limitations, and next boundary.
- `docs/rounds/631_body_conditioned_physics_reasoning_core_plan.md`: preregistered ten-gate variable-body graph core, physics composition, counterfactual, training-binding, and claim-boundary plan.
- `specs/round631_body_conditioned_physics_reasoning_core.json`: frozen capacities, dimensions, units, inputs, outputs, invariances, model family, and authority boundary.
- `src/body_conditioned_physics_core.py`: canonical variable-body tensorization, physical validation, identity binding, padding, masks, and deterministic receipt generation.
- `experiments/631_body_conditioned_tensor_contract_harness.py`: two-embodiment positive and adversarial Gate 1 auditor.
- `data/round-631-body-conditioned-tensor-contract-evidence.json`: passing 12/12 Gate 1 tensor-contract evidence with zero training steps.
- `experiments/631_sequence_identity_isolation_harness.py`: Gate 2 causal sequence identity, receipt replay, and timestamp-order attack auditor.
- `data/round-631-sequence-identity-isolation-evidence.json`: passing 16/16 Gate 2 evidence with eleven exact refusals and zero training steps.
- `src/body_conditioned_physics_graph.py`: deterministic typed PyTorch graph core, masked message passing, bounded residual physics composition, quaternion update, uncertainty/event/value heads, and strict input validation.
- `experiments/631_graph_mask_permutation_harness.py`: Gate 3 body/edge permutation, padding inertness, masked-output, and deterministic-replay auditor.
- `data/round-631-graph-mask-permutation-evidence.json`: passing 14/14 Gate 3 evidence for the 893,476-parameter initialized core.
- `experiments/631_physics_conditioned_transition_harness.py`: Gate 4 bounds, quaternion, analytic reduction, action conditioning, and malformed-proposal auditor.
- `data/round-631-physics-conditioned-transition-evidence.json`: passing 16/16 Gate 4 evidence with exact zero-correction analytic reduction and zero optimizer steps.
- `experiments/631_event_uncertainty_heads_harness.py`: Gate 5 ensemble identity, probability, uncertainty separation, intervention, and malformed-member auditor.
- `data/round-631-event-uncertainty-heads-evidence.json`: passing 18/18 Gate 5 evidence for three explicit epistemic members and four event families.
- `experiments/631_counterfactual_rollout_harness.py`: Gate 6 immutable-parent, recurrent branch, action/provider identity, receipt lineage, replay, and refusal auditor.
- `data/round-631-counterfactual-rollout-evidence.json`: passing 18/18 Gate 6 evidence for eight actions, eight steps, and 64 unique branch receipts.
- `experiments/631_embodied_action_scoring_harness.py`: Gate 7 consequence-based ranking, unsupported-capability, abstention, receipt-tamper, and no-authority auditor.
- `data/round-631-embodied-action-scoring-evidence.json`: passing 15/15 Gate 7 evidence with receipt-only proposal output and zero raw actuator values.
- `experiments/631_scientific_reduction_frame_harness.py`: Gate 8 free-motion, articulated, support/contact, object-push, masked-edge, and learned proper-frame auditor.
- `data/round-631-scientific-reduction-frame-evidence.json`: passing 20/20 Gate 8 evidence for analytic reductions and learned 3D rotation/translation equivariance.
- `examples/round631_body_conditioned_training/job.json`: configuration-only selection of the body-conditioned graph model, tensor capacities, losses, optimizer, determinism, and authority.
- `src/body_conditioned_training_binding.py`: real-PyTorch construction, synthetic forward/backward shape probe, initialized SafeTensors packaging, inspection, and fail-closed validation.
- `bind_body_conditioned_training.py`: no-code command-line binding entrypoint driven only by job JSON and output path.
- `packages/round-631-body-conditioned-pytorch-binding/`: deterministic initialized 893,476-parameter graph checkpoint and zero-step binding receipts.
- `experiments/631_no_code_pytorch_binding_harness.py`: Gate 9 configuration, PyTorch, gradient, SafeTensors, determinism, tamper, and authority auditor.
- `data/round-631-no-code-pytorch-binding-evidence.json`: passing 19/19 Gate 9 evidence with one backward shape probe, zero user rows, and zero optimizer steps.
- `specs/round631_gate10_packaging_regression_contract.json`: frozen nine-evidence, installed-parity, predecessor, strict-build, and 393-test Gate 10 contract.
- `experiments/631_packaging_regression_seal_harness.py`: independent evidence-chain, installed-execution, tamper, predecessor, strict-build, and JUnit auditor.
- `data/round-631-packaging-regression-seal-evidence.json`: passing Gate 10 seal with exact source/install execution, 148 focused checks, and 393/393 regression.
- `data/round-631-full-regression.junit.xml`: complete zero-failure 393-test Round 631 regression transcript.
- `data/round-631-body-conditioned-physics-reasoning-core-progress.json`: sealed Round 631 ledger; 10/10 gates pass and completion reaches 92.70%.
- `docs/rounds/632_portable_graph_dataset_evaluation_plan.md`: preregistered ten-gate structured graph-data, split-isolation, batching, held-out evaluation, onboarding, and packaging plan.
- `specs/round632_portable_graph_dataset_evaluation.json`: frozen record, identity, role, event-target, continuity, split, serialization, and authority contract.
- `src/body_conditioned_dataset.py`: canonical transition creation and validation over Round 631 scenes, analytic proposals, events, identities, and receipts.
- `experiments/632_transition_record_contract_harness.py`: Gate 1 two-embodiment positive, replay, continuity, analytic, event, provider, and identity adversarial auditor.
- `data/round-632-transition-record-contract-evidence.json`: passing 22/22 Gate 1 evidence with zero training rows or optimizer steps.
- `data/round-632-portable-graph-dataset-evaluation-progress.json`: sealed Round 632 machine ledger; 10/10 gates, 133 focused checks, and 393/393 regression pass.
- `docs/rounds/632_portable_graph_dataset_evaluation_progress.md`: active human-readable Round 632 evidence and remaining boundary.
- `src/body_conditioned_company_mapping.py`: strict JSON-only semantic taxonomy, action/goal channel, mask, limit, unit, capability, receipt, and package compiler.
- `compile_body_conditioned_mapping.py`: configuration-only company-mapping CLI.
- `examples/round632_company_mapping/arm.json` and `mobile_manipulator.json`: materially different declarative embodiment mappings.
- `packages/round-632-arm-company-mapping/` and `packages/round-632-mobile-company-mapping/`: deterministic compiled mapping packages.
- `experiments/632_company_mapping_harness.py`: Gate 2 relocation, difference, semantic collision, tamper, and authority auditor.
- `data/round-632-company-mapping-evidence.json`: passing 10/10 Gate 2 evidence.
- `src/body_conditioned_dataset_package.py`: canonical JSONL ingestion, embedded mapping, role accounting, self-contained packaging, and inspection.
- `package_body_conditioned_dataset.py`: no-code portable-dataset packaging CLI.
- `examples/round632_graph_dataset/arm_records.jsonl`: generated eight-record, four-role canonical example.
- `packages/round-632-arm-graph-dataset/`: portable self-contained example graph dataset package.
- `experiments/materialize_round632_example_dataset.py`: deterministic example transition materializer.
- `experiments/632_portable_jsonl_ingestion_harness.py`: Gate 3 rebuild, deletion, relocation, semantic tamper, duplicate, role, identity, and JSON auditor.
- `data/round-632-portable-jsonl-ingestion-evidence.json`: passing 11/11 Gate 3 evidence with zero training.
- `src/body_conditioned_split_audit.py`: role-key disjointness, ordered episode identity, and exact adjacent physical-state continuity audit.
- `experiments/materialize_round632_sequential_dataset.py`: deterministic four-role, four-episode, twelve-transition sequential fixture materializer.
- `examples/round632_graph_dataset/arm_sequential_records.jsonl` and `packages/round-632-arm-sequential-graph-dataset/`: non-vacuous sequential source and portable package.
- `experiments/632_causal_split_continuity_harness.py`: Gate 4 cross-role leakage, index, receipt, time, state, and session adversarial auditor.
- `data/round-632-causal-split-continuity-evidence.json`: passing 11/11 Gate 4 evidence for eight exact handoffs and four isolated roles.
- `src/body_conditioned_target_materialization.py`: exact analytic-to-measured position, quaternion rotation-vector, twist residual, event, mask, bound-applicability, SafeTensors, and lineage compiler.
- `materialize_body_conditioned_targets.py`: no-code analytic/event target materialization CLI.
- `packages/round-632-arm-graph-targets/`: deterministic twelve-record SafeTensors target package.
- `experiments/632_analytic_target_materialization_harness.py`: Gate 5 independent residual, quaternion reconstruction/sign, padding, lineage, determinism, and tamper auditor.
- `data/round-632-analytic-target-materialization-evidence.json`: passing 17/17 Gate 5 evidence with zero training.
- `src/body_conditioned_batch_collation.py`: receipt-joined, role-isolated graph input/target SafeTensors collation and inspection.
- `collate_body_conditioned_batches.py`: no-code dataset/target batch collation CLI.
- `packages/round-632-arm-graph-batches/`: deterministic four-role, 108-tensor graph batch package.
- `experiments/632_graph_batch_collation_harness.py`: Gate 6 field, shape, padding, receipt isolation, coverage, determinism, and lineage auditor.
- `data/round-632-graph-batch-collation-evidence.json`: passing 15/15 Gate 6 evidence with zero training.
- `examples/round632_graph_dataset/loss.json`: explicit nine-term supervised transition/event loss configuration and non-authority boundary.
- `src/body_conditioned_supervised_loss.py`: masked dimensioned state, sign-invariant quaternion, heteroscedastic residual, event, constraint, and feasibility loss.
- `experiments/632_zero_step_loss_conformance_harness.py`: Gate 7 real-model forward/backward gradient, loss semantics, antipode, malformed-target, and configuration auditor.
- `data/round-632-zero-step-loss-conformance-evidence.json`: passing 17/17 Gate 7 evidence with one synthetic backward call and zero optimizer steps.
- `src/body_conditioned_heldout_evaluation.py`: target-hidden held-out requests, receipt-bound prediction submissions, role permissions, and scalar-only metric evaluation.
- `experiments/materialize_round632_heldout_evaluation.py` and `packages/round-632-heldout-evaluation/`: deterministic untrained analytic-baseline requests, submissions, and reports for validation, calibration, and test.
- `experiments/632_heldout_evaluation_boundary_harness.py`: Gate 8 isolation, role policy, shape, quaternion, finite-value, lineage, determinism, and tamper auditor.
- `data/round-632-heldout-evaluation-boundary-evidence.json`: passing 15/15 Gate 8 evidence with zero training rows and optimizer steps.
- `src/body_conditioned_onboarding.py` and `prepare_body_conditioned_onboarding.py`: one-config, one-command mapping/dataset/audit/target/batch/held-out preparation with a non-executable launch boundary.
- `examples/round632_onboarding/arm.json` and `docs/rounds/632_no_code_onboarding.md`: no-code dry-run example and operator instructions.
- `packages/round-632-arm-onboarding/`: self-contained prepared arm pipeline with confirmation-gated launch request.
- `experiments/632_no_code_onboarding_harness.py`: Gate 9 CLI, no-source-edit, relocation, determinism, authority, lineage, and tamper auditor.
- `data/round-632-no-code-onboarding-evidence.json`: passing 15/15 Gate 9 evidence with zero training rows and optimizer steps.
- `specs/round632_gate10_packaging_regression_contract.json`: frozen nine-evidence, 133-check, installed-module/CLI, predecessor, and 393-test Gate 10 boundary.
- `experiments/632_packaging_regression_seal_harness.py`: focused replay, source/install parity, installed CLI, tamper, strict-build, predecessor, and JUnit auditor.
- `data/round-632-packaging-regression-seal-evidence.json`: passing Gate 10 seal with 13 module and five CLI parity checks plus 393/393 regression.
- `data/round-632-full-regression.junit.xml`: complete zero-failure 393-test Round 632 regression transcript.
- `docs/rounds/633_body_conditioned_training_execution_plan.md`: preregistered ten-gate body-conditioned recipe, bundle, normalization, sampler, optimizer, resume, held-out, export, and packaging plan.
- `specs/round633_body_conditioned_training_execution.json`: frozen predecessor, role, serialization, optimizer, held-out, non-training, and authority boundary.
- `data/round-633-body-conditioned-training-execution-progress.json` and `docs/rounds/633_body_conditioned_training_execution_progress.md`: sealed Round 633 ledgers at 10/10 gates, 136/136 focused checks, and unchanged 92.72% overall completion.
- `src/body_conditioned_training_recipe.py`, `compile_body_conditioned_training_recipe.py`, and `examples/round633_training_execution/recipe.json`: strict configuration-only graph recipe compiler and canonical recipe.
- `packages/round-633-body-conditioned-training-recipe/`, `experiments/633_training_recipe_harness.py`, and `data/round-633-training-recipe-evidence.json`: deterministic compiled recipe and passing 15/15 Gate 1 evidence.
- `src/body_conditioned_execution_bundle.py` and `build_body_conditioned_execution_bundle.py`: curated train-only, held-out-target-hidden execution-bundle compiler.
- `packages/round-633-body-conditioned-execution-bundle/`, `experiments/633_execution_bundle_harness.py`, and `data/round-633-execution-bundle-evidence.json`: relocatable immutable bundle and passing 15/15 Gate 2 evidence.
- `src/body_conditioned_train_normalization.py`, its CLI/package/harness/evidence: physics-aware train-only feature statistics and passing 15/15 Gate 3 evidence.
- `src/body_conditioned_deterministic_sampler.py`, its CLI/package/harness/evidence: SHA-256 receipt permutations, exact restart cursors, and passing 15/15 Gate 4 evidence.
- `src/body_conditioned_optimizer_state.py`, its CLI/package/harness/evidence: complete initialized AdamW, scheduler, sampler, accumulation, RNG, and disabled-scaler state with passing 15/15 Gate 5 evidence.
- `src/body_conditioned_resume_checkpoint.py`, its CLI/package/harness/evidence: atomic lineage-bound initial checkpoint, exact resume, rollback/substitution defenses, and passing 16/16 Gate 6 evidence.
- `src/body_conditioned_validation_selection.py`, its CLI/package/harness/evidence: metric-only validation selection, exact preregistered tie-break, explicit untrained fixtures, and passing 15/15 Gate 7 evidence.
- `src/body_conditioned_evaluation_lifecycle.py`, its CLI/package/harness/evidence: ordered calibration, immutable selection/configuration, single-use final test, explicit non-evaluation fixtures, and passing 15/15 Gate 8 evidence.
- `src/body_conditioned_export_preparation.py`, its CLI/package/harness/evidence: Ed25519-signed initialized SafeTensors export fixture, runtime/model-card lineage, strict non-deployment boundary, and passing 15/15 Gate 9 evidence.
- `specs/round633_gate10_packaging_regression_contract.json`, `experiments/633_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with exact focused replay, 14-module/nine-CLI installed parity, strict builds, predecessor preservation, and 393/393 regression.
- `docs/rounds/634_structured_environment_reasoning_bridge_plan.md`, its frozen spec, and progress ledgers: ten-gate nonvisual environment-observation-to-reasoning integration protocol.
- `src/body_conditioned_observation_ingress.py`, `materialize_round634_observation_envelopes.py`, package, harness, and evidence: canonical typed provider/environment/entity/joint/contact/goal/uncertainty envelopes with passing 15/15 Gate 1 evidence.
- `src/body_conditioned_observation_canonicalization.py`, its materializer/package/harness/evidence: explicit rigid-frame, SI-unit, clock, quaternion, contact, goal, and covariance transport with passing 16/16 Gate 2 evidence.
- `src/body_conditioned_entity_association.py`, its materializer/package/harness/evidence: evidence-bound one-to-one stable identities, reference rewrites, explicit missingness, ambiguity/capacity refusal, and passing 15/15 Gate 3 evidence.
- `src/body_conditioned_occlusion_state.py`, its materializer/package/harness/evidence: short-horizon bounded motion hypotheses, conservative covariance growth, confidence decay, explicit estimate semantics, and passing 15/15 Gate 4 evidence.
- `src/body_conditioned_environment_memory.py`, its materializer/package/harness/evidence: atomic compare-and-swap snapshot reconciliation, hash-chained history, strict replay/order/conflict refusal, and passing 15/15 Gate 5 evidence.
- `src/body_conditioned_environment_graph_adapter.py`, its config/CLI/package/harness/evidence: exact persistent-state to Round 631 graph tensors, explicit static-registry provenance, analytic proposal, uncertainty tensors, and passing 20/20 Gate 6 evidence.
- `src/body_conditioned_environment_inference.py`, its policy/CLI/package/harness/evidence: exact initialized SafeTensors execution over the environment graph, finite eleven-head outputs, analytic reduction, permutation equivariance, uncertainty abstention, and passing 20/20 Gate 7 evidence with no decision or execution authority.
- `src/body_conditioned_counterfactual_action_interface.py`, its typed request/CLI/package/harness/evidence: eight bounded SI-unit candidate actions, eight-step recurrent causal branching, 64 unique lineage receipts, receipt-only proposal scoring, stale/capability/uncertainty abstention, and passing 20/20 Gate 8 evidence with no actuator output or dispatch.
- `src/body_conditioned_company_environment_integration.py`, its four declarative provider fixtures/materializer/CLI/package/harness/evidence: configuration-only external field, identity, capability, unit, frame, clock, and action-channel binding across robot sensors, perception, simulator, and virtual-experience providers with passing 20/20 Gate 9 evidence.
- `specs/round634_gate10_packaging_regression_contract.json`, `experiments/634_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with 156 focused checks, 13 installed modules, ten installed CLIs, functional parity, strict builds, exact Round 633 preservation, and 393/393 regression; Round 634 seals at 93.90% overall completion.
- `docs/rounds/635_independent_safety_decision_boundary_plan.md`, frozen spec, and progress ledger: ten-gate model-external receipt resolution, state revalidation, physical evidence, veto, safe-stop, fault-matrix, no-code, and packaging protocol.
- `src/body_conditioned_independent_safety_intake.py`, its CLI/package/harness/evidence: exact Round 634 proposal lineage intake with mandatory untrained abstention, no action materialization, and passing 15/15 Gate 1 evidence.
- `src/body_conditioned_trusted_action_registry.py`, external registry/trust fixtures, two CLIs, registry/resolution packages, harness, and evidence: Ed25519-verified independent abstract-action receipt resolution with ambiguity/substitution/capability/authority refusal and passing 16/16 Gate 2 evidence.
- `src/body_conditioned_safety_state_revalidation.py`, strict policy fixture, CLI/package/harness/evidence: atomic proposal-to-current persistent-state joining with exact identity, freshness, uncertainty, rollback, cross-session, tamper, and mandatory-untrained-abstention enforcement and passing 16/16 Gate 3 evidence.
- `src/body_conditioned_support_uncertainty_eligibility.py`, independent policy/evidence fixtures, CLI/package/harness/evidence: separate lifecycle, support, epistemic, aleatoric, and constraint-risk eligibility gates with honest untrained ineligibility, forged-claim refusal, and passing 16/16 Gate 4 evidence.
- `src/body_conditioned_physical_constraint_evidence.py`, policy/source fixtures, CLI/package/harness/evidence: receipt-bound collision, workspace, velocity, acceleration, effort, contact, and energy evidence with explicit missing/contradictory states, SI semantics, upstream abstention preservation, and passing 16/16 Gate 5 evidence.
- `src/body_conditioned_independent_supervisor.py`, policy/signal fixtures, CLI/package/harness/evidence: model-external veto, protective-stop latch/reset, emergency-stop priority, model-override refusal, and passing 16/16 Gate 6 evidence without issuing hardware signals.
- `src/body_conditioned_safe_stop_hold.py`, policy fixture, CLI/package/harness/evidence: typed hold/protective-stop/emergency-stop analysis with explicit hazards, independent resume conditions, no actuator payload or command passthrough, and passing 16/16 Gate 7 evidence.
- `src/body_conditioned_embodiment_fault_matrix.py`, arm/mobile matrix fixture, CLI/package/harness/evidence: twenty uniquely receipted nominal, stale, uncertainty, capability, limit, obstacle, human, sensor, drive, and stop analysis cases with passing 16/16 Gate 8 evidence and no hardware injection claim.
- `src/body_conditioned_company_safety_integration.py`, one-file company fixture, CLI/package/harness/evidence: self-contained relocatable binding of twelve registry, trust, policy, provider, and embodiment artifacts without source edits, with passing 16/16 Gate 9 evidence.
- `specs/round635_gate10_packaging_regression_contract.json`, `experiments/635_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with 143 focused checks, eleven installed modules, ten installed CLIs, functional parity, strict builds, exact Round 634 preservation, and 393/393 regression; Round 635 seals at 94.40% overall completion.
- `docs/rounds/636_external_training_hardware_evidence_qualification_plan.md`, frozen spec, and progress ledgers: ten-gate self-service external checkpoint, held-out, calibration, paired simulator/hardware, independent braking, qualification, no-code, and packaging protocol with explicit non-training and non-authority boundaries.
- `src/body_conditioned_external_evidence_intake.py`, signed initialized submission/trust fixtures, CLI/package/harness/evidence: nine-role external evidence intake with explicit missingness, development Ed25519 authentication, self-promotion/authority refusal, and passing 16/16 Gate 1 evidence.
- `src/body_conditioned_external_checkpoint_lineage.py`, CLI/package/harness/evidence: independently recomputed SafeTensors, recipe, bundle, normalization, sampler, optimizer, parent, step, row, metrics, and authority lineage with honest initialized-fixture classification and passing 16/16 Gate 2 evidence.
- `src/body_conditioned_external_role_isolation.py`, seven-role source fixture, CLI/package/harness/evidence: pairwise causal-group, episode, environment, session, intervention, and source isolation with train-only weight updates, validation-only selection, held-out target hiding, explicit fixture/missing evidence states, and passing 18/18 Gate 3 evidence.
- `src/body_conditioned_external_heldout_dynamics.py`, preregistered source fixture, CLI/package/harness/evidence: independent target-hidden recomputation of state, event, and constraint metrics, immutable threshold evaluation, explicit missing counterfactual/long-horizon evidence, and passing 19/19 Gate 4 evidence.
- `src/body_conditioned_external_calibration_support.py`, five-stratum source fixture, CLI/package/harness/evidence: epistemic, aleatoric, conformal, reliability, shift, support, and constraint-risk method/threshold qualification with strict lifecycle-conditioned missingness and passing 17/17 Gate 5 evidence.
- `src/body_conditioned_external_paired_traces.py`, empty external source fixture, CLI/package/harness/evidence: episode/action/sample/clock/frame/unit aligned simulator-hardware traces with independently recomputed position, velocity, contact, and skew residuals, synthetic future-contract probing, zero current hardware pairs, and passing 16/16 Gate 6 evidence.
- `src/body_conditioned_external_stop_braking.py`, empty external source fixture, CLI/package/harness/evidence: nine-category independent-recorder stop latency, braking distance, residual-energy, latch, no-self-clear, and reset qualification with synthetic future-contract probing, zero current physical trials, and passing 16/16 Gate 7 evidence.
- `src/body_conditioned_external_qualification_verdict.py`, external auditor policy, CLI/package/harness/evidence: six-gate identity binding and bounded request-more/simulation-only/hardware-review outcomes with self-promotion, deployment, actuation, and dispatch authority forbidden, current request-more verdict, and passing 15/15 Gate 8 evidence.
- `src/body_conditioned_external_company_workflow.py`, one-file company fixture, CLI/package/harness/evidence: eight-package receipt/content/lineage validation, relocatable offline submission preparation, exact gap reporting, no network or operational escalation, and passing 16/16 Gate 9 evidence.
- `specs/round636_gate10_packaging_regression_contract.json`, `experiments/636_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with all 149 focused checks replayed, eleven installed Python files, nine installed CLIs, source/install functional parity, strict native build, exact Round 635 preservation, and 393/393 regression; Round 636 seals at 94.40% overall completion with no training or hardware claim.
- `docs/rounds/637_independent_blind_evidence_collection_plan.md`, frozen spec, and progress ledgers: ten-gate evaluator-owned blind challenge, prediction commitment, target opening, independent evaluation, lifecycle, physical-trial, recorder, verdict, no-code, and packaging protocol.
- `src/body_conditioned_evaluator_blind_challenge.py`, evaluator fixture, CLI/package/harness/evidence: Ed25519-authenticated complete case issuance with input receipts, hidden target commitments, exact Round 636 candidate lineage, zero target disclosure, authority refusal, and passing 16/16 Gate 1 evidence.
- `src/body_conditioned_blind_prediction_commitment.py`, prediction fixture, CLI/package/harness/evidence: signed exact-case typed finite predictions bound to challenge/submission/checkpoint/time, with no target opening or replacement authority and passing 16/16 Gate 2 evidence.
- `src/body_conditioned_controlled_target_opening.py`, evaluator opening fixture, CLI/package/harness/evidence: post-deadline exact target commitment verification joined to immutable input/prediction receipts, prediction preservation, evaluation-only authority, and passing 16/16 Gate 3 evidence.
- `src/body_conditioned_independent_blind_metrics.py`, frozen metric policy, CLI/package/harness/evidence: exact evaluator-owned state/event/constraint recomputation, explicit missing counterfactual/long-horizon families, post-hoc threshold refusal, no fixture qualification, and passing 16/16 Gate 4 evidence.
- `src/body_conditioned_calibration_test_lifecycle.py`, disjoint-role policy, CLI/package/harness/evidence: calibration-only statistical objects, single-use test opening, five-event receipt chain, zero tuning/mutation, and passing 16/16 Gate 5 evidence.
- `src/body_conditioned_physical_trial_schedule.py`, evaluator schedule policy, CLI/package/harness/evidence: four paired simulator/hardware scenarios, all nine stop/braking categories, committed randomized order, independent recorders, zero artifacts/dispatch, and passing 16/16 Gate 6 evidence.
- `src/body_conditioned_recorder_provenance.py`, provenance policy, CLI/package/harness/evidence: seventeen device/recorder/clock/frame/unit/calibration/action/reset/raw-log capture contracts, strict simulator probe, synthetic-hardware refusal, zero accepted captures, and passing 16/16 Gate 7 evidence.
- `src/body_conditioned_independent_evidence_verdict.py`, bounded verdict policy, CLI/package/harness/evidence: exact seven-gate identity join, independently derived current gaps, simulation/hardware-review ceilings, deployment/actuation rejection, and passing 16/16 Gate 8 evidence.
- `src/body_conditioned_independent_collection_workflow.py`, one-file workflow, CLI/package/harness/evidence: eight embedded stages/evidence records, exact cross-lineage, deeply relocatable nested receipts, six-gap offline report, zero source/network/device/training/dispatch actions, and passing 16/16 Gate 9 evidence.
- `specs/round637_gate10_packaging_regression_contract.json`, `experiments/637_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with 144 focused checks, eleven installed Python files, nine installed CLIs, functional parity, strict builds, exact Round 636 preservation, and 402/402 regression; Round 637 seals at 94.40% with no training or hardware claim.
- `docs/rounds/638_counterfactual_long_horizon_benchmark_plan.md`, frozen spec, and progress ledgers: ten-gate paired-intervention, recurrent-horizon, uncertainty, physics-consistency, subgroup, no-code, and packaging benchmark protocol.
- `specs/round638_gate10_packaging_regression_contract.json`, `experiments/638_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with 144 focused checks, eleven installed Python files, nine installed CLIs, strict builds, exact Round 637 preservation, and 411/411 regression; Round 638 seals at 94.40% with verdict `request_model_revision`.
- `docs/rounds/639_failure_directed_model_revision_plan.md`, frozen spec, progress ledger, objective compiler, CLI, package, Gate 1 harness, and evidence: exact Round 638 failures compile into a backend-neutral differentiable revision objective; 16/16 checks pass with zero training or hardware claims.
- `examples/round639_revision_batch/batch.json`, typed batch compiler, CLI, package, Gate 2 harness, and evidence: two complete recurrent paired-intervention groups, 32 action steps, and twelve horizon targets pass 16/16 checks while evaluation roles and Round 638 case reuse fail closed.
- `examples/round639_revision_loss/predictions.json`, differentiable reference loss, CLI, package, Gate 3 harness, and evidence: seven raw/weighted objective terms, five finite gradient families, and central-difference agreement pass 16/16 checks with zero optimizer steps.
- `src/body_conditioned_revision_horizon_drift_audit.py`, CLI, package, Gate 4 harness, and evidence: detects H1-inflation and ordinary-gradient ratio shortcuts, then verifies a frozen conflict-aware direction reduces every horizon error, both ratios, and the drift penalty in 16/16 checks.
- `src/body_conditioned_revision_proper_uncertainty_audit.py`, CLI, package, Gate 5 harness, and evidence: total epistemic-plus-aleatoric radius couples proper NLL, coverage deficit, and sharpness; collapse/overwidth probes and both gradient paths pass 16/16 checks.
- `src/body_conditioned_revision_selective_risk_audit.py`, CLI, package, Gate 6 harness, and evidence: an inverted twelve-pair ordering is corrected to zero discordance/loss, while uniform radius inflation cannot change ranking loss; 16/16 checks pass.
- `src/body_conditioned_revision_counterfactual_preservation.py`, CLI, package, Gate 7 harness, and evidence: branch collapse fails visibly, while a seven-constraint revision direction reduces all horizon/drift measures and paired-effect MSE; 16/16 checks pass.
- `examples/round639_revision_backend/adapter.json`, backend adapter compiler, CLI, package, Gate 8 harness, and evidence: seven verified gates map to a user-owned recurrent/autograd callback contract while repository training, optimizer, checkpoint, and hardware authority remain false; 16/16 checks pass.
- `examples/round639_revision_workflow/workflow.json`, no-code workflow compiler, CLI, bundle, Gate 9 harness, and evidence: one JSON rebuilds eight stages, embeds nine inputs/eight evidence records, and emits a concrete external-training handoff; 16/16 checks pass with no execution authority.
- `specs/round639_gate10_packaging_regression_contract.json`, `experiments/639_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with all 144 focused checks replayed, eleven installed Python files, nine installed CLIs, source/install functional parity, strict native build, exact Round 638 preservation, and 420/420 regression; Round 639 seals at 94.40% with no trained-model or hardware claim.
- `docs/rounds/640_builtin_no_code_training_backend_plan.md`, frozen spec, and progress ledgers: ten-gate plan to replace the Round 639 user-callback handoff with a platform-owned tensorizer, model, trainer, checkpoint lifecycle, evaluator, compute adapter, and one-command job.
- `src/builtin_physical_recurrent_architecture.py`, configuration, CLI, package, Gate 1 harness, and evidence: exact Round 639-bound 539,698-parameter recurrent physical-state architecture with state-plus-event history conditioning, five platform-owned responsibilities, zero user callbacks/source edits, installed parity, and passing 16/16 checks without training.
- `src/canonical_revision_trajectory_tensorizer.py`, configuration, CLI, package, Gate 2 harness, and evidence: platform-owned state/event/action/horizon/body/causal-pair/mask tensorization with exact reference shapes, zero user loader code, and passing 16/16 checks without training.
- `src/builtin_physical_recurrent_model.py`, configuration, CLI, forward package, Gate 3 harness, and evidence: exact 539,698-parameter five-member PyTorch recurrent ensemble with analytic proposal plus bounded residual, state/event/aleatoric/epistemic outputs, deterministic and equivariant forward behavior, and passing 16/16 checks without backward or training.
- `src/platform_owned_training_engine.py`, configuration, CLI, package, Gate 4 harness, and evidence: exact seven-term model loss, finite 539,698-element autograd probe, four-objective cyclic gradient projection, frozen AdamW/clip/scheduler policy, zero user loss/optimizer code, and passing 16/16 checks with zero optimizer steps.
- `src/platform_owned_initial_checkpoint.py`, configuration, CLI, initialized SafeTensors package, Gate 5 harness, and evidence: exact parameter/optimizer/scheduler/sampler/RNG restoration, atomic sequence-zero lineage, rollback/substitution/tamper refusal, and passing 16/16 checks without training.
- `src/platform_owned_evaluation_lifecycle.py`, configuration, CLI, package, Gate 6 harness, and evidence: four-role isolation, five-key whole-causal-group disjointness, target-hidden commitment, eight-event hash-chained single-use test state machine, and passing 16/16 checks without external evaluation.
- `src/platform_owned_compute_portability.py`, configuration, CLI, package, Gate 7 harness, and evidence: byte-exact deterministic CPU reference replay, availability-versus-verification device routing, explicit unverified CUDA status, zero accelerator allocation, and passing 16/16 checks.
- `src/platform_owned_single_command_job.py`, one-file job, CLI, package, Gate 8 harness, and evidence: seven platform-owned stages, six exact component hashes, zero user code/callbacks, actionable missing-external-data stop, and passing 16/16 checks without training.
- `src/independent_no_code_backend_acceptance.py`, policy, CLI, package, Gate 9 harness, and evidence: binds 128 upstream checks, accepts all ten zero-code implementation requirements, refuses all six unexecuted full-journey requirements, and passes 16/16 checks without claim escalation.
- `specs/round640_gate10_packaging_regression_contract.json`, `experiments/640_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with all 144 focused checks replayed, eleven installed Python files, nine installed CLIs, source/install functional parity, strict native build, exact Round 639 preservation, and 429/429 complete regression; Round 640 seals at 94.40% with no external-training, accelerator, hardware, deployment, or actuation claim.
- `docs/rounds/641_executable_no_code_training_runner_plan.md`, frozen spec, and progress ledgers: ten-gate plan to replace Round 640's compile-only runner placeholder with an executable, bounded, resumable platform-owned training and evaluation runtime while preserving explicit external-data authorization and honest evidence boundaries.
- `src/platform_owned_training_execution_authorization.py`, request template, CLI, package, Gate 1 harness, and evidence: exact Round 640/data/limit/device/consent binding, zero user code, fail-closed substitution and authority checks, and passing 16/16 checks without optimizer execution or checkpoint writes.
- `src/platform_owned_external_dataset_intake.py`, CLI, Gate 2 harness, and evidence: finite SI-unit causal-pair validation, four-role coverage, five-key isolation, blind-test target commitments, exact authorization/content binding, and passing 16/16 contract-probe checks without training or external-evidence claims.
- `src/platform_owned_role_split_streaming_sampler.py`, CLI, Gate 3 harness, and evidence: four exact partitions, whole-causal-group optimization units, authorized batch policy, deterministic epoch order, hash-bound exact resume, non-train exclusion, byte-stable replay, and passing 16/16 checks without training draws.
- `src/platform_owned_bounded_optimizer_step.py`, CLI, Gate 4 harness, and evidence: real 539,698-parameter seven-loss projected-gradient, clipping, warmup, AdamW mutation, exact sampler advance, explicit discarded-probe accounting, byte-stable replay, and passing 16/16 checks while authentic external steps and checkpoint writes remain zero.
- `src/platform_owned_post_step_checkpoint.py`, Gate 5 harness, and evidence: atomic SafeTensors model/AdamW plus JSON scheduler/sampler/RNG state, exact parent/sequence/lineage binding, uninterrupted-versus-resumed second-step equivalence, rollback/tamper refusal, byte-stable checkpoint replay, and passing 16/16 checks with authentic external counters at zero.
- `src/platform_owned_validation_selection.py`, CLI, Gate 6 harness, and evidence: arbitrary-group runtime loss correction, one-group validation/four-group optimization probes, validation-only frozen checkpoint selection, exact minimum-delta/patience/tie policy, blind-test exclusion, and passing 16/16 checks without authentic external evaluation.
- `src/platform_owned_postfreeze_evaluation.py`, CLI, Gate 7 harness, and evidence: ordered checkpoint freeze/calibration/prediction commitment/single-use target opening/final metrics lifecycle, exact role and target commitments, zero feedback/mutation, fail-closed reuse/substitution, and passing 16/16 contract-probe checks.
- `src/platform_owned_signed_model_export.py`, CLI, checkpoint/export packages, Gate 8 harness, and evidence: Ed25519-signed SafeTensors/JSON-only inference export bound to all seven evidence identities, optimizer/RNG/executable exclusion, mandatory nondeployable probe status, byte-stable replay, and passing 16/16 tamper/refusal checks.
- `src/independent_executable_runner_acceptance.py`, CLI, package, Gate 9 harness, and evidence: independent binding of eight upstream records, acceptance of all eleven runner requirements, refusal of all eight missing external-journey requirements, fail-closed verdict/status escalation, and passing 16/16 checks.
- `specs/round641_gate10_packaging_regression_contract.json`, `experiments/641_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with all 144 focused checks replayed, eleven installed Python files, eight installed CLIs, source/install functional parity, strict native build, exact Round 640 preservation, and 438/438 complete regression; Round 641 seals at 94.40% with authentic external execution and hardware evidence still absent.
- `docs/rounds/642_single_command_training_orchestration_plan.md`, frozen spec, and progress ledgers: post-seal audit and ten-gate plan to replace the still-absent named runner with one installed transactional command spanning authorization through signed export, while preserving authentic-evidence and physical-authority boundaries.
- `src/platform_owned_training_job_runner.py`, named runner CLI, self-contained example, preflight package, Gate 1 harness, and evidence: exact Round 641/lifecycle/resume/authority binding, actionable zero-execution default refusal, authorized readiness probe, atomic output, installed-tree bootstrap, and passing 16/16 path/lineage/authority/tamper checks.
- `src/platform_owned_transactional_orchestrator.py`, transaction package, Gate 2 harness, and evidence: the named command commits real authorization and intake through an atomic hash-chained journal, preserves blind targets, replays idempotently across relocation, and rejects semantic stage/chain/receipt/nested/input substitution in 16/16 checks.
- `src/platform_owned_multistep_training_loop.py`, runtime configuration install, loop package, Gate 3 harness, and evidence: exact accumulated whole-pair gradients, four-objective projection, clipping, scheduling, AdamW mutation, sampler and parameter chains, complete SafeTensors state, explicit probe/external-candidate accounting, and passing 16/16 deterministic/tamper checks.
- `src/platform_owned_job_checkpoint_resume.py`, recovery sidecars, orchestrated checkpoint package, Gate 4 harness, and evidence: per-step atomic model/AdamW/sampler/scheduler/RNG capture, parent chains, same-command resume, uninterrupted-versus-resumed exact equality, rollback/payload/lineage refusal, and passing 16/16 checks.
- `src/platform_owned_scheduled_validation.py`, validation tensors, immutable selected-model package, Gate 5 harness, and evidence: real seven-term evaluation at initialization and every periodic checkpoint over validation-only causal groups, frozen minimum-delta/patience selection, exact replay/resume history, no blind-target access, and passing 16/16 recomputation/tamper checks.
- `src/platform_owned_frozen_blind_evaluation.py`, selected-weight evaluation package, Gate 6 harness, and evidence: calibration-only radius freezing, target-hidden test inference, pre-opening prediction commitments, single-use commitment-verified target opening, final metrics, zero model feedback, and passing 16/16 recomputation/tamper checks.
- `src/platform_owned_orchestrated_signed_export.py`, inference-only export package, terminal status, Gate 7 harness, and evidence: exact selected weights, architecture/runtime/calibration/model-card payloads, twelve-stage lineage binding, verified development Ed25519 signature, training/executable-state exclusion, nondeployable status, and passing 16/16 replay/tamper checks.
- `src/platform_owned_fault_recovery_audit.py`, recoverable publication path, audit package, Gate 8 harness, and evidence: unchanged idempotent replay, controlled precommit/checkpoint failures, zero partial publication, exact resume, eight-event/ten-artifact/two-checkpoint receipts, and passing 16/16 recovery/tamper checks.
- `src/independent_round642_journey_acceptance.py`, clean installed workspace, acceptance package, Gate 9 harness, and evidence: fresh-prefix execution from three JSON inputs with zero user source or caller `PYTHONPATH`, independent manifest/event/signature/model/terminal/audit verification, thirteen accepted implementation requirements, seven explicitly open external requirements, and passing 16/16 checks.
- `src/body_conditioned_causal_episode_manifest.py`, fixture, CLI/package/harness/evidence: four complete paired-intervention groups, disjoint causal-group calibration/test roles, arm/mobile and contact/free-motion/obstacle coverage, horizons 1/4/8, 24 hidden target commitments, zero target disclosure, and passing 16/16 Gate 1 evidence.
- `src/body_conditioned_blind_trajectory_commitment.py`, prediction fixture, CLI/package/harness/evidence: development-signed complete state/event/epistemic/aleatoric trajectories for eight cases and horizons 1/4/8 under exact manifest/action/checkpoint lineage, zero target access or replacement authority, and passing 16/16 Gate 2 evidence.
- `src/body_conditioned_controlled_trajectory_opening.py`, target/request fixtures, CLI/package/harness/evidence: post-commitment development-evaluator opening of all 24 canonical trajectory targets against their real Gate 1 SHA-256 commitments, exact benchmark/prediction lineage, immutable prediction package, and passing 16/16 Gate 3 evidence.
- `src/body_conditioned_counterfactual_effect_metrics.py`, frozen policy, CLI/package/harness/evidence: independent signed first-minus-second effects for four causal pairs across horizons 1/4/8, weighted kinematic error, direction agreement, separate contact/constraint effect errors, immutable thresholds, and passing 16/16 Gate 4 evidence.
- `src/body_conditioned_long_horizon_metrics.py`, frozen policy, CLI/package/harness/evidence: independent horizon-resolved weighted state, contact-Brier, constraint-Brier, violation, drift-amplification, and discounted metrics over 24 case-horizon rows; passing aggregate cannot hide the preserved fixture drift failure; 16/16 Gate 5 implementation checks pass.
- `src/body_conditioned_uncertainty_calibration.py`, frozen policy, CLI/package/harness/evidence: total epistemic-plus-aleatoric radius coverage, reliability, and sharpness across nine horizon/regime strata plus horizon-selective risk, with honest H8-obstacle sharpness and H1 ordering failures and passing 16/16 Gate 6 implementation checks.
- `src/body_conditioned_physics_consistency_metrics.py`, SHA-256-bound SI fixture context, policy, CLI/package/harness/evidence: trapezoidal kinematic residuals, kinetic-energy/work balance, contact/constraint state-event agreement, and declared state limits over sixteen intervals and 24 points, with passing 16/16 Gate 7 checks and no calibrated-hardware claim.
- `src/body_conditioned_lifecycle_subgroup_verdict.py`, exact seven-evidence policy, CLI/package/harness/evidence: whole causal-group calibration/test isolation, complete role/embodiment/regime/horizon coverage, exact failure disclosure, six open requirements, fail-closed `request_model_revision`, and passing 16/16 Gate 8 checks.
- `src/body_conditioned_counterfactual_long_horizon_workflow.py`, one-file workflow, CLI/package/harness/evidence: ten embedded inputs, eight stage packages/evidence records, nine ordered offline operations, exact revision verdict and six-gap report, nested receipt validation, deterministic deep relocation, and passing 16/16 Gate 9 checks.
- `specs/round642_gate10_packaging_regression_contract.json`, `experiments/642_packaging_regression_seal_harness.py`, `data/round-642-packaging-regression-seal-evidence.json`, and JUnit transcript: frozen Gate 10 closure with 144/144 focused checks replayed, eleven installed Python files, one installed named CLI, three runtime configurations, source/install functional parity, strict Python/native builds, exact Round 641 preservation, and 447/447 complete regression; Round 642 seals at 94.40% while authentic external training, evaluation, hardware, deployment, and actuation evidence remain absent.
- `docs/rounds/643_external_campaign_handoff_plan.md`, frozen spec, template, readiness compiler/CLI, Gate 1 harness, evidence, and progress ledger: content-bound Round 642 seal, dataset bytes, campaign/evaluator independence, bounded compute, explicit consent, zero physical authority, blocked default, unverified-ready classification, fail-closed attacks, and passing 16/16 checks plus registered test #448 without training or evidence promotion.
- `src/external_dataset_semantic_qualification.py`, qualification template/CLI, Gate 2 harness, evidence, and installed entry point: live causal-dataset validation joined to content-addressed license and embodiment evidence, collection/legal provenance, SI/frame/time/action semantics, five-key role isolation, independent test custody, campaign owner/evaluator/execution binding, fail-closed lineage/support/path attacks, and passing 16/16 checks plus test #449 without execution or evidence promotion.
- `src/external_compute_execution_envelope.py`, compute template/CLI, Gate 3 harness, evidence, and installed entry point: qualification-bound owner/device/software/determinism/resource declaration with transparent model/training/activation/storage/wall-time estimates, insufficient-resource blocking, fail-closed substitution/authority attacks, and passing 16/16 checks plus test #450 without allocation, training, or compute verification claims.
- `src/external_blind_evaluation_reservation.py`, reservation/signature templates, CLI, Gate 4 harness, evidence, and installed entry point: arbitrary evaluator-owned Ed25519 verification, independent custody, complete embodiment/regime cases, commitment-only targets, one-opening policy, target/path redaction, fail-closed lineage/custody/disclosure/signature attacks, and passing 16/16 checks plus test #451 without target opening or external-evaluation claims.
- `src/external_signed_execution_authorization.py`, authorization/signature templates, CLI, Gate 5 harness, evidence, and installed entry point: campaign-owner Ed25519 verification over exact external-candidate job bytes, compute/blind lineage, owner/evaluator separation, expiration, bounded limits and permissions, target-access denial, zero physical authority, fail-closed substitution/escalation, and passing 16/16 checks plus test #452 without executing training.
- `src/external_run_checkpoint_intake.py`, run/signature templates, CLI, Gate 6 harness, evidence, and installed entry point: direct SafeTensors header/shape/offset/parameter verification, optimizer JSON and JSONL counter binding, authorization limits, checkpoint parent/sequence, owner Ed25519 verification, fail-closed step/lineage/payload/signature attacks, and passing 16/16 checks plus test #453; the complete fixture checkpoint remains explicitly unauthentic.
- `src/external_independent_evaluation_request.py`, request/signature templates, CLI, Gate 7 harness, evidence, and installed entry point: exact run/checkpoint/blind-case lineage, independent evaluator Ed25519 verification, frozen multi-horizon state/event/uncertainty predictions, metric families and thresholds, prediction-before-opening and no-post-opening-update policy, fail-closed threshold/policy/lineage/signature attacks, and passing 16/16 checks plus test #454; no predictions, target opening, metrics, or authentic evaluation are claimed.
- `src/external_simulator_hardware_evidence_request.py`, request/signature templates, CLI, Gate 8 harness, evidence, and installed entry point: Gate 7 lineage, separated campaign/evaluation/hardware/safety roles, frozen simulator and hardware evidence artifacts, learned-quality and safety preconditions, request-only authority, fail-closed role/evidence/timing/trial/precondition/authority/lineage/signature attacks, and passing 16/16 checks plus test #455; zero simulator runs and hardware trials are claimed.
- `src/external_zero_code_campaign_acceptance.py`, declarative workflow, CLI, Gate 9 harness, evidence, and installed entry point: exact Gates 1–8 evidence/receipt binding, nine ordered verification/handoff operations, both established canonical evidence encodings, zero user code/callbacks/execution, fail-closed order/identity/path/operation/callback/training/tamper attacks, and passing 16/16 checks plus test #456 without accepting authentic evidence or authority.
- `specs/round643_gate10_packaging_regression_contract.json`, `experiments/643_packaging_regression_seal_harness.py`, JUnit transcript, and `data/round-643-packaging-regression-seal-evidence.json`: frozen Gate 10 closure with nine harnesses replayed for 144/144 checks, byte-exact clean-install parity for nine modules, nine CLIs, and fourteen templates, source/install functional equivalence, strict Python/MSVC builds, exact Round 642 preservation, and 456/456 complete regression; Round 643 seals at 10/10 and 160/160 while authentic external training, evaluation, simulator/hardware, deployment, and actuation evidence remain absent.
- `docs/rounds/644_external_evidence_trust_attestation_plan.md`, frozen spec, trust-policy template/compiler/CLI, Gate 1 harness/evidence, and progress ledger: exact Round 643 seal binding, Ed25519-only four-role separation, two-distinct-owner root quorum, mandatory fresh revocation, external-anchor requirement, repository self-anchor and fixture-promotion prohibition, zero authority, fail-closed attacks, and passing 16/16 checks plus test #457 without external signatures or production trust activation.
- `src/external_campaign_owner_key_activation.py`, request/proof templates, CLI, Gate 2 harness/evidence, and installed entry point: exact Gate 1/policy lineage, campaign-role identity, Ed25519 proof of possession, fingerprint/time/nonce/two-root-quorum binding, fail-closed lineage/role/fingerprint/quorum/attestation/origin/authority/signature attacks, and passing 16/16 checks plus test #458 with 0/2 external-root attestations and no production activation.
- `src/external_evaluator_key_activation.py`, evaluator request/proof templates, CLI, Gate 3 harness/evidence, and installed entry point: Gate 2/campaign/policy lineage, mandatory campaign-evaluator owner independence, Ed25519 possession and fingerprint/time/nonce/quorum binding, zero target authority, fail-closed lineage/owner/role/fingerprint/quorum/authority/origin/signature attacks, and passing 16/16 checks plus test #459 with 0/2 root attestations and no production activation.
- `src/external_hardware_safety_key_activation.py`, dual-subject request/proof templates, CLI, Gate 4 harness/evidence, and installed entry point: exact Gate 3/evaluator/campaign/policy lineage, pairwise separation of campaign/evaluator/hardware/safety owners, two independent Ed25519 possession proofs, fingerprint/time/nonce/quorum binding, zero hardware and safety authority, fail-closed lineage/owner/role/fingerprint/quorum/authority/origin/signature attacks, and passing 16/16 checks plus test #460 with 0/2 root attestations and no production activation.
- `src/remote_execution_environment_attestation.py`, measurement policy/attestation/signature templates, CLI, Gate 5 harness/evidence, and installed entry point: Gate 4 lineage, exact workload/image/runtime measurement binding, confidential isolation, deny-by-default networking, challenge nonce, bounded freshness, Ed25519 fixture-signature verification, explicit separation of signature validity from hardware-rooted quote and production trust, fail-closed substitution/replay/staleness/network/quote/signature attacks, and passing 16/16 checks plus test #461 without authentic execution or authority.
- `src/anti_fixture_provenance_witness_chain.py`, content-addressed witness-chain template, CLI, Gate 6 harness/evidence, and installed entry point: exact Gate 5 lineage, artifact digest/size/media identity, capture-to-custody hash continuity, strictly increasing chronology, two independently owned Ed25519 witness proofs, immutable fixture-origin labeling, zero external-root attestations and promotion authority, fail-closed lineage/artifact/link/owner/origin/time/authority/signature attacks, and passing 16/16 checks plus test #462 without authentic evidence or production trust.
- `src/trusted_external_training_run_intake.py`, signed run-manifest/signature templates, direct checkpoint/optimizer/metrics payload intake, CLI, Gate 7 harness/evidence, and installed entry point: Gate 6 provenance/environment/campaign lineage, recomputed byte sizes and SHA-256 identities, shared run/step/sample/checkpoint counters, finite improving loss sequence, exact campaign-owner Ed25519 manifest signature, zero external-root attestations, explicit fixture-versus-trusted-run separation, fail-closed lineage/counter/payload/owner/root/origin/authority/signature attacks, and passing 16/16 checks plus test #463 without authentic training acceptance.
- `src/trusted_eval_sim_hardware_evidence_intake.py`, three-track bundle/proof templates, direct evaluation/simulation/hardware payload intake, CLI, Gate 8 harness/evidence, and installed entry point: Gate 7/run lineage, recomputed hashes/sizes, exact fixture metrics and verdicts, evaluator signature, hardware-operator simulation/hardware signatures, independent safety hardware countersignature, strict role ownership, zero external-root attestations, explicit synthetic-versus-authentic counts, fail-closed lineage/payload/role/countersignature/owner/root/origin/signature attacks, and passing 16/16 checks plus test #464 without safety or deployment approval.
- `src/zero_code_trusted_evidence_journey.py`, declarative eight-operation workflow, single-command CLI, Gate 9 harness/evidence, and installed entry point: ordered Gates 1–8 schema/identity/content verification beneath a confined evidence root, zero user code/callbacks/network, deterministic relocation-safe receipt, explicit fixture-chain result and zero authentic counters, fail-closed order/identity/path/code/callback/network/promotion/authority attacks, and passing 16/16 checks plus test #465 without production trust or deployment authority.
- `specs/round644_gate10_packaging_regression_contract.json`, `experiments/644_packaging_regression_seal_harness.py`, complete JUnit transcript, and `data/round-644-packaging-regression-seal-evidence.json`: frozen Gate 10 closure with nine harnesses replayed for 144/144 checks, byte-exact clean-install parity for nine modules, nine CLIs, and sixteen templates, source/install functional equivalence, strict Python/MSVC builds, exact Round 643 preservation, and 465/465 complete regression; Round 644 seals at 10/10 and 160/160 while production trust and authentic training/evaluation/simulation/hardware/deployment evidence remain absent.
- `docs/rounds/645_deformable_closed_chain_physical_reasoning_plan.md`, frozen spec, `src/deformable_physical_state_contract.py`, tetrahedral-state example, CLI, Gate 1 harness/evidence, and progress ledger: explicit SI state/material semantics, positive nondegenerate reference orientation, density-volume/lumped-mass equality, admissible isotropic Young/Poisson inputs, derived Lamé and bulk moduli, boundary/load validation, zero authority, fail-closed malformed/inverted/nonfinite cases, and passing 16/16 checks plus test #466 without deformation dynamics, calibration, training, or hardware claims.
- Round 645 Gate 2 objective tetrahedral deformation module, CLI, harness, and evidence: `F = Ds Dm^-1`, positive determinant, right Cauchy-Green and Green-Lagrange strain, proper polar decomposition, translation/rotation objectivity, analytical stretch verification, fail-closed inversion and evidence substitution, 16/16 checks, and registered test #467 without constitutive stress, force, dynamics, training, or hardware claims.
- Round 645 Gate 3 hyperelastic energy/stress module, CLI, harness, and evidence: compressible isotropic Neo-Hookean energy, first/second Piola-Kirchhoff and Cauchy stresses, exact rest response, nine-component finite-difference energy-gradient verification, objective stress transformations, stress-measure identities, fail-closed lineage/inversion/authority cases, 16/16 checks, and registered test #468 without internal-force, tangent, dynamics, calibration, training, or hardware claims.
- Round 645 Gate 4 tetrahedral force/tangent module, CLI, harness, and evidence: reference shape gradients, balanced nodal potential gradient/restoring force, analytical `12 x 12` consistent Neo-Hookean tangent, all-component energy/force finite differences, virtual work, symmetry, six rest rigid modes, force/moment balance, fail-closed lineage/inversion/authority cases, 16/16 checks, and registered test #469 without time integration, mesh-scale dynamics, calibration, training, or hardware claims.
- Round 645 Gate 5 implicit deformable integration module, CLI, harness, and evidence: constrained backward Euler as incremental-potential minimization, exact Gate 4 gradient/tangent, Newton/Armijo convergence, fixed-node and positive-orientation enforcement, residual and energy certificates, exact rest and free rigid-translation behavior, time-step refinement, fail-closed invalid-step/nonconvergence/lineage/state cases, 16/16 checks, and registered test #470 as repository-fixture simulation without calibrated physical dynamics, training, hardware, or deployment claims.
- Round 645 Gate 6 contact-plane fixture, deformable contact/friction module, CLI, harness, and evidence: Gate 5 predictor coupling, position-level unilateral impulse, exact nonpenetration and normal complementarity, maximum-dissipation Coulomb sliding/sticking/frictionless regimes, impulse-momentum and position/velocity consistency, kinetic dissipation, proper-rotation covariance, Gate 4 corrected-state revalidation, fail-closed lineage/contract/penetration/authority cases, 16/16 checks, and registered test #471 at analytical point-node/fixed-plane scope without calibrated surface contact, physical dynamics, training, hardware, or deployment claims.
- Round 645 Gate 7 closed-chain state fixture, holonomic constraint/Jacobian module, CLI, harness, and evidence: dimensioned two-branch planar four-bar closure, exact `2 x 4` Jacobian, rank/conditioning, orthonormal nullspace and orthogonal projector, compatible/projected velocity, reaction virtual work, all-entry finite differences, translation/rotation covariance, fail-closed open/singular/unit/nonfinite/lineage/authority cases, 16/16 checks, and registered test #472 without a coupled constraint-force solve, calibrated inertias, physical dynamics, training, hardware, or deployment claims.
- Round 645 Gate 8 coupled-uncertainty fixture, mass-metric KKT module, CLI, harness, and evidence: joint deformable/closed-chain velocity projection under two loop and two attachment constraints, exhaustive 32-corner node-mass/joint-inertia intervals, constraint and stationarity residuals, Schur conditioning, energy nonincrease, zero admissible constraint power, attachment action/reaction, preservation of uncoupled/fixed components, rotation covariance, fail-closed lineage/interval/attachment/authority cases, 16/16 checks, and registered test #473 without learned uncertainty, monolithic inequality contact, calibrated physical dynamics, training, hardware, or deployment claims.
- Round 645 Gate 9 unified provider request, module, single CLI, harness, and evidence: exact Gate 1–8 evidence and four-input binding, built-in nonvisual physical-transition provider contract, coupled deformable and compatible closed-chain velocity outputs, 32-scenario constraint certificate, installed request execution with source-identical receipt, zero user code/callback/network/image/video operations, fail-closed path/provider/evidence/user-code/authority cases, 16/16 checks, and registered test #474 without trained-model, external-provider, physical-dynamics, hardware-safety, or deployment claims.
- `specs/round645_gate10_packaging_regression_contract.json`, `experiments/645_packaging_regression_seal_harness.py`, complete 474-test JUnit transcript, and `data/round-645-packaging-regression-seal-evidence.json`: frozen Gate 10 closure with nine harnesses replayed for 144/144 checks, byte-exact clean-install parity for nine modules, nine CLIs, and five templates, source/install functional equivalence, strict Python/MSVC builds, exact Round 644 seal preservation, installed zero-code journey execution, and 474/474 complete regression; Round 645 seals at 10/10 and 160/160 while authentic training/evaluation/simulation/hardware/safety/deployment evidence remains absent.
- Round 646 frozen plan/spec/progress plus conforming-mesh fixture, compiler, CLI, harness, and evidence: five SI nodes, two positive tetrahedra, coherent manifold shared face, connected adjacency, material-region validation, exact density-volume global lumped-mass assembly, fail-closed topology/material/mass/authority attacks, 16/16 checks, and registered test #475. Gate 1 is repository-fixture topology/state evidence only; global dynamics, calibration, training, hardware, safety, and deployment remain unclaimed.
- Round 646 Gate 2 assembly request, mesh-native global assembler, CLI, harness, and evidence: canonical 15-DOF scatter, exact 300 kg lumped/consistent mass with partition-of-unity row sums, summed Neo-Hookean energy and balanced internal force/moment, analytical symmetric `15 x 15` tangent, translation null modes, exact local/global scatter, complete finite-difference verification, fail-closed lineage/inversion/authority/contract attacks, 16/16 checks, and registered test #476 without integration, calibrated dynamics, training, hardware, safety, or deployment claims.
- Round 646 Gate 3 interface compiler, CLI, harness, and evidence: exact shared-face nodal/barycentric continuity, uniform affine deformation/Jacobian/stress/energy, opposite internal nominal-traction cancellation, analytical boundary-traction weak equilibrium against the assembled gradient, current-configuration force/moment balance, affine reconstruction, proper-rotation covariance, fail-closed lineage/non-affine/inversion/authority attacks, 16/16 checks, and registered test #477 without arbitrary-mesh convergence, dynamics, calibration, training, hardware, safety, or deployment claims.
- Round 646 Gate 4 rest request, sparse global operator compiler, CLI, harness, and evidence: deterministic sorted CSR stiffness/lumped/consistent mass, exact dense reconstruction and matvec parity, topology-correct noncoupling, zero rest force, symmetric rank-9/nullity-6 stiffness, six rigid modes, positive deformation and consistent-mass spectra, exact node-permutation covariance, fail-closed lineage/non-rest/contract/authority attacks, 16/16 checks, and registered test #478 without sparse-solver scaling, dynamics, contact inequalities, calibration, training, hardware, safety, or deployment claims.
- Round 646 Gate 5 monolithic constraint request, complete active-set KKT solver, CLI, harness, and evidence: simultaneous fixed/attachment equalities and unilateral normal contacts, exhaustive four-set enumeration, unique primal/dual-feasible active set, exact complementarity/stationarity/momentum–impulse balance, energy nonincrease, rotation/node-permutation covariance, fail-closed lineage/time/authority/infeasibility attacks, 16/16 checks, and registered test #479 without frictional surface quadrature, large-contact scaling, calibrated geometry, physical execution, training, hardware safety, or deployment authority.
- Round 646 Gate 6 boundary-face request, degree-two triangular friction-quadrature compiler, CLI, harness, and evidence: oriented exterior face and zero-gap validation, exact constant/linear/quadratic surface integration, Coulomb maximum-dissipation sliding plus zero-slip/frictionless regimes, conservative shape-function nodal transfer, resultant/moment/work/rotation certificates, fail-closed interior-face/pressure/friction/lineage/authority attacks, 16/16 checks, and registered test #480 with declared rather than solved/calibrated pressure and no physical execution, training, hardware safety, or deployment claim.
- Round 646 Gate 7 folded self-contact query, vertex–face closest-point/topology compiler, CLI, harness, and evidence: complete 30-pair boundary enumeration, positive current orientation, three raw proximity witnesses, exact incident and one-ring exclusion, zero duplicates, barycentric reconstruction, traversal invariance, rotation-distance covariance, fail-closed lineage/inversion/threshold/policy/authority attacks, 16/16 checks, and registered test #481. The accepted count is explicitly zero because every nonincident pair in the two-element mesh is one-ring adjacent; nonlocal self-collision response, CCD, calibrated thickness, training, hardware safety, and deployment remain unclaimed.
- Round 646 Gate 8 uncertainty/refinement request, constrained modal and implicit-midpoint compiler, CLI, harness, and evidence: six-mode removal, positive reduced mass/stiffness, exhaustive four mass/stiffness corners, sixteen refinement runs and 240 steps, exact-modal error, quadratic-energy conservation, time reversibility, observed second-order convergence, nominal corner containment, frequency monotonicity, zero constraint drift, fail-closed lineage/interval/refinement/constraint/authority attacks, 16/16 checks, and registered test #482. Uniform declared parameter scaling is not learned/calibrated uncertainty, nonlinear or empirical mesh convergence, real-time performance, training, hardware safety, or deployment evidence.
- Round 646 Gate 9 unified request, built-in nonvisual mesh-transition provider, single CLI, harness, and evidence: exact Gates 1–8 schema/identity/self-hash binding, confined canonical input loading, recomputed monolithic constraint/surface friction/self-contact/uncertainty stages, one structured five-node next-state receipt, deterministic relocation, zero user code/callback/network/image/video operations, fail-closed traversal/provider/evidence/user-code/authority attacks, 16/16 checks, and registered test #483 without learned weights, calibrated real-world dynamics, physical execution, hardware safety, or deployment claims.
- `specs/round646_gate10_packaging_regression_contract.json`, `experiments/646_packaging_regression_seal_harness.py`, complete 483-test JUnit transcript, and `data/round-646-packaging-regression-seal-evidence.json`: frozen Gate 10 closure with nine harnesses replayed for 144/144 checks, byte-exact clean-install parity for nine modules, nine CLIs, and eight templates, source/install functional equivalence, strict Python/MSVC builds, exact Round 645 preservation, installed unified mesh-transition execution, and 483/483 complete regression; Round 646 seals at 10/10 and 160/160 while authentic training/evaluation/simulation/hardware/safety/deployment evidence remains absent.
- Round 647 frozen plan/spec/progress plus connected tetrahedral-chain fixture, compiler, CLI, harness, and Gate 1 evidence: seven dimensioned nodes, four positive tetrahedra, three coherently oriented shared faces, ten boundary faces, exact density-volume lumped mass, connected/manifold validation, and one required `n0`/terminal-face pair with all graph distances equal two beyond a one-ring exclusion; orientation/nonmanifold/local-pair/predecessor/authority attacks fail closed, 16/16 checks and registered test #484 pass without proximity, CCD, contact response, training, hardware, safety, or deployment claims.
- Round 647 Gate 2 folded query, robust vertex–triangle closest-point compiler, CLI, harness, and evidence: positive current orientation for all four elements, complete topology-admissible boundary-pair enumeration, one interior `n0`/terminal-face candidate at `0.02513603 m`, positive partition-of-unity barycentrics, near-machine reconstruction, all seven Voronoi feature regions, proper-rigid-motion covariance, deterministic relocation, fail-closed inversion/degeneracy/threshold/pair/nonfinite/lineage/authority attacks, 16/16 checks, and registered test #485 without CCD, response, coupled dynamics, training, hardware, safety, or deployment claims.
- Round 647 Gate 3 swept query, affine rigid-face CCD compiler, CLI, harness, and evidence: persistent interior barycentrics, affine monotone distance, earliest `0.03 m` thickness crossing at `0.0090272059936781 s`, a `2.00e-14 s` sign-changing bracket, no-earlier-event proof, positive swept element volumes, near-miss and receding controls, proper-rigid-motion covariance, deterministic relocation, fail-closed nonrigid/inversion/time/pair/lineage/authority attacks, 16/16 checks, and registered test #486 without contact response, general nonlinear/feature-changing CCD, training, hardware, safety, or deployment claims.
- Round 647 Gate 4 impact-velocity query, geometry-derived right-handed contact-frame/two-sided Jacobian compiler, CLI, harness, and evidence: exact Gate 3 sweep replay, `3×21` Jacobian with 36 active vertex/three-face-node entries, negative barycentric face blocks, normal/tangential velocity `[-5.0,1.2,-0.7] m/s`, direct/matrix agreement, finite-difference gap-rate agreement, transposed-impulse balance, exact virtual-power duality, proper-rotation covariance, deterministic relocation, fail-closed velocity/expected/sweep/lineage/authority attacks, 16/16 checks, and registered test #487 without response solving, coupled dynamics, training, hardware, safety, or deployment claims.
- Round 647 Gate 5 monolithic Coulomb query, equality/contact mass-metric solver, CLI, harness, and evidence: six terminal-face translational equalities coupled to one unilateral normal and a circular tangential impulse, deterministic sticking-versus-sliding selection, exact cone saturation at `mu=0.2`, zero normal post-speed, complementarity/stationarity/equality certificates, maximum dissipation, negative friction work, kinetic-energy nonincrease, linear-momentum conservation, a `mu=0.3` sticking control, dense angular-oracle agreement, deterministic relocation, fail-closed friction/equality/regime/lineage/authority attacks, 16/16 checks, and registered test #488 without internal-force time integration, trained dynamics, hardware, safety, or deployment claims.
- Round 647 Gate 6 transition query, exact four-element Neo-Hookean assembly and consistent-tangent backward-Euler/contact KKT compiler, CLI, harness, and evidence: nonzero elastic energy/force, positive implicit metric, six equality rows plus circular Coulomb contact in the same solve, material change relative to impulse-only response, zero next gap, positive next element volumes, equality/stationarity/complementarity/cone certificates, mechanical-energy loss, momentum conservation, half-stiffness scaling, deterministic relocation, fail-closed time/material/regime/lineage/authority attacks, 16/16 checks, and registered test #489 without general nonlinear multi-step convergence, trained dynamics, hardware, safety, or deployment claims.
- Round 647 Gate 7 frozen refinement query, solver convergence/conservation compiler, CLI, harness, and evidence: four exact transition replays at successively halved time steps, strictly decreasing velocity and contact-impulse limit errors, minimum observed first-order rate `1.00000088`, stable sliding regime, complementarity/cone/KKT/search bounds, negative frictional and mechanical work, momentum conservation, closed contact, positive orientation, deterministic relocation, and fail-closed schedule/order/threshold/regime/lineage/authority attacks pass 16/16 in registered test #490; this remains one analytical fixture without calibrated uncertainty, general nonlinear convergence, training, hardware, safety, or deployment claims.
- Round 647 Gate 8 uncertainty query, geometry/friction/time-step refinement compiler, CLI, harness, and evidence: signed `±0.001 m` face offsets recompute a `[0.00882721,0.00922721] s` earliest-event interval with affine prediction and sign-changing brackets; friction extrema `[0.18,0.22]` independently retain sliding, negative work, KKT/complementarity/cone/search/momentum bounds, and monotone tangential impulse; four coupled time steps retain first-order convergence, energy loss, positive orientation, and closed contact; deterministic relocation and fail-closed geometry/friction/schedule/order/threshold/regime/lineage/authority attacks pass 16/16 in registered test #491 without sensor-derived distributions, calibration, joint probabilistic uncertainty, training, hardware, safety, or deployment claims.
- Round 647 Gate 9 unified request, built-in nonvisual self-contact provider, single CLI, harness, and evidence: exact Gates 1–8 schema/identity/self-hash binding, confined canonical loading of eight structured inputs, recomputation and sealed-receipt parity for closest-point, swept collision, contact Jacobian, Coulomb impulse, coupled implicit transition, convergence audit, and uncertainty refinement, one structured seven-node next-state output with collision/contact/convergence/uncertainty certificates, deterministic source and relocated-CLI parity, zero user-code/callback/network/image/video operations, and fail-closed traversal/provider/evidence/user-code/authority attacks pass 16/16 in registered test #492 without learned weights, calibration, performance scaling, hardware control, safety, or deployment claims.
- `specs/round647_gate10_packaging_regression_contract.json`, `experiments/647_packaging_regression_seal_harness.py`, complete 492-test JUnit transcript, and `data/round-647-packaging-regression-seal-evidence.json`: frozen Gate 10 closure with nine harnesses replayed for 144/144 checks, byte-exact clean-install parity for nine modules, nine CLIs, and nine templates, source/install functional equivalence, strict Python/MSVC builds, exact Round 646 preservation, installed unified nonlocal self-contact execution, and 492/492 complete regression; Round 647 seals at 10/10 and 160/160 while authentic training/evaluation/simulation/hardware/safety/deployment evidence remains absent.
- Round 648 frozen plan/spec/progress plus two-contact scenario, compiler, CLI, harness, and Gate 1 evidence: the sealed seven-node/four-tetrahedron body simultaneously approaches a topology-admissible nonlocal self-contact at `5 m/s` and a distinct moving-plane contact at `12 m/s`; both endpoint meshes remain positive, the two manifolds share one body without duplicating a vertex, order/tie semantics are frozen, mesh/topology/distinctness/lineage/authority/nonfinite/order attacks fail closed, and 16/16 checks pass in registered test #493 without event-time, stacked-Jacobian, coupled-response, training, hardware, safety, or deployment claims.
- Round 648 Gate 2 event query, affine two-event certificate compiler, CLI, harness, and evidence: sign-changing brackets certify the moving-plane event at `0.0083333333 s` and nonlocal self-contact at `0.0090272060 s`, strict order separation `0.000693873 s` exceeds the frozen margin/tolerance, and a derived exact-time counterfactual with reversed input verifies lexicographic tie resolution; threshold/margin/tolerance/order/tie/policy/lineage/authority attacks fail closed, 16/16 checks pass in registered test #494, and no contact response, training, hardware, safety, or deployment claim follows.
- Round 648 Gate 3 stacked-contact query, frame/Jacobian compiler, CLI, harness, and evidence: both constraints are evaluated at the exact-tie probe; their right-handed frames form a rank-six `6 x 21` body-relative Jacobian with moving-plane velocity subtraction, 39 nonzeros, exact virtual-power duality, and proper-rotation covariance to `2.22e-16 m/s`; malformed mode/state/frame/impulse/rank/lineage/authority attacks fail closed, 16/16 checks and registered tests #493–495 pass 3/3, without a Delassus/contact-response solve, dynamics advance, training, hardware, safety, or deployment claim.
- Round 648 Gate 4 coupled-Delassus query, implicit effective-metric compiler, CLI, harness, and evidence: consistent reference mass plus a declared graph-elastic tangent produces a positive `21 x 21` metric and symmetric positive `6 x 6` contact operator; the reciprocal off-diagonal block norm is `5.20537e-4 kg^-1` and changes both contacts' frozen probe response by `0.00109601 m/s` in total, with exact metric/contact duality; metric/step/stiffness/threshold/impulse/lineage/authority attacks fail closed, 16/16 checks and registered tests #493–496 pass 4/4, without solving unilateral/Coulomb response, advancing dynamics, training, hardware, safety, or deployment.
- Round 648 Gate 5 monolithic two-contact query, joint active-set solver, CLI, harness, and evidence: six fixed-node equalities, two unilateral normals, and two circular Coulomb laws are solved together; two of four joint regimes are feasible and the minimum selects environment sticking/self sliding, with positive normal impulses, closed post-normal speeds, `1.11e-12 N m` complementarity residual, zero cone residual, `-151.19 J` friction work, and no sequential overwrite; contract/equality/friction/regime/resolution/lineage/authority attacks fail closed, 16/16 checks and registered tests #493–497 pass 5/5, without an event-driven elastic transition, lifecycle audit, training, hardware, safety, or deployment.
- Round 648 Gate 6 event-driven transition query, nonlinear implicit-elastic compiler, CLI, harness, and evidence: the exact-tie event applies Gate 5 impulses once, then 128 backward-Euler substeps refresh self-contact geometry while enforcing six supports, environmental sticking, and self normal persistence; final plane gap is `1.24e-14 m`, self drift is `-2.72e-5 m`, minimum volume is `0.01861 m³`, and energy remains `24742.44 J` below the moving-plane work bound; refinement/manifold/threshold/lineage/authority attacks fail closed, 16/16 checks and registered tests #493–498 pass 6/6, without lifecycle/no-Zeno, uncertainty, training, hardware, safety, or deployment evidence.
- Round 648 Gate 7 lifecycle query, hybrid-state compiler, CLI, harness, and evidence: pre-event affine gaps, simultaneous creation, Gate 6 persistence, hysteresis-band samples, and separating release controls yield exactly two transitions per contact, `0.001472794 s` dwell/minimum distinct separation, coalesced ties, an empty final active set, and no Zeno sequence; policy/threshold/trace/missing-release/lineage/authority attacks fail closed, 16/16 checks and registered tests #493–499 pass 7/7, while release remains a declared repository control rather than physical simulation and uncertainty/training/hardware/safety/deployment remain absent.
- Round 648 Gate 8 uncertainty/refinement query, coupled corner/refinement compiler, CLI, harness, and evidence: four friction corners preserve environment-stick/self-slide, positive normals, and negative friction work across a `40 microsecond` event-time interval; 32/64/128/256 nonlinear substeps reduce self-gap drift from `112.4` to `13.5 micrometers` with minimum observed order `1.00835`; interval/friction/schedule/resolution/convergence/lineage/authority attacks fail closed, 16/16 checks and registered tests #493–500 pass 8/8, without learned/calibrated uncertainty, broad convergence, training, hardware, safety, or deployment.
- Round 648 Gate 9 unified request, built-in zero-code nonvisual multicontact provider, CLI, harness, and evidence: the predecessor plus eight Gate 1–8 identities and nine confined structured inputs replay into one seven-node next state with event/contact/lifecycle/uncertainty certificates; deterministic source and relocated CLI receipts match, zero code/callback/network/image/video operations occur, and traversal/provider/code/callback/network/authority/evidence attacks fail closed in 16/16 checks, with registered test #501, without learned weights, calibration, hardware, safety, or deployment authority.
- `specs/round648_gate10_packaging_regression_contract.json`, `experiments/648_packaging_regression_seal_harness.py`, complete JUnit transcript, and `data/round-648-packaging-regression-seal-evidence.json`: frozen Gate 10 closure with all nine harnesses replayed for 144/144 checks, byte-exact clean-install parity for nine modules, nine CLIs, and ten templates, source/install functional equivalence, strict Python/native builds, exact Round 647 preservation, installed zero-code journey execution, and 501/501 complete regression; Round 648 seals at 10/10 and 160/160 without training, hardware, safety, deployment, or execution-authority promotion.
- Round 649 frozen plan/spec/progress plus multi-body scene, compiler, CLI, harness, and Gate 1 evidence: one deformable tetrahedral body, one inertial rigid sphere, and one moving environment retain stable identities in a connected two-edge typed contact graph; positive inertia/orientation and two signed-gap crossings are verified, while identity/inertia/topology/lineage/authority/nonfinite/dimensional attacks fail closed in 16/16 checks and registered test #502 without event-time, collision-response, dynamics, training, hardware, safety, or deployment claims.
- Round 649 Gate 2 candidate query, broad-/narrow-phase compiler, CLI, harness, and evidence: conservative swept-sphere AABB plus moving-plane gap interval retain exactly both declared graph edges with zero fixture false negatives; exact sphere–triangle interior witnesses and sphere–plane distances certify both endpoint sign changes, while candidate/algorithm/authority/lineage/crossing/tolerance attacks fail closed in 16/16 checks and registered tests #502–503 without event timing, continuous collision proof, response, integration, training, hardware, safety, or deployment claims.
- Round 649 Gate 3 event query, continuous affine-root compiler, CLI, harness, and evidence: feature-persistent roots at `0.00561137 s` and `0.008 s` have sub-`2e-12 s` sign-changing brackets and certified strict ceiling-first order; a derived exact-time control with reversed inputs validates lexicographic ties, while order/margin/authority/lineage/crossing/tolerance attacks fail closed in 16/16 checks and registered tests #502–504 without contact response, integration, training, hardware, safety, or deployment claims.
- Round 649 Gate 4 Jacobian query, geometry-anchored frame/operator compiler, CLI, harness, and evidence: a rank-six `6 x 27` operator joins 21 deformable coordinates to rigid translation/rotation, includes face-node and angular surface terms plus moving-plane bias, and satisfies direct kinematics, affine virtual power, and proper-rotation covariance within `2.85e-14`; order/rotation/authority/lineage attacks fail closed in 16/16 checks and registered tests #502–505 without effective-mass, response, integration, training, hardware, safety, or deployment claims.
- Round 649 Gate 5 effective-metric query, coupled Delassus compiler, CLI, harness, and evidence: deformable mass/elastic graph tangent plus rigid mass/inertia form a positive 27-coordinate metric and positive `6 x 6` contact operator; a `1.17896 kg^-1` cross block, `1.34621 m/s` response delta, `3.22749 kg^-1` angular-inertia contribution, and exact quadratic duality certify genuine coupling, while step/threshold/authority/lineage attacks fail closed in 16/16 checks and tests #502–506 without response, integration, training, hardware, safety, or deployment claims.
- Round 649 Gate 6 response query, joint active-set/angle-stationarity compiler, CLI, harness, and evidence: the preregistered mixed regime is falsified and both contacts select sliding; positive normal impulses, closed post-normal speeds, `4.43e-12 N m` complementarity, `1.42e-14 N s` cone residual, near-machine maximum-dissipation alignment, `-5819.48 J` friction work, and nonzero deformable/rigid-linear/angular response pass 16/16 checks and tests #502–507 without sequential overwrite, time integration, training, hardware, safety, or deployment claims.
- Round 649 Gate 7 transition query, impulse-once implicit compiler, CLI, harness, and evidence: the exact-tie impulse is applied once, two backward-Euler graph-elastic substeps and rigid exponential-map rotation reach the horizon, ceiling gap remains `8.33e-17 m`, inter-body contact releases by `38.4 micrometers`, all elements remain positive, and orientation/momentum/energy certificates pass 16/16 checks and tests #502–508 without broad lifecycle, uncertainty, training, hardware, safety, or deployment claims.
- Round 649 Gate 8 lifecycle query, stable-identity/hysteresis compiler, CLI, harness, and evidence: both contacts create in one coalesced event, ceiling contact persists, inter-body contact releases after `0.002 s`, stable body/contact endpoints, exact one/two transition counts, `0.002 s` dwell/distinct-event separation, terminal sets, and a finite no-Zeno bound pass 16/16 checks and tests #502–509 without general hybrid completeness, uncertainty, training, hardware, safety, or deployment claims.
- Round 649 Gate 9 unified request, zero-code provider, CLI, harness, and evidence: bounded radius uncertainty preserves strict event order, four mass/inertia corners retain positive coupled contact operators, four refinement levels strictly reduce exact-flow error with minimum observed order `1.05649`, and one structured request returns terminal state plus nested receipts; relocation and tamper controls pass 16/16 checks and tests #502–510 without user code, network, visuals, training, hardware, deployment, or actuation authority.
- `specs/round649_gate10_packaging_regression_contract.json`, `experiments/649_packaging_regression_seal_harness.py`, seal evidence, and JUnit transcript: frozen Gate 10 closure with 144/144 focused checks replayed, nine installed Python modules, nine installed CLIs, nine installed templates, installed zero-code execution, source/install parity, strict builds, exact Round 648 preservation, and 510/510 complete regression; Round 649 seals at 94.40% overall completion with authentic training, external evaluation, simulator, hardware, safety, deployment, and actuation evidence still absent.
- Round 650 frozen plan/spec/progress plus dimensioned actuator action, sparse injection compiler, CLI, harness, and Gate 1 evidence: stable rigid body-wrench and deformable nodal-force identities map 15 bounded commands into 27 generalized coordinates through a rank-15 operator; force/torque presence, limit compliance, proper-frame handling, and `8.88e-16 W` virtual-power duality pass 16/16 checks and registered test #511 without applying dynamics, training, hardware, deployment, or physical authority.
- Round 650 Gate 2 matched-action event query, continuous geometry/root compiler, CLI, harness, and evidence: reverse/hold/forward branches apply dimensioned acceleration from one shared state, retain both contact candidates, recover exact Round 649 timing at hold, and produce monotonic `1.8474/5.91207 µs` ceiling/inter-body timing spans while preserving at least `0.00238475 s` strict order; 16/16 checks and tests #511–512 pass without contact response, complete transition, training, hardware, deployment, or actuation authority.
- Round 650 Gate 3 frozen query: a two-event hybrid composition requires environment impact first, persistent ceiling constraint enforcement, then a monolithic environment-plus-inter-body circular-Coulomb solve and constrained implicit continuation under piecewise-constant action; this explicitly forbids silently substituting Round 649's simultaneous-impact fixture for the action-conditioned event schedule.
- Round 650 Gate 3 hybrid transition compiler, CLI, harness, and evidence: all three branches solve ceiling impact, re-detect inter-body arrival `0.674755–0.682514 ms` earlier after response, select ceiling sticking then coupled environment-slide/inter-body-stick, retain cross-contact norm above `1.17896`, and return distinct complete nonpenetrating positive-volume unit-orientation states; disclosed pre-projection drift stays below `0.3 mm`, and 16/16 checks plus tests #511–513 pass without physical execution, training, hardware, deployment, or actuation authority.
- Round 650 Gate 4 matched-action attribution query, compiler, CLI, harness, and evidence: exact reverse/hold/forward interventions decompose eight outcome channels into odd action and even nonlinear terms with `2.84e-14` closure residual; effects include `0.199655 mm` rigid position, `0.451010 rad/s` angular velocity, `3.27595 µm` deformable position, `0.923702 µs` event timing, and `0.0313344 N s` coupled impulse, with `0.127518 mm` contact-mediated rigid displacement; 16/16 checks and tests #511–514 pass under a one-fixture causal scope.
- Round 650 Gate 5 dimensioned goal/cost/constraint query, evaluator, CLI, harness, and evidence: seven explicit normalized cost terms and eight hard physical constraints evaluate all three complete causal branches; all remain feasible, errors improve monotonically, and advisory costs rank forward `0.712932`, hold `0.935572`, reverse `1.440842`; 16/16 checks and tests #511–515 pass without selecting or authorizing an action.
- `docs/rounds/631_body_conditioned_physics_reasoning_core_progress.md`: sealed evidence, strict non-training boundary, and 92.70% score update.
- `docs/rounds/652_multistep_physical_belief_rollout_plan.md`, Round 652 Gate 1–9
  contracts/modules/CLIs/harnesses/evidence, and
  `data/round-652-multistep-physical-belief-rollout-progress.json`: sealed bounded
  depth-3 physical-belief tree with 40 nodes, 27 complete policies, per-node physical
  reconstruction, 1,152 declared uncertainty-corner transitions, explicit physical
  and ancestry pruning, 13 matched causal triplets, 704 robust policy/corner
  evaluations, strict abstention, and dynamic zero-code recomputation; 144/144
  scientific checks pass without continuous interval-containment, training,
  hardware, safety, deployment, or physical-authority claims.
- `specs/round652_gate10_packaging_regression_contract.json`,
  `experiments/652_packaging_regression_seal_harness.py`, complete 539-test JUnit
  transcript, and `data/round-652-packaging-regression-seal-evidence.json`: nine
  modules, nine CLIs, and nine templates have byte-exact clean-install parity; all
  scientific harnesses replay, predecessor seals remain immutable, 539/539 pre-seal
  tests and registered seal #540 pass, and Round 652 seals at 10/10 and 160/160 with
  evidence identity `ba89646f39c349592edf378ddd53729ac3f528448928a0471522a66602c56fd1`.
- Round 653 plan/progress, frozen Gate 1 contract, continuous hybrid-reachability
  contract compiler, zero-code CLI, harness, and evidence: exact Round 652 seal
  binding, five-dimensional closed uncertainty box, 32 diagnostic-only endpoints,
  outward-rounded second-order Taylor/interval obligation, named dependency symbols,
  four hybrid contact modes, five subdivision triggers, seven inclusion certificate
  types, mandatory unresolved-cell abstention, byte-exact source/install parity,
  16/16 checks, and registered test #541 without executing reachability or claiming
  continuous containment, training, hardware, safety, deployment, or authority.
- Round 653 Gate 2 policy, validated interval/dependency kernel, zero-code CLI,
  harness, and evidence: ten outward-rounded interval/named-affine operations,
  canonical dependency symbols, exact cancellation, explicit nonlinear remainder,
  symbol-preserving split coverage, invalid-domain refusal, high-precision and 2,000
  deterministic sample inclusion, byte-exact source/install parity, 16/16 checks,
  and registered test #542 without continuous-reachability or containment claims.
- Round 653 Gate 3 policy, smooth separated Taylor-flow compiler, zero-code CLI,
  harness, certificate, and evidence: exact five-dimensional constant-force flow,
  named dependency preservation, explicit outward roundoff remainder, two strictly
  separated analytic guards, 80-digit oracle inclusion, subdivision coverage, 4,096
  deterministic interior samples, clean build/install parity, 16/16 checks, and
  registered test #543. This proves only the frozen smooth separated-mode fixture;
  contact resets, hybrid branching, general containment, training, and authority are
  not claimed.
- Round 653 Gate 4 environment-impact policy, validated guard/reset compiler,
  zero-code CLI, harness, certificate, and evidence: directed interval bisection
  encloses every impact time, complete pre/post state, Newton restitution, positive
  impulse, and dissipated energy for the five-axis box; 4,096 exact interior roots
  and states plus an 80-digit corner oracle pass, as do clean installed parity,
  16/16 checks, and registered test #544. This is one frozen environment transition,
  not complete hybrid reachability or general containment.
- Round 653 Gate 5 interbody-impact policy, validated two-body guard/reset compiler,
  zero-code CLI, harness, certificate, and evidence: the five-axis continuum is
  enclosed through exact prismatic planar contact, momentum-conserving Newton reset,
  restitution, impulse, and energy-loss bounds; 4,096 interior oracles and 80-digit
  corner roots, installed parity, 16/16 checks, and registered test #545 pass without
  claiming general 3D, coupled-contact, or complete reachability.
- Round 653 Gate 6 coupled-friction policy, mode-subdivision compiler, zero-code CLI,
  harness, certificate, and evidence: positive cross-coupled contact operators,
  analytical stick/slide threshold interval, guaranteed-stick/ambiguous/guaranteed-
  slide closed children, parent-union coverage, all-mode retention at ambiguity,
  4,096 continuum checks, dense union audit, exact installed parity, 16/16 checks,
  and registered test #546 without claiming recursive or multi-depth reachability.
- Round 653 Gate 7 adaptive-partition policy, recursive cell compiler, zero-code CLI,
  harness, certificate, and evidence: 353 cells, 176 structurally certified closed
  parent-cover splits, 177 certified terminals through depth 12, complete spectator
  axes, all-mode boundary retention, 8,192 continuum checks, explicit forced-budget
  abstention, installed parity, 16/16 checks, and registered test #547 without a
  multi-depth or general-containment claim.
- Round 653 Gate 8 multi-depth policy, reachable-set compiler, zero-code CLI, harness,
  certificate, and evidence: 177 source leaves, 242 complete mode paths, 726 interval
  states through three depths, exact stick and sliding flows, terminal gap/velocity/
  slip/energy certification, 8,192 pointwise oracles, failed-constraint abstention,
  installed parity, 16/16 checks, and registered test #548 under a bounded fixture
  claim without general robot, training, hardware, or deployment authority.
- Round 653 Gate 9 dynamic request, confined provider, installed CLI, default result,
  harness, and evidence: JSON-only changed uncertainty/horizon/friction/budget/
  constraint recomputation, two certified changed requests, explicit domain/budget/
  constraint abstention, code/callback/network/visual rejection, source immutability,
  4,096 pointwise mode checks, installed parity, 16/16 checks, and test #549 without
  arbitrary-task, training, hardware, safety, or deployment claims.
- `specs/round653_gate10_packaging_regression_contract.json`,
  `experiments/653_packaging_regression_seal_harness.py`, complete 549-test JUnit
  transcript, and `data/round-653-packaging-regression-seal-evidence.json`: frozen
  Gate 10 closure with nine scientific harnesses replayed for 144/144 checks,
  byte-exact clean-install parity for nine modules, nine CLIs, and nine templates,
  source/install functional digest equality, strict Python/native builds, exact
  Round 652 preservation, installed JSON-only execution, 549/549 pre-seal tests,
  and registered seal #550. Round 653 seals at 10/10 and 160/160 with identity
  `92f00ff100af24c955e1749689efa594d041dc6f1347279a522be693867deb67`, while
  authentic training, external evaluation, hardware, safety, deployment, and
  physical-execution authority remain absent.
- `docs/rounds/654_continuous_set_embodied_decision_plan.md`, frozen Gate 1 contract,
  `src/continuous_set_embodied_decision_contract.py`, zero-code CLI, harness,
  progress/evidence records, and installed package: exact Round 653 seal binding,
  fresh canonical SI state semantics, three dimensioned candidate envelopes, five
  required evidence classes per action, five hard constraints, five normalized
  signed objectives, robust interval-minimax dominance, mandatory ambiguity/stale/
  budget abstention, clean-install parity, 16/16 checks, and registered test #551
  without reachable-set evaluation, action selection, proposal, dispatch, training,
  safety approval, deployment, or physical authority.
- Round 654 Gate 2 policy, `src/candidate_action_intervention_set.py`, zero-code CLI,
  harness, evidence, and clean-installed package: exact Gate 1 plus Round 653 domain
  lineage, byte-identical five-axis initial world across three candidate actions,
  distinct base/action affine dependencies, outward applied-gain bounds, deterministic
  intervention identities, 12,288 continuum application checks, state-substitution
  refusal, 16/16 checks, and registered test #552 without dynamics, reachable-set
  evaluation, action selection, proposal, dispatch, training, safety, or authority.
- Round 654 Gate 3 expanded-domain policy, `src/per_action_continuous_reachable_sets.py`,
  zero-code CLI, default certificate, harness, evidence, and installed package: fresh
  non-clamped reverse/hold/forward partitions and three-step flows over the outward
  `[0.96, 1.04]` applied-gain union, 609 cells, 306 leaves, 435 complete paths,
  1,305 states, structural parent coverage, complete boundary modes, terminal
  constraints, 12,288 pointwise mode checks, 36,864 exact flow-state inclusions,
  forced budget abstention, 16/16 checks, and registered test #553 without causal
  attribution, objective evaluation, action selection, proposal, dispatch, or
  physical authority.
- Round 654 Gate 4 matched-causal policy,
  `src/matched_causal_consequence_attribution.py`, zero-code CLI, default certificate,
  harness, evidence, and installed package: same-initial-world reverse/forward versus
  hold contrasts, 7,770 closed-cover cells, 3,886 leaves, 6,601 complete hybrid
  mode-pair effects, explicit shared-state cancellation, velocity/slip/energy and
  categorical transition bounds, 8,192 matched pointwise inclusions, global-hull
  coverage, forced budget abstention, 16/16 checks, and registered test #554 without
  objective evaluation, selection, proposal, dispatch, or physical authority.
- Round 654 Gate 5 universal hard-constraint policy,
  `src/terminal_reachable_cell_constraint_verdicts.py`, zero-code CLI, default
  certificate, harness, evidence, and installed package: recomputed Gate 3/4 artifact
  receipts, five verdicts for each of 306 terminal cells (1,530 total), universal
  state/cell/mode quantification, normal three-action eligibility, tightened empty-set
  abstention, stale-receipt content-tamper refusal, 16/16 checks, and registered test
  #555 without objective ranking, selection, proposal, dispatch, or authority.
- Round 654 Gate 6 interval-objective policy,
  `src/interval_physical_action_objectives.py`, zero-code CLI, default certificate,
  harness, evidence, and installed package: five normalized signed physical objective
  terms over all 435 reachable mode paths, outward path costs, complete action hulls,
  robust upper costs of 0.6200/0.4200/0.3704 for reverse/hold/forward, receipt-tamper
  refusal, byte-exact package parity, 16/16 checks, and registered test #556 without
  selection, proposal, dispatch, or authority.
- Round 654 Gate 7 robust-minimax policy,
  `src/robust_interval_minimax_selection.py`, zero-code CLI, default certificate,
  harness, evidence, and installed package: complete three-action/435-path lineage,
  certified upper-cost ranking, forward selection at 0.0496 runner-up margin,
  stricter-margin and exact-tie abstention controls, stale-receipt refusal, byte-exact
  package parity, 16/16 checks, and registered test #557 without proposal, dispatch,
  safety approval, or authority.
- Round 654 Gate 8 observation-revalidation request,
  `src/observation_receding_horizon_revalidation.py`, zero-code CLI, default
  certificate, harness, evidence, and installed package: strictly increasing state
  sequence, 100 ms maximum age, exact state/selection lineage, prior-decision
  invalidation, fresh receipt recomputation, proposal-only forward output, stale/
  future/duplicate/changed-state abstention, byte-exact parity, 16/16 checks, and
  registered test #558 without dispatch or physical authority.
- Round 654 Gate 9 dynamic embodied-decision request,
  `src/dynamic_embodied_decision_provider.py`, zero-code CLI, default dynamic result,
  harness, evidence, and installed package: changed sequence-102 five-axis state,
  fresh three-action partitions, 221 complete paths, universal constraints, interval
  objectives, matched causal effects, hold minimax selection, sequence-103 dynamic
  recomputation, 2,048 sampled inclusions, mandatory abstention and confinement,
  byte-exact parity, 16/16 checks, and registered test #559 without dispatch or
  physical authority.
- Round 654 Gate 10 frozen packaging contract, seal harness, 559-test JUnit record,
  and immutable seal evidence: nine evidence identities, 144 replay checks, nine
  byte-exact installed modules/CLIs/templates, Round 653 predecessor preservation,
  strict builds, 559/559 pre-seal tests, installed dynamic journey parity, 16/16 seal
  checks, registered test #560, and seal identity
  `2bd8ce3cf469fed1b40060405e9f6078463f62cdf216fb86de055552cca94ecf`.
- Round 655 plan/progress, Gate 1 environment-affordance contract,
  `src/environment_affordance_reasoning_contract.py`, zero-code CLI, certificate,
  harness, evidence, and installed package: exact Round 634/654 seal lineage, six
  entity types, eight relations, five affordance families, twelve grounding fields,
  twenty physical evidence requirements, eight abstention reasons, byte-exact parity,
  16/16 checks, and registered test #561 without inference, proposal, or authority.
- Round 655 Gate 2 scene policy and six-type observation pair,
  `src/persistent_uncertain_scene_graph.py`, zero-code CLI, default graph, harness,
  evidence, and installed package: atomic sequence-201 reconciliation, six stable
  entity types, five observed nodes, one bounded occlusion estimate, explicit
  state-free deletion, canonical order invariance, 240 uncertified relation slots,
  byte-exact parity, 16/16 checks, and registered test #562 without affordance
  inference, proposal, or authority.
- Round 659 plan, public ALOHA source/audit/split/tensorization artifacts, frozen
  objective, authentic neural-training certificate and selected SafeTensors weights,
  post-selection empirical calibration, one-shot blind evaluation, learned nonvisual
  provider package, nine scientific evidence files, and Gate 10 seal: 19,800 optimizer
  steps across six models; conditioned prediction beats persistence, servo, and
  state-only ablation on 3,192 held-out transitions and horizons 1/5/10/25; nine
  modules, ten CLIs, eight policies, seven package examples, 144/144 replay,
  609/609 pre-seal regression, registered test #610, and seal identity
  `d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e`.
- Round 661 sealed plan/progress, immutable external-DROID source contract, semantic
  trajectory policy, source-training implementation and CLI, scientific harnesses,
  certificates, checkpoints, and evidence: Gates 1–10 pass 160/160 checks and registered
  tests #621–630. The exact
  historical conversion qualifies nonvisual Cartesian-pose/Euler/gripper state and
  Cartesian-velocity/inverted-gripper action semantics across 100 real-Franka
  episodes, 32,212 rows, 32,112 transitions, and 47 tasks. Unresolved controller
  scale and Euler order remain explicit. Gate 3 adds complete task-grouped,
  episode-disjoint role and input/target commitments without materializing targets.
  Gate 4 adds a masked, typed shared tensor layout over 46,077 transitions while
  retaining embodiment-specific semantics and withholding DROID held-out targets.
  Gate 5 freezes the typed model implementation and the complete source-training,
  zero-shot, adaptation, specialist, ablation, calibration, and evaluation protocol.
  Gate 6 trains two ALOHA-only source models for 1,100 steps and opens DROID calibration
  once. Zero-shot transfer fails persistence and action-intervention thresholds, so
  Gate 7 completes that sole adaptation plus matched scratch/state-only specialists
  for exactly 1,404 target-train steps without reopening calibration. Held-out/stress targets, hardware dispatch,
  deployment, and physical authority remain closed. Gate 8 opens held-out and stress
  once, rejects the conjunctive transfer claim, and records negative transfer versus
  the target-only specialist without retry or retuning.
  Gate 9 adds the 160,216-byte typed ALOHA+DROID provider package, runtime and CLIs;
  it is proposal-only, heldout-rejected, nonvisual, nonformal in uncertainty, and
  fail-closed under malformed requests or artifact tampering.
  Gate 10 replays 144/144 focused checks, verifies exact installation, passes 629/629
  pre-seal tests and seal #630, and records immutable seal identity
  `2e7397211c6cc9defdd625379f48bb2bf31ce7d01fc1a13299095471dcd7886e`.
- Round 662 stopped plan/progress, frozen external-UR5 source contract,
  `src/external_ur5_source.py`, zero-code verifier, harness, evidence, and installed
  artifacts: exact Round 661 lineage; immutable CC-BY-4.0 revision; six nonvisual
  files and 5,542,047 bytes; 1,000 episodes, 97,939 frames, five tasks, 5 Hz, 8-D
  converted state, and 7-D action; 16/16 checks and registered test #631. Semantic
  qualification of the original 15-D to converted 8-D state remains required, and
  no split, inference, training, hardware, deployment, or authority is claimed.
  Gate 2 adds the frozen semantic-audit policy, conversion trace, full-row audit,
  source/install parity, 16/16 checks, and registered test #632. It detects an
  unexplained signed translation-axis permutation contradicting the documented shared
  robot-base frame, forbids empirical repair, and stops the round at 32/32 before
  split or training. Evidence identity:
  `cde709ae006b397efeb94f6f1ec92ea18938ace68c715e66da3014c7f08479e5`.
- Round 663 sealed plan, immutable external-xArm contract, source verifier, semantic
  audit, role, tensor, and evaluation policies, CLIs, harnesses, checkpoints, and
  evidence: Gates 1–10 pass 160/160. Six nonvisual
  publisher files and all 7,490 rows are verified. Six measured pose coordinates are
  separated from two masked padding coordinates; absolute pose commands exhibit a
  unique 0.3-second response alignment. An episode-disjoint four-role commitment and
  shared-layout typed tensor bundle retain distinct xArm semantics while withholding
  calibration/test targets. The preregistered zero-shot calibration fails persistence,
  then exactly 1,224 optimizer steps train adapted/scratch/state-only checkpoints.
  Gate 8 opens held-out and stress exactly once. Adaptation beats persistence,
  scratch, state-only, action permutation, and horizon-5 persistence but loses to the
  proportional servo, so the claim is rejected without retry. Gate 9 adds an 84,809-
  byte proposal-only xArm provider; Gate 10 replays 144/144 checks, passes 641/641
  pre-seal tests and registered seal #642. Hardware, deployment, and physical
  authority remain closed. Seal:
  `c809ed1024fa4aaf5259566db0bb1421212a4d57fadeecacec6cd05d4ebe1cfb`.
  Latest evidence identities:
  `1518653f21af0b276f9e6a8c33fa11dfe4670225897d80be1a06ed2ace13609d` and
  `bcbd2ee5e10d5f38ec909acd33e024c998ce34f80ab9dab7a598c5175648a17f`,
  `3ed80c44752f8d011887862a66d01276b7ac2451c432663f78f4f7c21b6d2ae8`, and
  `e102c9090241e2c0f5c5887989a41bfb8f52b9bcfb21a226223688dae2ba225a`.
  `4b56e4999b15129f5dec5c3c1fda61aaebf9daf25ad4f59213a7b3c13ed2caa8`,
  `ec09b63db63ac9665389cc404efc5b3f4374461c9e3832d25f7b2f03172a59e5`, and
  `7b621df651ff48af1bd6a362b3b24b35279866d1c8a71a43bb83f622b56298f9`.
- Round 672 Gate 6 development preflight policy, tensorizer, CLI, independent harness,
  verifier, 75-array manifest, and evidence: three development-only tasks, 254 episodes,
  36,084 transitions, exact terminal-safe `1/2/5/10/25` horizon counts, robust train-only
  statistics, finite zero-step forward/backward, exact SafeTensors restoration,
  deterministic full replay, fail-closed source/count mutation, and 23/23 checks with
  evidence identity `486d7dab21eb141f11a421d483d8beb7f0760494ab36a3aa899a0bab97319837`.
  No optimizer update, protected data, external seed, hardware, deployment, or physical
  authority is present.
- Round 672 Gate 6 rollout-semantics policy, causal sequence compiler, certificate,
  independent harness, verifier, and evidence: 170,768 terminal-safe sequences,
  teacher-forced versus closed-loop provenance, declared action-only interventions,
  target loss-only use, dynamic proposal requirements, future-state-injection refusal,
  and 17/17 checks with evidence identity
  `1e56f8d1f56f8db744cd07392e7d3c2bf6d65cf5a16b7c1f08521e7fc967ceb9`.
- Round 672 Gate 6 immutable causal training core, zero-step policy, 19-check harness,
  builder, independent verifier, certificate, and evidence: exact weighted schedules,
  deterministic episode blocks, all tasks/modes/horizons/ablations, dynamic physics,
  finite 65-tensor backward, immutable weights, SafeTensors replay, and source
  substitution refusal; independent evidence identity
  `78be638801370af452de083673eaceb67cb2ae53eddc0949dab550e08a1e86c5`.
- Round 672 execution source, zero-step policy/harness/builder/verifier, eleven-run
  authorization, authorization verifier, one-use receipts, lone step metric, positive-
  step failure intake, certificate, and evidence: one finite optimizer update followed
  by a step-two GPU in-place autograd failure, zero checkpoints, no retry, remaining-run
  refusal, and 15/15 failure checks with evidence identity
  `400d4b41d97880c944ce467d6d8d671147531caf79619741a9586880fd8e0428`.
- `docs/rounds/673_gpu_autograd_correction_plan.md`: new-round functional-composition,
  consecutive mixed-task CUDA preflight, equivalence, authorization, and no-retry plan.
- Round 673 Gate 1 correction policy, functional rollout source, failure/correction
  harness, builder, independent verifier, certificate, and evidence: exact zero-step
  CUDA failure reproduction, no differentiable subscript stores, development-only
  degenerate-IQR fallback, CPU/CUDA agreement, finite corrected gradients, proposal
  equivalence, source substitution refusal, and evidence identity
  `b4040766e886fe325c4e72d17dbaa2d2a9619e7a581c9d03c6ac82aba7531866`.
- Round 673 Gate 2 consecutive mixed-task CPU/CUDA policy, 81-cell harness, builder,
  independent verifier, certificate, and evidence: every task/horizon/mode/ablation,
  finite losses and gradients, structure-aware active-gradient counts, immutable
  parameters, 2.2612e-6 maximum device-relative loss difference, 41.7 MB peak allocation,
  and evidence identity
  `30f27df6fc6951da6295ca2bd452768299a51cebd366a6a6ae505586d231b3df`.
- Round 673 Gate 3 equivalence policy, 30-cell harness, builder, verifier, certificate,
  and evidence: exact old-scale composer loss and physics-proposal equivalence, exactly
  two declared degenerate-scale changes, unchanged 75-artifact custody and architecture,
  Round 672 state exclusion, and evidence identity
  `3c4e35745c81c6526b004f2a6f586d3592a9f149f0c799aaa27fe98e976bac7b`.
- Round 673 corrected execution wrapper and zero-step evidence: functional-rollout
  binding, exact output custody, no Round 672 state import, 14/14 primary and 9/9
  independent checks; evidence identity
  `50090248070289439c23bd303bef7bc2eafa74aee347b86dd025e078158e9cbd`.
- Round 673 eleven-run authorization, candidate builder, independent verifier, and
  evidence: 38,000 fixed steps, unique seeds/outputs, zero pre-consumption state,
  fail-closed alternate output, 26/26 checks; evidence identity
  `587c0763b1f7b3cbc419a63d3eae0316919dc723642d70627fa7448b4a139415`.
- Round 673 complete training outputs, per-run verifier/evidence, campaign verifier, and
  campaign evidence: eleven terminal runs, 38,000 finite metrics, 76 checkpoints,
  one-use receipts, exact source/task isolation, and 15/15 campaign checks; evidence
  identity `fb93e0eef11f00f836ab149c969ec62cb722627a251d5c059c4f6f526d6abc0b`.
- `docs/rounds/674_learned_capability_evaluation_plan.md`: frozen artifact custody,
  development calibration, protected evaluation order, within-domain prediction,
  fresh task/embodiment adaptation, stress, decision, and atomic-verdict plan.
- Round 674 evaluation-custody builder, manifest, verifier, and evidence: eleven finite
  terminal model payloads, exact checkpoint/result/evidence binding, frozen roles and
  acceptance rules, zero target opens, and 14/14 checks; evidence identity
  `0400af33728c0e0993cdb79453bbb31d6bcdf45e46b9fb57cc74a407871e1f8f`.
- Round 674 inference evaluator, development-train preflight, frozen Gate 2 policy,
  independent verifier, and evidence: 41 inference cells, deterministic replay,
  circular metrics, target-leakage refusal, action intervention, all-model restoration,
  immutable weights, 9/9 primary and 15/15 independent checks; latest evidence identity
  `479ff83e908583164b5e4fc0bfb1c749213b32c00d0bb573e7479bb5348f47d5`.
- Round 674 Gate 3 development-calibration candidate: one-use 63-episode/8,691-example
  role, task × horizon × mode thresholds, ensemble aleatoric/epistemic variance,
  finite-sample conformal ranks, frozen diagnostics, and zero-open pre-execution state.
- Round 674 calibration implementation, static preflight, authorization, one-use receipt,
  failure audit, and final evidence: 16/16 static, 16/16 authorization, then exact
  float64-to-float32 Panda commitment mismatch, immutable consumed receipt, zero output,
  and 12/12 failure checks; evidence identity
  `716edeec52eeb4d56fc05de17acfe91950da6b80273e0cfe42e28597c2553466`.
- `docs/rounds/675_fresh_calibration_recovery_plan.md`: no-retry boundary, fresh source
  and role commitment before training, original-dtype commitment parity, fully fresh
  model campaign, one-use calibration, protected evaluation, and atomic-verdict plan.
- `docs/rounds/675_maniskill_fresh_source_freeze.md`: immutable ManiSkill `v3.0.1`
  source selection, three complementary nonvisual dynamics tasks, outcome-blind role
  ranks, native-dtype custody, and the synthetic-evidence claim boundary.
- `specs/round675_fresh_source_selection.json`: machine-readable pre-download source,
  eligibility, role-assignment, dtype, initialization, calibration, and retry authority.
- `audit_round675_fresh_source_freeze.py` and
  `build-round675-source/round675-fresh-source-freeze-audit.json`: 17/17 audit proving
  the policy was frozen while candidate values were absent; evidence identity
  `ed3398d89d46fc0ab95d3392762c8b6b382599ef8b4a857b474f42528c21246b`.
- `materialize_round675_maniskill_source.py` and
  `build-round675-source/round675-source-materialization.json`: one-shot immutable
  archive download, SHA-256 commitment, and path-safe extraction with no training
  authority.
- `specs/round675_materialized_source_family.json`: post-archive, pre-HDF5 freeze of the
  common motion-planning / no-observation / joint-position source family.
- `assign_round675_fresh_roles.py`,
  `build-round675-source/round675-fresh-role-commitment.json`, and
  `verify_round675_fresh_role_commitment.py`: outcome-independent assignment of 120
  disjoint task/episode keys and 37/37 verification; commitment ID
  `8b2dcf5ca91ab7b733d03cd54698648b53817f5a273f9426385d983ba8f1443d`, evidence ID
  `7c546c05b9d70e7245f048714efead14fc536f694a14631cf23897b5db2893e8`.
- `specs/round675_hdf5_train_only_audit.json`,
  `audit_round675_hdf5_train_only.py`, and
  `build-round675-source/round675-hdf5-train-only-audit.json`: complete-file commitments
  followed by exactly 60 train-role HDF5 opens, 5,907 native transitions, 193/193 checks,
  and zero protected opens; evidence ID
  `120eec9315f68499abbb12aefed0a35eea6581b88cc1003a7d502007a3567d51`.
- `specs/round675_train_tensorization.json`,
  `tensorize_round675_development_train.py`, and
  `verify_round675_development_tensorization.py`: canonical four-node physical graph
  tensorization and 47/47 independent checks; evidence ID
  `0f4aef86a4682f478c5a33bcc11abb0e92afee89349c08329fedb3e9f6bcf82c`.
- `src/structured_physical_world_model_v2.py`,
  `specs/round675_fresh_model_architecture.json`, and
  `preflight_round675_fresh_model_architecture.py`: frozen 498,624-parameter nonvisual
  graph dynamics model and 15/15 full-head execution/gradient preflight; evidence ID
  `1c8f4d738bd3b61cc8764e986d939d7fda5deafd78002ac3f90d898ee60309fd`.
- `specs/round675_train_normalization.json`,
  `fit_round675_train_normalization.py`, and
  `verify_round675_train_normalization.py`: train-only float64 normalization custody,
  topology-aware identity channels, 14/14 verification, and evidence ID
  `e61a140ab72217d0860b7aee861b61f58eff8396acc08e586a407b8cd2bf8ef1`.
- `src/round675_physics_objective.py`, `specs/round675_physics_objective.json`, and
  `preflight_round675_physics_objective.py`: action-conditioned probabilistic dynamics,
  quaternion topology, 20 Hz kinematics, static anchors, continuation and weak
  interaction proxy with 13/13 checks; evidence ID
  `aa419b9fe299b5740afa0a81eb89e6cc24ab6df4e0af3f9173811c927b388ad4`.
- `src/round675_rollout_training.py`, `specs/round675_fresh_training_campaign.json`, and
  `preflight_round675_rollout_campaign.py`: deterministic task-balanced multi-horizon
  rollout schedule, ten-run 39,000-step campaign, and 16/16 CUDA preflight; evidence ID
  `87871a17e5d3cfcc15400bd86833b2e736c219eb1f0fb8611ed020ce8fdfb429`.
- `build_round675_training_authorizations.py`,
  `verify_round675_training_authorizations.py`, and `build-round675-training/`: ten
  unique one-use authorizations, 37/37 verification, training runner, per-run metrics,
  checkpoints, terminal results, and integrity evidence.
- `data/round675-fresh-training-progress.json`: live machine-readable campaign state;
  now 10/10 verified runs and 39,000/39,000 steps (100% campaign completion).
- `verify_round675_complete_training_campaign.py` and
  `build-round675-training/complete-campaign-verification.json`: 60/60 aggregate audit
  of ten terminal runs, 39,000 finite metrics, 39 checkpoints, unique parameters,
  one-use receipts, and zero protected access; evidence ID
  `1136f0c756daa3f58065b4e897b88fed130a82fc031c44ae08d528221b64c659`.
- `build_round675_evaluation_custody.py`, `verify_round675_evaluation_custody.py`, and
  `build-round675-evaluation/evaluation-custody.json`: immutable binding of ten terminal
  models, normalization, three native sources, and all calibration/protected roles;
  custody verification evidence ID
  `b6a33c896540239552fd2d92175712315b7b372e37463d73e9b833e423669b86`.
- `specs/round675_evaluation_protocol.json` and `src/round675_evaluator.py`: frozen
  same-simulator evaluation order, metrics, ablations, specialists, calibration rule,
  acceptance conjunction, zero-retry policy, and explicit forbidden claims.
- `preflight_round675_evaluator.py`, `verify_round675_evaluator_preflight.py`, and
  `build-round675-evaluation/`: preserved failed verifier attempt, corrected 21/21
  development-only CUDA preflight, and 19/19 independent verification; latest evidence
  ID `a212c7932679acc077e9d7bc6817ac3baf5490960af15e646adb91bfc0d51fcd`.
- `calibrate_round675_once.py`, `preflight_round675_calibration_runner.py`,
  `authorize_round675_calibration.py`, and the calibration authorization/receipt:
  receipt-before-open, exact-role, no-retry, no-selection one-use calibration boundary.
- `verify_round675_calibration_authorization.py`,
  `verify_round675_calibration_result.py`, and
  `build-round675-evaluation/calibration-result.json`: verified 15-episode calibration,
  frozen conformal thresholds and variance temperatures, zero protected opens, and
  17/17 final calibration verification; evidence ID
  `4a1304fac09b0759b138b985858d8e186a2b73a53ba9a0bd6379978b2ae75b3a`.
- `evaluate_round675_protected_once.py`, protected preflight/authorization/verifiers,
  and `build-round675-evaluation/protected-result.json`: exact 45-episode zero-retry
  evaluation, 11/12 conjunctive rejection, and 18/18 independent result verification;
  evidence ID `e895a33f93cd1503d3f72b8128ae65fa3ab2c74213374aeb0c4e2ef6365ec958`.
- `docs/rounds/675_protected_evaluation_result.md`: scientific interpretation, claim
  boundary, no-retry seal, and fresh action-causal-discrimination successor path.
- `data/round675-post-verdict-product-gap-audit.json` and
  `docs/rounds/675_post_verdict_product_gap_audit.md`: exact 2.66-point remaining
  research-to-product gap, separated into a non-scoring scientific successor and the
  authentic perception, hardware, safety, policy, adapter, and publication evidence
  required for product completion.
- `specs/round676_action_causal_discrimination.json` and
  `docs/rounds/676_action_causal_discrimination_plan.md`: fresh causal-ranking
  hypothesis, mathematical objective, falsification, retained gates, and claim limits.
- `assign_round676_fresh_roles.py`, `verify_round676_fresh_roles.py`, and
  `build-round676-source/`: outcome-blind 240-episode commitment with zero Round 675
  overlap and 16/16 verification.
- Round 676 native audit, tensorization, normalization, and action-candidate builders
  plus independent verifiers: 120 train episodes, 11,790 transitions, eight actions
  per row, zero calibration/protected opens, and latest evidence ID
  `3491847b5eb0d8feefc6033caf37a16906c80c0ae3d4ce940fbc9d825e59211a`.
