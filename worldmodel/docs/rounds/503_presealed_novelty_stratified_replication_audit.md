# Round 503: presealed novelty-stratified replication audit

## Result

**PASS — ABI v167, package 1.67.0.**

Round 503 partitions verified held-out endpoints by exact novelty mask and binds
each stratum to its own prospective ABI v162 exact binomial acceptance boundary.
It prevents isolated novelty successes or pooled cross-category results from being
described as robust transfer.

## Exact statistical object

For each required novelty stratum `m`, ABI v167 preserves the observed trial count
`n_m` and success count `k_m`, then consumes a content-bound exact boundary
`b_m` computed before outcomes were aggregated:

```text
stratum_attained_m = (n_m >= required_n_m) AND (k_m >= b_m).
family_attained = AND(stratum_attained_m).
```

All significance allocations share a denominator and are summed with checked
integer arithmetic. The sum may not exceed the sealed family error budget.

## Sealed fixture

The verifier used four independent endpoints in each of four novelty strata. With
floor `1/2`, one-sided error `1/8`, and `n=4`, ABI v162 produced the exact minimum
success boundary `4` for every stratum.

```text
task-only novelty:         4/4 -> attained
regime-only novelty:       4/4 -> attained
embodiment-only novelty:   3/4 -> failed
composed-all novelty:      2/4 -> failed
```

Failure indices `[2, 3]` are preserved and the family result is valid-negative.

## Refusal evidence

ABI v167 rejects family-error overspending, duplicate or missing novelty masks,
hidden plan rows, binding-count mismatch, cross-stratum boundary substitution,
edited exact certificates, edited challenge outcomes, nonzero reserved fields, and
output aliasing. Challenge unavailability and output-capacity insufficiency are
distinct accepted abstentions. Repeated evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 8/8 gates
- native regression: `170/170` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v167 header SHA-256:
  `88E45F0D9560CE24AD9FA7835917B66A6F97ABD8EF9504A1D6737E5AD298955D`
- machine-readable record:
  `data/round-503-presealed-novelty-stratified-replication-audit.json`

## Claim boundary

This round proves exact finite-sample decisions for the named novelty strata. It
does not prove Bernoulli sampling, stochastic independence, identical distribution,
representative deployment populations, arbitrary-environment generalization,
general robotics competence, safety, or execution authority.

Project completion remains false.
