# Round 496: exact coverage-floor inversion

## Result

**PASS — ABI v160, package 1.60.0.**

Round 496 inverted the exact one-sided binomial test over one sealed, finite,
strictly ordered rational grid. The implementation returned the greatest passing
grid point while preserving the exact result at every point. It did not claim an
unrestricted real-valued confidence limit.

## Scientific object

For covered count `C`, trial count `N`, candidate floor `p = a/b`, and significance
level `delta`, ABI v160 evaluates the exact integer comparison

```text
b^N * delta_denominator * P_p[X >= C]
    <= b^N * delta_numerator
```

by constructing the binomial upper-tail numerator directly:

```text
sum from j=C to N of choose(N,j) * a^j * (b-a)^(N-j).
```

No floating-point approximation participates in the decision. The selected value
is the greatest passing member of the sealed grid, and selection is valid only when
the decisions form a monotone passing prefix followed by a failing suffix.

## Sealed fixture and independent oracle

- observations: `C = 3`, `N = 4`
- significance level: `delta = 1/2`
- sealed grid: `[1/4, 1/2, 3/4]`
- exact upper tails: `[13/256, 5/16, 189/256]`
- decisions: `[pass, pass, fail]`
- selected finite-grid floor: `1/2`

The Python harness independently reproduced the exact fractions and checked eight
gates: content binding, exact pointwise results and selection, four distinct
accepted abstentions, malformed-input refusals, byte determinism, denied claims,
package metadata, and the complete native regression suite.

## Negative and refusal evidence

The ABI accepts, records, and distinguishes abstention caused by:

1. unavailable replication evidence;
2. insufficient trials;
3. no passing grid point; and
4. insufficient exact-arithmetic capacity.

It rejects duplicate or unordered points, the wrong grid role, direction or
identity changes, summary mismatch, nonzero reserved fields, and output/input
aliasing. A no-pass result remains negative evidence and is not silently converted
to a zero floor.

## Verification evidence

- focused harness: `PASS`, 8/8 gates
- native regression: `163/163` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v160 header SHA-256:
  `7DCB89C6E9BDE145871751F5953D6C5D8A43D740A7A8E1F04D677A03D30C4EC1`
- machine-readable record:
  `data/round-496-exact-coverage-floor-inversion.json`

## Claim boundary

This round establishes only the greatest passing point on the specified sealed
finite grid for the supplied finite replication counts and significance level. It
does not establish continuous optimality, Bernoulli or iid sampling assumptions,
population representativeness, future coverage, transport, causality, model truth,
objective validity, safety, controller authority, hardware approval, policy
authority, or execution authority.

Project completion remains false.
