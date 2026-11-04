# Round 506 preregistration: authenticated novelty-evidence promotion gate

## Objective

Compose the ABI v167 exact statistical result, ABI v168 source-diversity result,
and ABI v169 trust-relative authentication result into one fail-closed evidence
promotion decision. No company integration may treat one successful layer as a
substitute for the other required layers.

## Scientific object

For every required novelty stratum `m`, define

```text
promotable_m =
    exact_statistical_boundary_attained_m
AND source_diversity_attained_m
AND every_endpoint_authenticated_m.

family_promotable = AND(promotable_m).
```

All three upstream certificates must refer to the same ABI v166 challenge identity,
the same novelty masks, and the same endpoint/stratum counts. Negative upstream
results remain negative; they cannot be replaced by an abstention or omitted.

## Required ABI resolution

ABI v170 will consume content-bound ABI v166, v167, v168, and v169 certificates and
summaries plus a sealed promotion policy naming required novelty masks and required
layers. It will expose one canonical per-stratum conjunction and exact blocker bits:

```text
STATISTICAL_BOUNDARY | SOURCE_DIVERSITY | AUTHENTICATION.
```

## Preregistered gates

1. bind every upstream certificate, summary, challenge ID, audit ID, policy identity,
   provenance value, and seal;
2. require exact novelty-mask and stratum-count agreement across ABI v167-v169;
3. require ABI v169 endpoint counts to match the authenticated source manifest;
4. compute each required layer conjunction without weakening negative evidence;
5. expose exact blocker bits and preserve every failed stratum;
6. require all policy-named strata exactly once in canonical order;
7. reject cross-experiment certificate mixing, omitted strata, result substitution,
   policy weakening, hidden rows, and post-seal edits;
8. distinguish unavailable upstream evidence from certificate capacity;
9. reject identity mismatch and output aliases and prove byte determinism;
10. deny arbitrary-environment generalization, general robotics competence, physical
    truth, safety, controller/hardware approval, and execution authority.

## Planned fixture

Compose Rounds 503-505. Task and regime strata pass all three layers. Embodiment
novelty fails the statistical, diversity, and authentication layers. Composed
novelty fails all three layers. Preserve exact blocker masks and produce a valid-
negative family promotion result. Test mixing one certificate from another run,
dropping authentication from policy, and replacing a failed stratum.

## Claim boundary

Passing establishes only a fail-closed promotion decision for the named finite
evidence package. Even a positive promotion would not prove open-world competence,
physical truth, safety, or permission to actuate hardware.
