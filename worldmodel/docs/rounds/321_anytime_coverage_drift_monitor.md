# Round 321: anytime-valid coverage-drift monitoring

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is `data/round-321-anytime-coverage-drift-monitor.json`.

## Method and evidence

For each calibration artifact and device/version/regime group, labeled bound
exceedances update a Bernoulli likelihood-ratio e-process in log space. With
nominal `alpha=0.1`, alternative `q=0.3`, and alarm level `delta=0.05`, factors
are `3.0` for an exceedance and `0.777777...` otherwise. The alarm threshold is
`log(20)=2.995732`.

- A declared in-rate sequence does not alarm.
- Sustained exceedances alarm at sequence index 2.
- Prefix/resume and replay produce identical state.
- Groups and calibration artifacts maintain independent state.
- Once alarmed, later nonexceedances cannot reset the alarm; the bound dispatch
  returns `abstained_coverage_drift_alarm`.
- Across 1,000 Bernoulli-null populations of 200 steps, 39 alarmed: empirical
  anytime false-alarm frequency `0.039`, below declared `0.05`.
- Malformed outcomes, sequence order, artifact substitution, hashes, finite work,
  and non-granting authority pass.

## Claim boundary

This establishes anytime-valid labeled exceedance monitoring under the declared
stationary Bernoulli assumptions. It cannot establish exchangeability, monitor
unlabeled errors, prove reference truth, guarantee hardware safety, or grant
authority.

