# Round 510 preregistration: cross-cycle evidence non-reuse audit

## Objective

Determine whether apparent multi-cycle persistence is supported by genuinely new
acquisition evidence rather than replayed sources, sessions, endpoints, or receipts.
Repeatedly repackaging the same evidence must not count as longitudinal persistence.

## Scientific object

For every cycle and novelty stratum, bind the exact evidence-unit identities that
support statistical attainment, source diversity, session diversity, and endpoint
authentication. Derive adjacent-cycle and whole-trajectory overlap counts and the
number of newly acquired units.

## Required ABI resolution

ABI v174 will consume the content-bound ABI v173 trajectory certificate and a
presealed evidence-acquisition-lineage manifest. The manifest will bind cycle,
stratum, evidence layer, source domain, session, endpoint, receipt, acquisition time,
and immutable unit identity. A preregistered reuse policy will state which identities
must be new and which stable entities may legitimately recur.

## Preregistered gates

1. bind the ABI v173 certificate/summary and every acquisition-lineage row;
2. require canonical cycle/stratum/layer ordering and cycle/time consistency;
3. compute exact unique, reused, and newly acquired unit counts;
4. distinguish permitted stable-entity recurrence from prohibited evidence replay;
5. prevent one unit from satisfying multiple independently required cycles;
6. expose replay even when certificate content IDs differ because metadata changed;
7. reject row omission, duplication, permutation, identity replacement, hidden
   threshold changes, and cross-run substitution;
8. distinguish unavailable lineage from certificate capacity;
9. reject aliases and prove byte determinism;
10. deny independence, training causality, future persistence, generalization,
    safety, and execution authority beyond the exact audited policy.

## Planned fixture

Use the four-cycle Round 509 trajectory. Provide genuinely new acquisition units for
the persistent embodiment cycles. For composed novelty, replay an earlier evidence
unit under a different certificate wrapper; ABI v174 must detect the unit-level reuse
and prevent a non-reuse-qualified persistence claim.

## Claim boundary

Passing will prove only compliance with the named finite non-reuse policy and sealed
unit identities. It will not prove statistical independence, unbiased sampling,
training causality, indefinite persistence, generalization, safety, or execution
readiness.
