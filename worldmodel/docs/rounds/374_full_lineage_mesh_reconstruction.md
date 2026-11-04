# Round 374: native full-lineage mesh reconstruction

## Result

**PASS for the preregistered ABI v42 representation hypothesis.** The native
implementation reconstructs each refined lineage from its order-zero affine set,
propagates generator identity and curvature through time, adds outward-rounded
independent slack, and records the single compatible-axis merge needed to remain within
the fixed eight-generator capacity.

This is not a claim that the resulting model is ready for robot execution. The layer is
proposal-only and grants no runtime, hardware, or execution authority.

## Mathematical result

For a predecessor cell of width $h$, ABI v42 applies

$$
\bar q^+ = \bar q + h\bar j + \tfrac12 h^2\bar k,
\qquad
\bar j^+ = \bar j + h\bar k,
$$

and propagates every affine generator $(g_q,g_j)$ as

$$
(g_q,g_j)\mapsto(g_q+h g_j,g_j).
$$

The bounded curvature axis contributes

$$
\left(\tfrac12h^2r_k,hr_k\right).
$$

Only after these correlated contributions are retained does the construction compute the
additional pure-axis radii needed to outwardly enclose the independently certified cell
intervals. If an extra pure axis would exceed eight slots, it enlarges the smallest
compatible nonnegative pure axis and records that loss of identity explicitly.

## Evidence

- native ABI/package version: 42 / 0.42.0;
- candidate cells and sets: 9 / 9;
- containment transitions certified: 7 / 7;
- threshold-usable prefixes: 4 / 9;
- maximum normalized inflation: $7.502187651193396\times10^{-9}$;
- ABI v38 baseline maximum: $2.0020937586836282\times10^{-8}$;
- maximum generator count: 8;
- compatible-axis merges: 1;
- deterministic replays: 16;
- native and C17 layout tests: 45 / 45.

The native maximum exactly reproduces the independently implemented Round 373 probe at
the declared comparison tolerance. The structured receipt is
`data/round-374-full-lineage-reconstruction.json`; the verifier is
`experiments/374_full_lineage_reconstruction_harness.py`.

## Interpretation

The earlier failure was not evidence that refined meshes inherently lose too much
information. It came from treating each cell's affine set as an independent object.
Maintaining one dynamical lineage across cells restores all seven transition
certificates and lowers the worst measured inflation by about 62.53 percent.

The reconstruction is still not fully useful under the frozen threshold: five of nine
prefixes remain above it. Therefore the next question is where the remaining inflation
originates after representation loss has been removed—not whether to silently relax the
threshold.

## Claim boundary

This round establishes one deterministic fixed-capacity native construction on the frozen
fixture. It does not establish arbitrary-system completeness, learned dynamics, sensor
understanding, contact-model correctness, convergence, WCET, hardware safety, deployment,
or execution authority.

