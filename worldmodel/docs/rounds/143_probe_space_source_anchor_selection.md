# Round 143: Probe-Space Source-Anchor Selection

Date: 2026-08-09  
Result: **accepted diagnostic; 7/7 gates passed**  
Evidence: `data/round-143-probe-space-source-anchor-selection.json`  
Evidence SHA-256: `c7443540ec43f53b272908c855d959985bc62449de519110b89eed6a1dab9c6b`

Round 143 consumes only the 126 immutable probe cases from Round 142. Within
each cone-friction stratum, it standardizes the concatenated 16-dimensional
mechanism fingerprint and five dimensioned probe outcomes using source-only
medians and nonzero interquartile ranges. It then applies endpoint-seeded,
lowest-friction-tie-broken farthest-first traversal until every source case is
within standardized radius `1.0` of an anchor.

Cone-off contact requires nine anchors:
`{0.15,0.18,0.185,0.19,0.195,0.20,0.22,0.23,0.25}`. Their covering radius is
`0.66944`, compared with `2.51425` for an equal-cardinality uniform-friction
baseline. Cone-on contact requires seven anchors:
`{0.15,0.185,0.19,0.20,0.215,0.235,0.25}`. Their radius is `0.98833`, compared
with `2.43504` for its uniform baseline. Anchor identities are exactly equal at
50, 150, and 300 solver iterations, and an independent process reproduces the
complete core digest `77939f97c012caed0f341cf666997008393c0678188af500f8687479a13feb86`.

This result demonstrates that equal scalar-friction spacing is inefficient for
covering intervention-response regimes. It authorizes where to acquire source
rollouts, separately by cone formulation. It does not authorize an outcome
model, uncertainty interval, controller, planning claim, or hardware transfer.

