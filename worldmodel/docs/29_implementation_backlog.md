# Implementation Backlog

This backlog converts the documentation foundation into ordered work items. It
does not restart implementation. It defines what should be built when coding is
explicitly resumed.

## Backlog Rules

- Do not skip prerequisites.
- Do not claim a capability before evidence exists.
- Do not move an item to done without an evidence artifact.
- Do not add broad model behavior when the current round has a narrow target.
- Keep every item traceable to requirements, evaluation rows, and the evidence
  ledger.

Status values:

- `planned`: defined but not started,
- `active`: implementation has started,
- `evidence-needed`: code exists but proof is incomplete,
- `accepted`: direct evidence proves the item,
- `rejected`: failed the gauntlet or drifted from scope.

## Round 01: Contracted World State

Status: accepted

Work items:

- implement core contract classes or equivalent structures,
- implement required status values,
- implement validation for required fields,
- implement serialization and deserialization,
- create physical example record,
- create virtual example record,
- create invalid observation case,
- create action-conditioned transition records,
- create contract harness,
- save evidence artifact,
- write Round 01 note,
- update traceability to `contract-ready` only where evidence supports it.

Primary docs:

- `05_core_contracts.md`,
- `07_first_implementation_plan.md`,
- `16_minimum_viable_model_slice.md`,
- `20_ready_to_code_checklist.md`,
- `21_round_01_gauntlet_prompt.md`.

## Round 02: Grounded Quantities And Constraints

Status: accepted

Work items:

- add quantity representation with units or documented meanings,
- add simple spatial and temporal relationships,
- add constraint evaluation,
- make constraints affect status or transition estimates,
- make action parameters affect predicted change,
- make missing/noisy state affect uncertainty,
- record baseline seed,
- create grounding harness,
- save evidence artifact,
- write Round 02 note,
- update traceability only where evidence supports it.

Primary docs:

- `24_round_02_math_physics_plan.md`,
- `15_metrics_and_baselines.md`,
- `18_design_risk_register.md`.

## Round 03: Candidate Futures And Plan Revision

Status: accepted

Work items:

- represent candidate futures,
- evaluate at least three candidate actions,
- reject unsafe or invalid futures,
- distinguish blocked futures from unsafe or failed futures,
- revise selected plan after new observation,
- explain counterfactual comparison in model terms,
- compare against at least one baseline,
- create planning/counterfactual harness,
- save evidence artifact,
- write Round 03 note,
- update traceability only where evidence supports it.

Primary docs:

- `25_round_03_planning_counterfactual_plan.md`,
- `14_canonical_scenarios.md`,
- `15_metrics_and_baselines.md`.

## Round 04: Physical And Virtual Transfer

Status: accepted

Work items:

- create minimal physical adapter example,
- create minimal virtual adapter example,
- preserve adapter metadata,
- map physical observation into shared contracts,
- map virtual observation into shared contracts,
- translate model action back to physical or virtual action request,
- test same-task/different-environment representation,
- verify adapters do not hide core reasoning,
- save evidence artifact,
- write Round 04 note,
- update traceability only where evidence supports it.

Primary docs:

- `26_round_04_physical_virtual_transfer_plan.md`,
- `19_architecture_blueprint.md`,
- `18_design_risk_register.md`.

## Round 05: Collaboration

Status: accepted

Work items:

- represent multiple actors,
- represent actor capabilities and limits,
- represent actor availability,
- represent dependencies,
- detect action or resource conflicts,
- preserve handoff state,
- track shared progress,
- revise plan after actor failure or unavailability,
- compare against collaboration baseline,
- create collaboration harness,
- save evidence artifact,
- write Round 05 note,
- update traceability only where evidence supports it.

Primary docs:

- `27_round_05_collaboration_plan.md`,
- `14_canonical_scenarios.md`,
- `15_metrics_and_baselines.md`.

## Round 06: Frontier-Style Evaluation

Status: accepted as an audit; project completion rejected

Work items:

- refresh source provenance,
- update reference bar if needed,
- run broad harness suite,
- verify every evaluation row has direct evidence,
- compare physical and virtual coverage,
- verify collaboration with multiple actors,
- verify adversarial uncertainty and safety cases,
- verify optimization against baselines,
- write frontier comparison report,
- run completion audit,
- leave goal active if any requirement remains unproven.

Primary docs:

- `28_round_06_frontier_evaluation_plan.md`,
- `22_frontier_comparison_protocol.md`,
- `04_evaluation_matrix.md`,
- `12_model_requirements.md`,
- `17_evidence_ledger.md`.

## Round 07: Dataset, Benchmark, And Replay

Status: accepted

Evidence:

- 36 episodes and 428 transitions across reach and simplified push,
- deterministic episode-level train/validation/test splits,
- versioned records, manifest checksum, dataset card, and replay loader,
- typed unit/frame/timing validation and adversarial rejection cases,
- persistence and analytical baselines on identical frozen splits,
- 8/8 checks in `data/round-07-dataset.json`.

Primary artifacts:

- `src/datasets.py`,
- `src/benchmarks.py`,
- `experiments/07_dataset_harness.py`,
- `data/round-07-planar-v0_1/`,
- `docs/rounds/07_dataset_benchmark_replay.md`.

## Current Backlog Status

## Round 10: Learned-Model Planning And Action Proposal

Status: accepted

Evidence:

- three-step, beam-16 receding-horizon search through calibrated learned
  dynamics,
- 100% success on four held-out episodes versus 50% reactive, direct
  analytical, and search-matched analytical MPC, and 0% across 20 random runs,
- both push tasks recovered through observation-driven contact reversals,
- zero learned-MPC safety violations,
- independent workspace, feature-shift, and environment speed-limit rejection,
- deterministic plans and goal-sensitive counterfactual actions,
- 6/6 checks in `data/round-10-model-based-planning.json`.

Primary artifacts:

- `src/control.py`,
- `configs/round10_mpc.json`,
- `experiments/10_model_based_planning_harness.py`,
- `data/round-10-model-based-planning.json`,
- `docs/rounds/10_model_based_planning.md`.

## Current Backlog Status

## Round 09: Multi-Step Dynamics And Calibrated Belief

Status: accepted

Evidence:

- nine-member episode-bootstrap residual ensemble with 306 parameters,
- validation-only conformal scaling and held-out test coverage of 89.583%,
- autoregressive learned rollout RMSE 0.069110 m versus analytical 0.128560 m
  and persistence 0.332658 m,
- useful horizon of six steps at a 0.03 m RMSE limit,
- controlled action-shift AUROC 0.998264 and uncertainty inflation 3.105x,
- distinct execution dispositions for exact, noisy, missing, history-propagated,
  and conflicting observations,
- 7/7 checks in `data/round-09-probabilistic-rollout.json`.

Primary artifacts:

- `src/probabilistic.py`,
- `src/belief.py`,
- `configs/round09_probabilistic.json`,
- `experiments/09_probabilistic_rollout_harness.py`,
- `checkpoints/round-09-ensemble-v0_1.json`,
- `docs/rounds/09_probabilistic_rollout.md`.

## Current Backlog Status

## Round 08: Learned One-Step Dynamics

Status: accepted

Evidence:

- 34-parameter physics-residual ridge model,
- train-only normalization/fitting and validation-only regularization choice,
- frozen-test RMSE 0.003628 m versus persistence 0.047634 m and analytical
  prior 0.027505 m,
- action shuffling degrades RMSE 5.84x,
- hidden generator parameters are excluded from features,
- reproducible checkpoint with dataset checksum lineage,
- 8/8 checks in `data/round-08-learned-dynamics.json`.

Primary artifacts:

- `src/learning.py`,
- `configs/round08_residual.json`,
- `experiments/08_learned_dynamics_harness.py`,
- `checkpoints/round-08-residual-v0_1.json`,
- `docs/rounds/08_learned_dynamics.md`.

## Current Backlog Status

Rounds 01 through 05 are accepted with evidence inside their stated claim
boundaries. Round 06 is accepted as a reproducible audit: every regression
passes, but the full project remains incomplete.

Round 11 is accepted narrowly: three synthetic embodiment families,
source-only model selection, frozen target testing, shared-versus-specialist
comparison, an adaptation curve, and a process-isolated reference simulator.

Round 12 Stage A is accepted narrowly: a strict configuration drives canonical
data validation, one fixed recipe, held-out evaluation, packaging, and reports.
External dataset conversion and the guided interface remain platform backlog.

Round 13A is accepted: the exported package runs through an independent verified
runtime and third-party PyBullet with latency/resource evidence, shadow mode,
audit telemetry, safe stops, and rollback.

The next physical item is Round 13B: connect an available HIL or robot through
the same protocol, with calibrated units/frames/timing, force and collision
limits, emergency-stop ownership, shadow trials, and reviewed low-energy active
trials. This cannot be substituted by another synthetic process.

Round 14 is accepted as a frozen broad evaluation. Round 15 is accepted
narrowly: learned temporal belief beats last-observation and analytical filters
on aggregate unseen synthetic corruption, and calibrated risk changes
execution. It does not beat every filter regime or improve closed-loop
efficiency.

The next software item is Round 16: expose stable consequence and plan-
evaluation queries to an external AI client, then test multiple actors sharing
belief, dependencies, safety, and handoffs against isolated/private-state
baselines.

Round 16 is now accepted narrowly with 6/6 checks. The external advisory client
improves actual one-step goal distance and revisioned shared state removes
conflict/rework in one controlled graph template. The remaining collaboration
backlog is materially broader: diverse graph families, partial/asynchronous
observations, learned roles or handoffs, stronger distributed baselines, and
physical multi-robot evidence.

Round 17 is accepted narrowly with 7/7 checks. A 20-parameter learned ranker
generalizes within the synthetic generator and selects held-out interruption
replacements, but its learning curve saturates at the smallest measured data
size. The next implementation item is external dataset conversion and guided
self-service onboarding; an independent user pilot remains separate evidence.

Round 18 is accepted narrowly with 4/4 checks. One strict declarative CSV path
now converts, validates, trains, evaluates, and exports exactly without source
changes. Remaining platform work requires independently sourced compatible
data, field-mapping usability feedback from a fresh user, and recorded runtime
integration—not another repository-derived format fixture.

Rounds 13-14 then cover live deployment
model-based planning, cross-embodiment transfer, self-service training, live
deployment, and broad evaluation. Their gates are defined in the roadmap.
