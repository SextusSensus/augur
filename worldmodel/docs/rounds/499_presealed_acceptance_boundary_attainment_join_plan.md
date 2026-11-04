# Round 499 preregistration: presealed acceptance-boundary attainment join

## Objective

Join a prospective ABI v162 acceptance-boundary plan to later independent held-out
replication evidence, determining whether the observed covered count meets the
boundary that was fixed before evaluation. This is the next self-service pipeline
step: plan first, train externally, evaluate independently, then join without
changing the target.

## Scientific object

For one selected planned trial-count row `(N, C_min)` and one held-out replication
stratum with observed counts `(N_obs, C_obs)`, the join requires

```text
N_obs = N
C_obs >= C_min.
```

The equality of trial counts is essential: a boundary derived for one `N` cannot be
silently reused for another. A met boundary must also reproduce the exact binomial
upper-tail decision using the sealed floor and delta. A missed boundary is retained
as valid negative evidence, not converted into an abstention or success.

## Required ABI resolution

ABI v163 will consume content-bound ABI v162 plan/certificate/summary objects and
content-bound ABI v158 independent replication certificate/summary objects. The
request will select exactly one plan row and one replication stratum before the join
is evaluated. The ABI will not train, tune, select a checkpoint, or modify a target.

## Preregistered gates

1. content-bind the complete prospective plan, ABI v162 certificate and summary,
   independent replication evidence, selected row and stratum, join identities,
   provenance, and seal;
2. require an accepted attainable ABI v162 row with verified minimality and an
   accepted audited ABI v158 replication stratum;
3. require exact equality between planned and observed trial counts;
4. compare the observed covered count with the presealed minimum covered count;
5. independently reproduce the exact tail and pass/fail decision at the observed
   count using the sealed floor and delta;
6. require boundary attainment and the exact-test decision to agree;
7. preserve a missed boundary as accepted valid negative evidence;
8. reject row or stratum substitution, trial-count mismatch, edited upstream
   objects, identity mismatch, hidden fields, overflow, and aliases;
9. return distinct accepted abstentions for an unattainable selected plan row,
   unavailable replication evidence, and arithmetic-capacity insufficiency;
10. prove byte-deterministic output and deny training success, checkpoint quality,
    sampling assumptions, future coverage, transport, causality, safety, hardware,
    controller, policy, and execution authority.

## Planned fixtures

Use the Round 498 `N=4`, `C_min=3` boundary. The positive fixture will join held-out
counts `(C_obs,N_obs)=(3,4)` and must reproduce tail `5/16 <= 1/2`. A negative fixture
will use `(2,4)` and must reproduce `11/16 > 1/2` while remaining an accepted valid
negative result. Separate fixtures must reject `N_obs != 4` and any post-seal row or
stratum substitution.

## Claim boundary

Passing will prove only whether one finite held-out count pair meets one presealed
exact acceptance boundary. It will not establish general model quality, sampling
assumptions, population performance, future behavior, safe deployment, or physical
execution authority.
