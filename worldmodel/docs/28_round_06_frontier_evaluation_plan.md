# Round 06 Frontier Evaluation Plan

This document previews the sixth implementation/evaluation round. It should
only be used after the model has evidence for contracts, grounding, planning,
physical/virtual transfer, and collaboration.

Round 06 is not where the project automatically becomes complete. It is where
the model is pressure-tested against the full specification and current
frontier-style expectations.

## Round Target

Round 06: Frontier-Style Evaluation And Completion Audit

Goal:

Run broad harnesses across the model's required capabilities, compare results to
current reference-bar expectations, identify gaps, and determine whether the
project is ready for completion or needs more rounds.

## Prerequisites

Round 06 may begin only after:

- Round 01 contract evidence exists,
- Round 02 math/physics grounding evidence exists,
- Round 03 planning/counterfactual evidence exists,
- Round 04 physical/virtual transfer evidence exists,
- Round 05 collaboration evidence exists,
- regression harnesses exist for earlier accepted capabilities,
- evidence ledger entries exist for accepted rounds,
- traceability status is up to date,
- source provenance has been refreshed.

## Required Source Refresh

Before running Round 06:

- refresh `11_source_provenance.md`,
- update `03_reference_bar.md` if the reference bar shifted,
- review `22_frontier_comparison_protocol.md`,
- record source dates,
- separate official reference claims from commentary,
- avoid stale benchmark claims.

No frontier-comparison claim is allowed without this refresh.

## Required Evaluation Spread

Round 06 should evaluate:

- state understanding,
- physical grounding,
- action-conditioned prediction,
- counterfactual reasoning,
- planning,
- optimization,
- uncertainty,
- safety,
- physical/virtual transfer,
- collaboration,
- success tracking,
- AI-system integration support if implemented,
- frontier comparison.

Every row in `04_evaluation_matrix.md` must have direct evidence.

## Required Harness Families

The harness suite should include:

1. Physical world tasks

Objects, actors, quantities, constraints, safety, action effects, and prediction
error.

2. Virtual task environments

Simulated or software environments using the same core contracts as physical
tasks.

3. Partial observation and uncertainty

Missing, noisy, or conflicting inputs that change confidence, status, or action
choice.

4. Planning and counterfactuals

Multiple candidate futures, rejected paths, plan revision, and outcome status.

5. Optimization against baselines

Measured comparison against naive, heuristic, or oracle/reference baselines.

6. Multi-actor collaboration

Capabilities, dependencies, conflicts, handoffs, progress, actor failure, and
shared uncertainty.

7. Integration support

If implemented, another AI system or planner can query the worldmodel for
state, action evaluation, predicted consequences, risk, and alternatives.

8. Adversarial anti-cheating cases

Parameter changes, negative cases, invalid inputs, and scenario variations that
make hard-coded answers fail.

## Frontier Comparison Report

Round 06 must produce a report containing:

- date,
- source refresh summary,
- reference families considered,
- harness coverage summary,
- capability-by-capability result table,
- metric results,
- baseline comparisons,
- failures and limitations,
- evidence artifact links,
- traceability audit,
- honest claim tier from `22_frontier_comparison_protocol.md`.

The report should say whether the model is:

- not ready,
- structurally aligned,
- demonstrated,
- measured,
- robust in limited domains,
- frontier-comparable.

## Completion Audit

The project can be marked complete only if the audit proves:

- every requirement in `12_model_requirements.md` is implemented or superseded
  by a stronger documented requirement,
- every evaluation row has direct passing evidence,
- physical and virtual settings are both covered,
- collaboration is tested with multiple actors,
- uncertainty and safety are tested adversarially,
- optimization is measured against baselines,
- docs, implementation, harnesses, evidence, and traceability agree,
- no open critical risks remain in `18_design_risk_register.md`.

If any item is missing, indirect, stale, or weak, the goal remains active.

## Honest Claim After Round 06

If Round 06 passes partially, the honest claim may be:

The worldmodel has measured or robust evidence for specific capabilities, with
documented gaps.

If Round 06 passes fully, the honest claim may be:

The worldmodel satisfies the documented specification with direct evidence and
is ready for a frontier-comparison claim at the supported tier.

The honest claim must never exceed the audit evidence.

## Stop Conditions

Stop and report the gap if:

- source references are stale,
- any evaluation row lacks direct evidence,
- harnesses test demos instead of capabilities,
- optimization lacks baselines,
- uncertainty or safety is weakly tested,
- collaboration has only scripted evidence,
- physical and virtual paths fork model identity,
- the report cannot justify the requested claim tier.
