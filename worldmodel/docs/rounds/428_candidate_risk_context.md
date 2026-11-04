# Round 428: candidate risk context

## Result

**PASS after preregistration correction.** The originally proposed direct risk comparator
was rejected before implementation because ABI v91 lacked candidate, embodiment,
action-space, objective, and constraint-semantics identities. Logical ABI v92 repairs the
witness chain by binding one risk certificate to its validated ABI v67 physical tree and
explicit comparison semantics.

## Derived and supplied context

Candidate, embodiment, action-space, clock-domain, tree provenance, and tree identity are
derived from the validated physical tree. Objective and constraint-semantics identities
are explicit nonzero inputs and must be distinct. The complete ABI v91 risk and canonical
ABI v87 tree identities are bound.

## Evidence

- all physical/candidate context fields reproduce the tree exactly;
- repeated independent validation produces identical receipts;
- stale risk/tree identities, mismatched tree IDs, zero/equal semantic identities, and
  physically abstaining trees reject atomically;
- comparison, policy, safety, runtime, hardware, and execution authority remain false;
- package 0.92 exports C17 ABI v92 and the native suite passes 95/95.

Verifier: `experiments/428_candidate_risk_context_harness.py`. Receipts:
`data/round-428-risk-comparison-witness-audit.json` and
`data/round-428-candidate-risk-context.json`.

## Claim boundary

This proves a complete context for one supplied candidate risk. It does not compare two
candidates, calibrate predictions, train a policy, or command a robot.
