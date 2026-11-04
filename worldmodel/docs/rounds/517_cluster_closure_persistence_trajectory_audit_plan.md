# Round 517 preregistration: cluster-closure persistence trajectory audit

## Objective

Determine whether verified dependence-cluster closure persists across multiple new
evaluation cycles with fresh evidence, rather than treating one successful remediation
cycle as longitudinal persistence.

## Required ABI resolution

ABI v181 will consume a presealed chronological manifest of ABI v179 closure
certificates and summaries together with their ABI v176 post-cluster certificates and
non-reuse identities. It will evaluate per-stratum consecutive closure, late
regression, recovery, and cross-cycle evidence reuse.

## Preregistered gates

1. bind every closure and post-cluster certificate/summary by exact content;
2. require strictly ordered cycle IDs and evaluation times;
3. require matching novelty strata, masks, and cluster-policy semantics across cycles;
4. require each cycle to use a distinct post-cluster and non-reuse certificate;
5. compute current and maximum consecutive closure runs exactly;
6. expose late regression after earlier closure and later recovery independently;
7. reject a sequence that repackages one closure certificate under several cycle IDs;
8. preserve parent-dataset and generator-process trajectories independently;
9. distinguish unavailable cycles from output capacity and prove deterministic output;
10. deny statistical independence, causal training effect, future persistence,
    promotion, generalization, safety, controller, hardware, and execution authority.

## Planned fixtures

A four-cycle positive control will use fresh non-reused evidence and retain closure on
both required axes in every cycle. The principal negative will close both axes, regress
on generator process in cycle three, and recover in cycle four; it must report current
closure but also a late-regression history and a shorter consecutive run. A replayed-
certificate control must be rejected even when wrapper cycle metadata differs.

## Claim boundary

Passing will prove only observed finite persistence across the sealed cycles. It will
not establish indefinite future persistence or authorize promotion by itself.
