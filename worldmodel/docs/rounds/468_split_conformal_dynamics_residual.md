# Round 468: split-conformal dynamics residual inflation

## Result

PASS. ABI v132 computes per-channel split-conformal residual radii from raw ABI v130
calibration audits and applies them to a new ABI v129 interval prediction. Fitting,
calibration, and future-evaluation partitions are distinct and content-bound.

For each continuous channel and calibration example, the nonconformity score is

\[
r_i=\max\left(0,\widehat l_i-l_i,\;u_i-\widehat u_i\right).
\]

With (n=3) calibration examples and (alpha=1/4), ABI v132 computes

\[
k=\left\lceil(n+1)(1-\alpha)\right\rceil
=\left\lceil4\cdot\frac34\right\rceil=3.
\]

The third ordered score is therefore the radius for each of the 17 continuous
channels. Lower endpoints are expanded toward negative infinity and upper endpoints
toward positive infinity with directed `nextafter` rounding. Binary contact state is
copied as a discrete interval with no continuous residual radius.

## Evidence discipline

- Prediction, partition policy, every calibration audit, and every timing receipt are
  independently content-bound.
- Calibration audits use a canonical content order and duplicate observations reject.
- Their training/evaluation partitions must equal the declared fitting/calibration
  partitions; the reserved final-evaluation partition must differ from both.
- Physical schema, units, embodiment, action space, clock domain and scale, and exact
  horizon must match the prediction.
- If the requested finite-sample rank exceeds the available calibration count, the
  operation refuses rather than extrapolating a quantile.
- Partition reuse, crossed identities, noncanonical alpha, nonfinite or overflowing
  interval arithmetic, hidden tails, reserved fields, and aliases reject atomically.

## Verification

- Native C/C++ suite: 135/135 passed.
- Focused ABI v132 verifier: all ten gates passed.
- All 17 continuous radii equal independently recomputed order statistics.
- Twenty-five adversarial refusal cases preserve both output buffers.
- Installed package version 1.32.0 exposes ABI v132 to a strict C17 consumer.
- Installed and source ABI v132 headers are byte-identical (SHA-256
  `35BBCB3D7C72CB79CDD54C8ECA7664B0FEE6229F1A3A5F6E6BCE05F57A2CDB5D`).

Machine-readable evidence is in
`data/round-468-split-conformal-dynamics-residual.json`.

## Claim boundary

The split-conformal calculation is correct for the supplied finite calibration set.
The certificate records that exchangeability is assumed, but it does not claim that
exchangeability was observed or proven in the physical data. Consequently it does not
establish future marginal coverage by evidence alone, simultaneous multichannel
coverage, robustness to distribution shift, causal identification, model adequacy,
safety, hardware readiness, or execution authority.
