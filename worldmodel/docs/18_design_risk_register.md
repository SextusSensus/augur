# Design Risk Register

This document records risks that could make the worldmodel drift away from the
actual goal. Each risk includes the failure mode, warning signs, and mitigation.

The register should be reviewed before accepting any major gauntlet round.

## Risk 1: Gauntlet Becomes The Product

Failure mode:

The project optimizes for prompt rounds, harness formatting, or process theater
instead of model capability.

Warning signs:

- progress is described by number of loops completed,
- harnesses test only generated text,
- there is no implementation artifact behind a capability claim,
- the model identity is unclear.

Mitigation:

- keep `12_model_requirements.md` as the source of capability truth,
- require every round to map to `04_evaluation_matrix.md`,
- reject process-only progress as completion evidence.

## Risk 2: Demo Overfitting

Failure mode:

The model passes narrow scenarios by memorizing or hard-coding the example shape.

Warning signs:

- constants only make sense for one scenario,
- small wording changes break behavior,
- no negative cases exist,
- the harness checks final answers instead of intermediate state.

Mitigation:

- include counterexamples,
- vary scenario parameters,
- inspect model traces,
- require baselines and failure cases.

## Risk 3: Physical-Sounding But Not Physical

Failure mode:

The system uses words like force, mass, stability, or dynamics without making
them affect prediction, planning, or evaluation.

Warning signs:

- quantities have no units or documented meaning,
- changing a physical parameter does not change predicted outcomes,
- constraints appear only in explanations,
- optimization is a text ranking instead of a measured comparison.

Mitigation:

- require quantities and constraints to affect transition records,
- tie performance claims to `15_metrics_and_baselines.md`,
- reject physics-looking constants without purpose.

## Risk 4: One Environment Secretly Defines The Model

Failure mode:

The model becomes tied to one robot, simulator, game, adapter, or AI integration
while pretending to be general.

Warning signs:

- core contracts contain environment-specific assumptions,
- virtual and physical paths use incompatible representations,
- adapters hide reasoning that should belong to the model,
- adding a new environment requires rewriting the model identity.

Mitigation:

- keep adapters separate from core contracts,
- test physical and virtual examples through the same contract family,
- document adapter-specific assumptions explicitly.

## Risk 5: Optimization Without Baselines

Failure mode:

The model claims to optimize, but no objective, baseline, or measured comparison
exists.

Warning signs:

- selected action is called better without a score,
- objective is vague,
- no naive or heuristic baseline exists,
- safety or cost tradeoffs are not recorded.

Mitigation:

- require objective, unit/scoring rule, baseline, and evidence artifact,
- use claim strength levels from `15_metrics_and_baselines.md`,
- keep optimization claims at `described` until measured.

## Risk 6: Uncertainty As Decoration

Failure mode:

The model mentions uncertainty, but uncertainty does not change prediction,
planning, safety, or action choice.

Warning signs:

- missing fields are silently filled,
- unknown state is treated as safe,
- new observations do not update predictions,
- plans are identical under high and low uncertainty.

Mitigation:

- make uncertainty part of core contracts,
- include partial-observation scenarios,
- require uncertainty to affect at least one decision or status.

## Risk 7: Collaboration As A Script

Failure mode:

Multi-agent behavior is a fixed sequence rather than shared task understanding.

Warning signs:

- actors are interchangeable,
- capabilities are ignored,
- dependencies are not represented,
- handoffs lose state,
- conflicts are detected only after failure.

Mitigation:

- represent actor capabilities and constraints,
- include dependency and conflict cases,
- require progress tracking through shared state.

## Risk 8: Frontier Claims Too Early

Failure mode:

The project claims frontier-level reasoning before broad evidence exists.

Warning signs:

- one demo is treated as frontier-comparable,
- reference sources are stale,
- no physical/virtual/collaboration spread exists,
- no adversarial uncertainty or safety cases exist.

Mitigation:

- refresh `11_source_provenance.md` before major comparison claims,
- require the minimum bar in `15_metrics_and_baselines.md`,
- keep the goal active until every completion gate is directly proven.

## Risk 9: Contracts Become Loose Dictionaries

Failure mode:

The implementation accepts arbitrary unvalidated fields, making tests pass while
model semantics remain weak.

Warning signs:

- required fields are optional without reason,
- invalid input is accepted as trusted state,
- serialization loses meaning,
- downstream code relies on untyped blobs.

Mitigation:

- validate required fields,
- make invalid observations rejected or uncertain,
- require round-trip serialization tests,
- keep contract names and meanings aligned with `05_core_contracts.md`.

## Risk 10: Evidence Ledger Drift

Failure mode:

Evidence exists in scattered logs or summaries but cannot prove specific
requirements.

Warning signs:

- results cannot be traced to a requirement,
- no critic note exists,
- limitations are missing,
- traceability status is updated without evidence artifacts.

Mitigation:

- require entries in `17_evidence_ledger.md`,
- update `13_traceability_map.md` only after evidence is inspectable,
- reject undocumented claims.

## Review Rule

Before accepting a future implementation round, check whether the change
triggers any risk in this register.

If it does, the round must either:

- include a mitigation,
- reduce the claim strength,
- update the design docs,
- or be rejected.
