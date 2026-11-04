# Round 164: Candidate-Blind Stratified Evaluation

Date: 2026-08-10  
Decision: accepted, 9/9 gates  
Training calls: 0

## Result

A frozen protocol separately stratifies the 126-record future test by mechanism,
realized contact regime, and rollout depth. Minimum support is 15; intersections
are excluded because this test cannot support them. The shareable report carries
no candidate, checkpoint, or submission identifier. A separately hashed private
lineage binds those identities to the report.

Population accounting is exact: mechanisms contain 63/63 records, contact and
noncontact contain 36/90, and each of nine depths contains 14. Mechanism and
contact metrics are therefore reportable. All depth cells are disclosed but
their metrics are null because support 14 is below 15.

## Localized-failure experiment

The reference candidate adds exactly 0.1 m object-position error to one damping
mechanism and none to the other. Aggregate RMSE is 0.070710678 m, while mechanism
RMSEs are 0 and 0.1 m. The failing subgroup error is 1.414 times the aggregate,
demonstrating concretely that aggregation conceals localized physical failure.

## Evidence and boundary

- result: 9/9; training calls: 0;
- candidate-blind report fields containing private identity: 0;
- identical predictions under two private candidates: byte-identical reports
  and distinct private lineages;
- protocol mutation, overwrite, and report tampering: rejected;
- generated report and lineage: Draft 2020-12 schema-valid;
- R154-R164 regressions: passed.

The minimum count is an infrastructure guard, not a statistical power proof.
Realized-contact labels are evaluation-only, and the source remains an
analytical two-mechanism fixture. No learned-model, simulation, hardware, or
safety claim follows.

Round 165 should expand independently grouped future-test programs so every
depth clears the frozen support rule, then add causal-group-aware uncertainty
intervals without candidate selection or refitting.
