# Round 508 preregistration: authenticated evidence-remediation closure audit

## Objective

Compare a sealed baseline ABI v171 remediation manifest with a follow-up evidence
package and prove exactly which deficits closed, remained, or regressed—without
changing the original statistical boundaries, diversity minima, authentication
requirements, or novelty strata.

## Scientific object

For every deficit dimension `d` in every novelty stratum `m`, define

```text
closed(m,d)    = max(0, baseline_deficit(m,d) - followup_deficit(m,d))
remaining(m,d) = followup_deficit(m,d)
regressed(m,d) = max(0, followup_deficit(m,d) - baseline_deficit(m,d)).
```

A stratum is closed only when every follow-up numeric deficit is zero, its dependence
policy is resolved, and the follow-up ABI v170 stratum is promotable. Family closure
requires every required stratum to close.

## Required ABI resolution

ABI v172 will consume baseline and follow-up ABI v171 certificates/summaries plus
their underlying promotion-policy and diversity-plan identities. It will require
the same novelty masks, thresholds, required layers, challenge role, and canonical
stratum positions. It will emit exact closure, remaining, and regression vectors.

## Preregistered gates

1. content-bind complete baseline and follow-up remediation evidence;
2. require identical policy, diversity-plan, novelty-mask, and stratum semantics;
3. compute exact per-dimension closed, remaining, and regressed counts;
4. preserve zero baseline rows and reject newly introduced deficits as regressions;
5. require zero follow-up deficits and positive promotion before declaring closure;
6. expose partial closure without calling the stratum closed;
7. reject threshold changes, policy weakening, stratum replacement, hidden rows,
   fabricated reductions, and cross-experiment mixing;
8. distinguish unavailable evidence from certificate capacity;
9. reject identity mismatch and output aliases and prove byte determinism;
10. deny training causality, future persistence, generalization, safety, and execution.

## Planned fixture

Use Round 507 as baseline. In the follow-up, close the embodiment novelty deficits
fully. Reduce composed novelty from `[2,2,2,1]` to `[1,1,1,0]` without closing it.
Task and regime remain zero. The family remains valid-negative. Include a regression
fixture that introduces a new deficit into a previously zero task stratum.

## Claim boundary

Passing will prove only arithmetic closure relative to unchanged sealed policies and
finite evidence packages. It will not prove that training caused the improvement,
that closure persists, or that the system is safe or ready for hardware execution.
