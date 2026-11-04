# Round 497: exact coverage-floor significance sensitivity audit

## Result

**PASS — ABI v161, package 1.61.0.**

Round 497 evaluated one content-bound finite floor grid over one content-bound,
presealed family of significance levels. It preserved every exact test result and
proved the required monotonic sensitivity invariants without selecting a preferred
significance level after observing the curve.

## Mathematical object

For fixed covered count `C`, trial count `N`, and floor candidate `p`, ABI v161
evaluates

```text
P_p[X >= C] <= delta_k
```

for every sealed `delta_k`. Each comparison delegates to ABI v160's exact
multiprecision integer arithmetic; no floating-point value participates in a pass
decision. Because the delta family is strictly increasing, a passing cell at
`delta_k` must remain passing at every later delta. Consequently, the selected
finite-grid floors must be nondecreasing, with an explicit no-pass state ordered
below every selected point.

## Sealed fixture and oracle result

- observations: `C = 3`, `N = 4`
- delta family: `[1/32, 1/2, 3/4]`
- floor grid: `[1/4, 1/2, 3/4]`
- exact upper-tail row at every delta: `[13/256, 5/16, 189/256]`

The exact decision matrix was:

```text
delta 1/32: [fail, fail, fail] -> no passing point
delta 1/2:  [pass, pass, fail] -> selected floor 1/2
delta 3/4:  [pass, pass, pass] -> selected floor 3/4
```

This establishes both pointwise monotonicity across deltas and nondecreasing
selected floors for the sealed fixture.

## Negative and refusal evidence

ABI v161 distinguishes accepted abstention for unavailable replication evidence,
insufficient trials, universal no-pass, and insufficient exact-arithmetic capacity.
It rejects duplicated or unordered deltas, wrong roles, identity changes, nonzero
reserved fields, altered summaries, direction changes, and overlapping output
buffers. Repeated evaluation is byte deterministic.

## Verification evidence

- focused independent harness: `PASS`, 8/8 gates
- exact evaluated matrix: `9/9` cells
- native regression: `164/164` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v161 header SHA-256:
  `DA0A9B5AF378F8A5A10F474027099DE9ED49ECCBD8FEEFCABA0F86F4FA6338B8`
- machine-readable record:
  `data/round-497-exact-coverage-floor-significance-sensitivity.json`

## Claim boundary

This round establishes only a deterministic sensitivity curve on the supplied
finite delta family and finite floor grid. It does not choose a primary endpoint,
perform or prove multiplicity control, validate Bernoulli or iid sampling,
establish continuous optimality, population representativeness, future coverage,
transport, causality, model truth, objective validity, safety, controller authority,
hardware approval, policy authority, or execution authority.

Project completion remains false.
