# Round 511 preregistration: non-reuse-qualified persistent promotion gate

## Objective

Compose authenticated finite persistence and acquisition-unit non-reuse into one
fail-closed promotion decision. A stratum must not be promoted because it passed only
one of the two requirements.

## Required ABI resolution

ABI v175 will consume content-bound ABI v173 persistence and ABI v174 non-reuse
certificates plus summaries, together with a presealed promotion policy. For each
novelty stratum it will require persistent closure, non-reuse policy satisfaction,
non-reuse-qualified persistence, no late regression, and every required layer.

The output is evidence-promotion eligibility only. It is not a motor command,
controller authorization, safety certificate, or deployment approval.

## Preregistered gates

1. bind both upstream certificates and summaries by exact content identity;
2. bind unchanged trajectory, novelty masks, stratum ordering, and policy semantics;
3. compute each blocker bit independently and preserve simultaneous blockers;
4. promote only the exact conjunction of persistence and non-reuse qualification;
5. expose the replayed composed stratum as blocked even under wrapper changes;
6. expose late regression separately from acquisition replay;
7. reject omission, permutation, policy relaxation, identity substitution, and
   cross-run evidence;
8. distinguish upstream-unavailable evidence from output capacity;
9. reject aliases and prove byte determinism;
10. deny independence, training causality, future persistence, generalization,
    safety, controller, hardware, runtime, and execution authority.

## Planned fixture

Use Round 510 evidence. Task, regime, and embodiment should be eligible. Composed
novelty must carry both the Round 509 persistence/regression blocker and the Round 510
non-reuse blocker. Family promotion remains negative.

## Claim boundary

Passing will prove only exact finite evidence-promotion eligibility under the named
sealed policies. It will not prove statistical independence, causal training effect,
future behavior, generalization, safety, or execution readiness.
