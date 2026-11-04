# Round 499: presealed acceptance-boundary attainment join

## Result

**PASS — ABI v163, package 1.63.0.**

Round 499 joined a prospective ABI v162 evaluation requirement to later independent
ABI v158 held-out evidence. It requires exact trial-count equality and independently
recomputes the observed binomial tail. A missed boundary remains an accepted valid
negative result rather than being hidden, reclassified, or used to alter the target.

## Scientific object

For selected prospective row `(N, C_min)` and observed held-out counts
`(N_obs, C_obs)`, the join requires

```text
N_obs = N
boundary_attained = (C_obs >= C_min).
```

ABI v163 separately recomputes

```text
P_p[X >= C_obs] <= delta
```

with exact multiprecision integer arithmetic and requires this test decision to
equal the boundary comparison. A disagreement is rejected rather than resolved in
favor of either upstream object.

## Sealed fixtures

The prospective boundary was `N=4`, `C_min=3`, floor `1/2`, delta `1/2`.

```text
positive: C_obs/N_obs = 3/4, tail = 5/16 <= 1/2, attained
negative: C_obs/N_obs = 2/4, tail = 11/16 > 1/2, not attained
```

The negative fixture came from a separate legitimate ABI v158 audit containing two
independently sealed `1/2` batches. No observed count was directly inserted into the
join request.

## Abstention and refusal evidence

ABI v163 distinguishes an unattainable selected plan row, unavailable replication
evidence, and exact-arithmetic capacity insufficiency. It rejects a legitimate but
different trial count, row or stratum substitution, edited upstream objects,
summary mismatch, nonzero reserved fields, identity mismatch, and output aliasing.
Repeated evaluation is byte deterministic.

## Verification evidence

- focused independent harness: `PASS`, 9/9 gates
- native regression: `166/166` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v163 header SHA-256:
  `E99327565244314775E8183130EB6B548D4E056E9E79A3B1A1F2560D8BBE914F`
- machine-readable record:
  `data/round-499-presealed-acceptance-boundary-attainment-join.json`

## Claim boundary

This round proves only whether one finite held-out count pair meets one presealed
exact acceptance boundary. It does not prove training success, checkpoint quality,
Bernoulli or iid sampling, population representativeness, future coverage,
transport, causality, model truth, objective validity, safety, controller authority,
hardware approval, policy authority, or execution authority.

Project completion remains false.
