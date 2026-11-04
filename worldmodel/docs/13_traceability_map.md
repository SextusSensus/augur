# Traceability Map

This document maps project requirements to evaluation obligations and future
evidence. Its job is to prevent quiet drift: if the model later claims a
capability, the claim must trace back to a requirement and forward to proof.

## How To Use This Map

For each requirement:

1. identify the matching evaluation rows,
2. define the minimum harness evidence,
3. record the implementation artifact that owns the behavior,
4. keep status honest.

Status values:

- `not-started`: no implementation or evidence yet,
- `contract-ready`: contracts exist but behavior is not implemented,
- `implemented`: behavior exists but is not fully proven,
- `proven`: direct evidence satisfies the requirement,
- `superseded`: replaced by a stronger documented requirement.

## Requirement Traceability

| Requirement | Evaluation Rows | Future Evidence Needed | Current Status |
| --- | --- | --- | --- |
| Identity as a worldmodel | State understanding, action-conditioned prediction, success tracking | Core contracts, state/action/transition/prediction implementation, scenario traces showing the model represents world change rather than scripted answers | implemented |
| Modality boundary | State understanding, physical grounding | Structured-state core must operate without image/video/world generation | proven |
| Self-service training | Evidence, physical/virtual transfer | Data contracts, converters, validation, recipes, guided training, evaluation, export, and model cards | implemented |
| Math and physics grounding | Physical grounding, optimization, safety, uncertainty | Quantity/unit handling, constraint checks, dynamics-aware prediction, measurable objective tests, baseline comparisons | implemented |
| Physical-world task reasoning | Physical grounding, planning, safety, action-conditioned prediction | Physical scenarios with objects, motion/state change, constraints, partial observation, unsafe-action rejection, prediction error reporting | implemented |
| Virtual task reasoning | Physical/virtual transfer, state understanding, planning, success tracking | Virtual adapters using the same contracts as physical adapters, virtual scenario traces, no separate hidden model identity | implemented |
| Collaboration | Collaboration, success tracking, uncertainty, safety | Multi-actor scenarios with roles, dependencies, conflicts, handoffs, progress tracking, blocked states, and shared uncertainty | implemented |
| AI-system integration | Planning, counterfactual reasoning, frontier comparison | Adapter or API boundary showing another AI system can query state, evaluate actions, compare futures, and receive grounded risk/output information | contract-ready |
| Optimization | Optimization, counterfactual reasoning, planning | Baselines, objective functions, action ranking, cost/risk/time/error comparison, evidence that selected actions outperform simple heuristics | implemented |
| Frontier-style reasoning | State understanding, counterfactual reasoning, planning, uncertainty, frontier comparison | Incomplete-observation tasks, future rollouts, plan revision after new evidence, explanation of changed predictions, comparison to reference-bar expectations | implemented |
| Evidence discipline | All evaluation rows | Harness outputs, regression records, failure analyses, explicit pass/fail bars, anti-cheating checks | implemented |
| Completion standard | All evaluation rows | Requirement-by-requirement audit showing every requirement is implemented or superseded, direct evidence exists, and docs/implementation/harnesses agree | implemented |

## First Implementation Trace

The first implementation round should only move requirements from `not-started`
to `contract-ready`.

That means Round 1 may establish:

- observation contract,
- state contract,
- entity and relation contracts,
- action contract,
- transition contract,
- constraint contract,
- task contract,
- prediction contract,
- uncertainty contract,
- outcome contract,
- adapter contract,
- contract validation harness.

Round 1 should not claim:

- physical dynamics,
- real optimization,
- frontier reasoning,
- collaboration intelligence,
- learned world modeling,
- physical/virtual transfer proof.

Those claims require later behavior and evidence.

## Round 01 Evidence

Round 01 passed on 2026-08-08. Evidence is recorded in
`data/round-01-contracts.json` and `docs/rounds/01_contracts.md`. The status
updates above mean only that the shared contracts can represent the required
concepts; they do not prove the associated behaviors.

## Round 02 Evidence

Round 02 passed on 2026-08-08. Evidence is recorded in
`data/round-02-grounding.json` and `docs/rounds/02_grounding.md`. `implemented`
means only that narrow deterministic grounding behavior exists. It does not
mean the full requirement is proven across diverse dynamics or environments.

## Round 03 Evidence

Round 03 passed on 2026-08-08. Evidence is recorded in
`data/round-03-planning.json` and `docs/rounds/03_planning.md`. Planning and
optimization remain `implemented`, not `proven`, because the evidence covers a
constructed one-step scenario with caller-provided actions and fixed weights.

## Round 04 Evidence

Round 04 passed on 2026-08-08. Evidence is recorded in
`data/round-04-transfer.json` and `docs/rounds/04_transfer.md`. Virtual task
reasoning advances to `implemented` only for structured adapter equivalence.
AI integration advances only to `contract-ready`; no external AI integration
has been exercised.

## Round 05 Evidence

Round 05 passed on 2026-08-08. Evidence is recorded in
`data/round-05-collaboration.json` and `docs/rounds/05_collaboration.md`.
Collaboration is `implemented`, not `proven`, because the evidence covers one
in-process deterministic work graph without live communication or execution.

## Round 06 Evidence

Round 06 passed as an audit on 2026-08-08. Evidence is recorded in
`data/round-06-completion-audit.json` and
`docs/rounds/06_completion_audit.md`. The completion-standard implementation is
the audit itself; its result is deliberately **not satisfied**. No partial
requirement was promoted to `proven`.

## Round 07 Evidence

Round 07 passed on 2026-08-08. Evidence is recorded in
`data/round-07-dataset.json`, `data/round-07-planar-v0_1/`, and
`docs/rounds/07_dataset_benchmark_replay.md`. It advances the self-service
training requirement only to `implemented`: canonical data, validation,
splits, replay, baseline evaluation, manifest, and dataset card exist, but
converters, training recipes, checkpoints, guided UI, export, and model cards
remain absent.

The next trace is Round 08 learned one-step dynamics, followed by calibrated
belief, multi-step planning, transfer, self-service training, deployment, and
broad evaluation.

## Round 08 Evidence

Round 08 passed on 2026-08-08. Evidence is recorded in
`data/round-08-learned-dynamics.json`,
`checkpoints/round-08-residual-v0_1.json`, and
`docs/rounds/08_learned_dynamics.md`. It provides narrow direct evidence for
learned action-conditioned prediction and optimization against baselines.
Identity, grounding, physical-world reasoning, optimization, and frontier-style
reasoning remain `implemented`, not broadly `proven`, because the model covers
one-step controlled position in a synthetic planar family only.

The next trace is Round 09 multi-step dynamics and calibrated uncertainty.

## Round 09 Evidence

Round 09 passed on 2026-08-08. Evidence is recorded in
`data/round-09-probabilistic-rollout.json`,
`checkpoints/round-09-ensemble-v0_1.json`, and
`docs/rounds/09_probabilistic_rollout.md`. It advances action-conditioned
prediction, planning preparation, uncertainty, state understanding, and safety
behavior with bounded multi-step rollouts, validation-only calibration,
controlled action shift, and observation-dependent execution dispositions.

No requirement is promoted to broad `proven`: the useful horizon is six,
horizon-12 coverage is weak, OOD evidence is one controlled covariate shift,
and belief fusion is engineered over structured synthetic observations.

The next trace is Round 10 planning and action proposal through the learned
probabilistic dynamics.

## Round 10 Evidence

Round 10 passed on 2026-08-08. Evidence is recorded in
`data/round-10-model-based-planning.json` and
`docs/rounds/10_model_based_planning.md`. It advances planning,
counterfactual reasoning, optimization, safety, and success tracking with
receding-horizon learned-model search, observation-driven contact recovery,
independent candidate/runtime rejection, and a search-matched analytical
ablation.

Planning remains `implemented`, not broadly `proven`: evaluation contains four
held-out episodes from one synthetic generator, exact structured state, and
human-designed candidate actions.

Round 11 evidence is recorded in
`data/round-11-cross-embodiment-transfer.json` and
`docs/rounds/11_cross_embodiment_transfer.md`. It advances transfer,
generalization, adaptation, reproducibility, and interface isolation with a
held-out synthetic embodiment and a process-isolated reference simulator. It
does not satisfy real-robot, third-party simulator, or sim-to-real requirements.

Round 12 evidence is recorded in `data/round-12-self-service-training.json`
and `docs/rounds/12_self_service_training.md`. It advances reproducibility,
training accessibility, evaluation governance, artifact integrity, and safe
claim separation for one fixed recipe. It does not satisfy external dataset
conversion, independent-user integration, hardware, or production rows.

Round 13A evidence is recorded in `data/round-13-virtual-runtime.json` and
`docs/rounds/13_virtual_runtime_deployment.md`. It advances runtime
compatibility, third-party virtual integration, latency/resource measurement,
observability, safe-stop behavior, rollback, and integrity. It does not satisfy
hardware/HIL or production-safety rows.

The next physical trace is Round 13B HIL or real-robot deployment.

Round 14 evidence is recorded in `data/round-14-broad-evaluation.json` and
`docs/rounds/14_broad_evaluation.md`. It broadens prediction to five unseen
seeds and control to every held-out task/embodiment in reference and PyBullet,
with confidence intervals, reactive baselines, contact ablation, and seven
adversarial safe stops. Its audit identifies seven remaining critical gaps.

Round 15 evidence is recorded in `data/round-15-learned-belief.json` and
`docs/rounds/15_learned_belief.md`. It advances incomplete-state reasoning,
calibrated uncertainty, action-quality evaluation, and risk-conditioned
execution on unseen structured corruption. It does not satisfy raw perception,
real-sensor, hardware-state-estimation, or general-scene-understanding rows.

Round 16 evidence is recorded in
`data/round-16-external-ai-multi-actor.json` and
`docs/rounds/16_external_ai_multi_actor.md`. It advances external consequence
queries, advisory AI-system integration, revisioned shared state, conflict
avoidance, and failure handoffs. It does not satisfy broad learned
collaboration, distributed systems, or physical multi-robot rows.

The next software trace should broaden learned collaboration across task-graph
families and partial/asynchronous state.

Round 17 evidence is recorded in `data/round-17-learned-collaboration.json`
and `docs/rounds/17_learned_collaboration.md`. It advances learned assignment
ranking, graph-context ablation, held-out synthetic safety interruption, and
three-seed reproduction. It does not satisfy external-data, decentralized,
human-robot, physical multi-robot, or broad learned-collaboration rows.

The next platform trace is external dataset conversion and self-service
onboarding; the next physical trace remains Round 13B.

Round 18 evidence is recorded in
`data/round-18-external-dataset-onboarding.json` and
`docs/rounds/18_external_dataset_onboarding.md`. It advances declarative
conversion, units, provenance, deterministic canonicalization, validation, and
training integration. It does not satisfy independent external-data,
arbitrary-format, guided-UI, or independent-user rows.

Round 19 evidence is recorded in
`data/round-19-independent-structured-data.json` and
`docs/rounds/19_independent_structured_data.md`. It satisfies the narrow public
external-data trace for one simulated keypoint format: pinned provenance,
episode isolation, reasoning-only ingestion, deterministic fitting, and
action-conditioned one-step prediction all pass. It does not satisfy SI-unit,
real-robot, long-horizon, guided-UI, or independent-user rows.

The next platform trace requires a fresh-user pilot.

## Drift Checks

Before accepting any future feature, ask:

- Which requirement does this satisfy?
- Which evaluation row does it map to?
- What evidence proves it?
- What baseline or counterexample pressures it?
- Does it preserve the model identity?
- Does it strengthen the final objective, or only make a demo look better?

If a feature cannot answer these questions, it should be revised or rejected.
