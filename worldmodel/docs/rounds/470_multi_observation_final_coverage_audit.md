# Round 470: multi-observation final-coverage audit

## Result

PASS. ABI v134 aggregates a finite canonical collection of ABI v133 final-partition
audits while pairing every audit with its exact final-timing receipt. It preserves one
shared calibration identity, raw calibration-collection identity, physical schema,
embodiment, action space, clock domain and scale, horizon, and three-way partition
lineage.

The focused collection contains three unique final observations and 17 continuous
channels per observation. Exact channel-level totals are

\[
N_c=34,\qquad N_p=3,\qquad N_d=14,
\]

so marginal empirical containment is

\[
\widehat C_{\mathrm{marginal}}=\frac{34}{51}=\frac23.
\]

Only one observation contains all 17 continuous channels, so observation-level
simultaneous empirical containment is

\[
\widehat C_{\mathrm{simultaneous}}=\frac13.
\]

The two quantities have separate counts, denominators, reduced fractions, and floating
representations. ABI v134 cannot silently substitute the larger marginal frequency for
the stricter whole-observation frequency.

## Evidence discipline

- Inputs are strictly ordered by final-audit content identity.
- Duplicate audit identities and duplicate final-observation identities reject.
- Each ABI v133 input must already contain verified calibration non-reuse and collection
  matching; ABI v134 independently validates its internal relation counts and errors.
- Every paired timing receipt is content-bound and must reproduce the final partition,
  prediction identity, clock, anchor, observation tick, scale, and exact horizon.
- Mixed calibration lineage, schema, embodiment, action space, clock scale, horizon, or
  fitting/calibration/final partitions reject rather than being pooled.
- Malformed counts, forged relations, nonfinite errors, hidden tails, reserved fields,
  and aliases reject atomically.

## Verification

- Native C/C++ suite: 137/137 passed.
- Focused ABI v134 verifier: all nine gates passed.
- Exact result: 34/51 marginal and 1/3 simultaneous containment; three partial, 14
  disjoint, one discrete match, and two discrete mismatches.
- Twenty-two adversarial refusal cases preserve both output buffers.
- Installed package version 1.34.0 exposes ABI v134 to a strict C17 consumer.
- Installed and source ABI v134 headers are byte-identical (SHA-256
  `008919EE65D1C3EC7CBD96407B7412AA7F7EE30ABCEA41ED8D3A06C776CB40B3`).

Machine-readable evidence is in
`data/round-470-multi-observation-final-coverage-audit.json`.

## Claim boundary

These are exact descriptive frequencies over three supplied observations. They do not
prove exchangeability, provide a confidence interval, establish future coverage,
guarantee robustness under distribution shift, identify causal dynamics, establish
model adequacy, or authorize safety, hardware, policy, or execution behavior.
