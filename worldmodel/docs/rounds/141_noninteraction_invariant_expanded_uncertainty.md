# Round 141: Noninteraction Invariant and Expanded Uncertainty

Date: 2026-08-09  
Result: **rejected; 7/8 gates passed**  
Evidence: `data/round-141-noninteraction-invariant-expanded-uncertainty.json`

Round 141 composes exact zero impulse into every certified noninteraction point
and interval, adds friction `0.15` to quantile fitting and `0.25` to disjoint
calibration, and evaluates a newly generated 4,320-row population at sealed
friction `{0.18,0.22}`. Two independent sealed regenerations are byte-identical
at SHA-256 `e6e2eb2bc1ad3a8b8d3771a5a486547268863fc4089e5607fdb3c9f2e75cb24b`.

The analytic composition succeeds completely. All 432 certified sealed rows
have point impulse, interval endpoints, and radius exactly zero, with `1.0`
impulse coverage. Source-calibration minimum coverage is `0.91389`. Feature,
certificate, composed-point, and interval-set reflection errors are exactly
zero, all physical limits hold, and child-process reproduction matches.

The learned contact uncertainty does not transfer uniformly. Friction `0.18`
reaches `0.98889` minimum coordinate coverage, but `0.22` reaches only
`0.75833`. Every cone-on solver reaches at least `0.98611`, while every cone-off
solver reaches `0.75833`. Pooled sealed minimum coverage is `0.875`, and
possible-contact coverage is `0.88862`.

The failure coincides with observable feature-support shift: mean support
distance is `3.79505` at friction `0.18` but `5.45960` at `0.22`, despite both
lying between source/calibration anchors. Round 142 must densely audit the
mechanism-identification latent and its underlying probe transition from
friction `0.15` through `0.25` across cone formulations. No further uncertainty
model should be trained until latent discontinuity is separated from downstream
physical discontinuity.

