# Round 487: candidate-scenario transition-hypothesis binding

## Result

PASS. ABI v151 gives every active minimax loss cell an explicit, dimensioned physical
transition hypothesis. It content-binds the ABI v150 coverage audit, ABI v148 current
action, ABI v149 loss matrix, ABI v127 physical-state snapshot, candidate action
catalog, and each candidate-scenario hypothesis.

The focused fixture contains:

| Quantity | Value |
|---|---:|
| candidates | 3 |
| scenarios | 3 |
| required transition cells | 9 |
| validated transition cells | 9 |
| predicted channels per transition | 18 |

Each hypothesis binds a candidate, scenario, evidence-backed regime, current-state
identity, typed action descriptor, embodiment, action space, dynamics-model lineage,
canonical rational horizon, and predicted next-state intervals. The output preserves
the complete `candidate × scenario` matrix of hypothesis content identities.

## Verification

- Native C/C++ suite: 154/154 passed.
- Focused ABI v151 verifier: all nine gates passed.
- Incomplete cells, unavailable scenario coverage, unavailable current state, and
  action/state dimensional incompatibility produce distinct accepted abstentions.
- Duplicate cells, crossed regimes, noncanonical horizons, nonfinite or inverted
  intervals, changed units, altered summaries, hidden catalog entries, crossed
  identities, reserved fields, and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Package version 1.51.0 exposes ABI v151.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v151 headers are byte-identical (SHA-256
  `71743AEFFB68446876BF3537C6893B51509006021FE88A12A43340D8D918873E`).

Machine-readable evidence is in
`data/round-487-candidate-scenario-transition-hypothesis-binding.json`.

## Claim boundary

Passing proves semantic completeness and exact lineage for the supplied finite
transition hypotheses. It does not prove dynamics-model truth, rollout calibration,
loss correctness, causal identification, real-world regime completeness, safety, or
execution authority.

