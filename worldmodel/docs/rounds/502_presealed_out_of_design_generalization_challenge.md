# Round 502: presealed out-of-design generalization challenge

## Result

**PASS — ABI v166, package 1.66.0.**

Round 502 evaluates a predeclared challenge set whose tuples are provably disjoint
from the sealed task × physical-regime × embodiment factorial design. Novelty is
computed from axis membership rather than trusted as an evaluator-supplied label.

## Scientific object

For each held-out tuple `h = (task, regime, embodiment)`, ABI v166 computes

```text
novelty(h) =
    1[task not in T] * TASK_BIT
  | 1[regime not in R] * REGIME_BIT
  | 1[embodiment not in B] * EMBODIMENT_BIT.
```

The computed mask must be nonzero and exactly equal the sealed declaration. Thus
every accepted challenge is outside the factorial product and false novelty labels
are rejected.

## Sealed fixture

The verifier used four challenges:

```text
novel task                 -> positive
novel physical regime      -> positive
novel embodiment           -> positive
composed novelty (all 3)   -> negative
```

The negative composed-novel result remains in canonical position 3. The audit is
complete and valid-negative; it does not convert failure into abstention or remove
the difficult challenge.

## Leakage and refusal evidence

ABI v166 rejects in-design tuples, false novelty masks, duplicate tuples, reused
factorial endpoint identities, omissions, hidden endpoints, reordered or edited
suite evidence, edited upstream coverage evidence, nonzero reserved fields, and
output aliasing. Unavailable suite evidence and insufficient output capacity are
distinct accepted abstentions. Repeated evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 8/8 gates
- native regression: `169/169` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v166 header SHA-256:
  `044B0CCF686D954F61CE67B9EADCCAABDAEB43F040289216440BC37CE93C5BAB`
- machine-readable record:
  `data/round-502-presealed-out-of-design-generalization-challenge.json`

## Claim boundary

This round proves only that one finite predeclared challenge set is disjoint and
that its results are preserved without leakage. It does not prove distribution-wide
generalization, representative environments, environmental sufficiency, general
robotics competence, safety, hardware or controller approval, policy authority, or
execution authority.

Project completion remains false.
