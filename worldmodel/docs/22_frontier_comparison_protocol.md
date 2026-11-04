# Frontier Comparison Protocol

This document defines how the project should compare itself against current
frontier worldmodel, embodied-reasoning, physical-AI, and general-reasoning
systems.

The protocol exists to keep ambition high without allowing premature claims.

Current comparison refresh date: 2026-08-08

## Comparison Principle

The worldmodel should be built toward frontier-level reasoning, but it should
only claim frontier comparability when evidence supports the claim.

Comparison is not imitation. The project should learn from frontier systems
without becoming a copy of any one system.

## Reference Families

The current reference families are:

- V-JEPA-style world modeling: visual understanding, prediction, and planning
  in the physical world.
- Gemini Robotics-style embodied reasoning: physical-world understanding,
  multi-step task planning, progress tracking, safety, and multi-robot
  collaboration.
- Cosmos-style physical AI: world modeling, physical reasoning, world/action
  generation, multimodal grounding, and policy/action evaluation.
- GAIA-style general assistant reasoning: robust real-world reasoning,
  multimodal inputs, tool use, and hard-to-fake multi-step task completion.

These are reference bars, not product definitions.

## Source Refresh Rule

Before making any major frontier comparison claim:

1. refresh `11_source_provenance.md`,
2. check whether newer systems or benchmarks have shifted the bar,
3. record the date of review,
4. separate official sources from commentary or news,
5. avoid stale benchmark claims,
6. update `03_reference_bar.md` if the expected capability bar changes.

The project must not rely on old memory for current frontier claims.

## Comparison Axes

Future comparison should be organized by capability, not by brand name.

| Axis | What To Compare | Evidence Needed |
| --- | --- | --- |
| world understanding | observation-to-state quality | structured state traces, missing/invalid input handling, uncertainty |
| prediction | future state estimation | transition traces, prediction error, action-conditioned differences |
| physical grounding | math/physics behavior | quantities, constraints, dynamics effects, units or documented meanings |
| planning | multi-step decision quality | candidate futures, rejected paths, revised plans, task status |
| optimization | measurable improvement | objectives, baselines, scores, fair comparison notes |
| safety | unsafe state/action handling | adversarial unsafe cases, safe-stop or reject behavior |
| collaboration | shared task reasoning | multi-actor scenarios, roles, dependencies, conflicts, handoffs |
| virtual transfer | same contracts across virtual tasks | virtual scenario traces through shared contracts |
| AI integration | usefulness to other systems | query/evaluate/compare interface evidence |
| robust reasoning | hard-to-fake task completion | multimodal/tool/scenario traces, failure analysis |

## Claim Tiers

Use these tiers for comparison language.

### Tier 0: Inspired By

The project uses a reference family to set ambition.

Allowed evidence:

- docs cite source,
- requirement maps to reference capability.

Not allowed:

- claim of model performance.

### Tier 1: Structurally Aligned

The project has contracts or architecture that can express the capability.

Allowed evidence:

- contracts,
- validation tests,
- scenario representations.

Not allowed:

- claim that the capability works behaviorally.

### Tier 2: Demonstrated Capability

The model performs the capability in a narrow scenario.

Required evidence:

- passing harness,
- scenario trace,
- counterexample or negative case,
- critic note.

Not allowed:

- broad frontier comparison.

### Tier 3: Measured Capability

The model performs the capability with metrics.

Required evidence:

- objective metric,
- baseline,
- model result,
- scenario variations,
- failure analysis.

Not allowed:

- claim of robustness across the full project scope.

### Tier 4: Robust Capability

The capability holds across scenario families and adversarial cases.

Required evidence:

- regression suite,
- physical and/or virtual coverage as relevant,
- uncertainty and safety cases,
- multiple parameter variations,
- no hard-coded scenario shortcuts.

Not allowed:

- full frontier-comparable claim unless the reference bar was refreshed.

### Tier 5: Frontier-Comparable

The model has evidence broad enough to compare with current frontier reference
families.

Required evidence:

- source refresh,
- broad harness coverage,
- physical and virtual tasks,
- collaboration cases,
- uncertainty and safety adversarial cases,
- optimization against baselines,
- traceability audit,
- evidence ledger,
- documented limitations.

This tier is not available from a single demo or one round.

## Required Comparison Report

Before any frontier-comparable claim, create a comparison report that includes:

- date,
- source refresh summary,
- reference systems considered,
- capability-by-capability comparison,
- evidence artifacts,
- known gaps,
- failure cases,
- reason the claim is or is not justified.

If the report finds missing evidence, the goal remains active.

## Current Project Status

Current tier: Tier 1 overall, with narrow Tier 2 demonstrations and Tier 3
measurements for deterministic grounding, one-step candidate-future reasoning,
structured adapter transfer, and in-process collaboration.

Reason:

- requirements are documented,
- architecture is documented,
- scenarios and metrics are documented,
- Round 01 contracts and harness evidence exist,
- Round 02 demonstrates unit-aware kinematics, constraint effects, and
  uncertainty behavior in narrow fixtures,
- Round 03 demonstrates one-step comparison and uncertainty-driven revision in
  a narrow fixture,
- Round 04 demonstrates structured physical/virtual semantic equivalence with
  one shared core,
- Round 05 demonstrates capability-aware assignment, conflict detection, and
  handoff preservation in one shared work graph,
- Round 06 reruns all five earlier harnesses and records eleven completion gaps,
- no learned model, broad behavioral capability, or frontier comparison is
  proven.

The project is not frontier-comparable yet.
