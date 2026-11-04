# Round 476: declared source-diversity sufficiency gate

## Result

PASS. ABI v140 applies one content-bound threshold policy conjunctively to every ABI
v139 evidence stratum. A stratum qualifies only when both its source-diversity counts
and its exact marginal/simultaneous coverage fractions meet the frozen requirements.

The focused policy requires at least two environments, two sessions, four acquisition
domains, four device/source identities, marginal coverage of 4/5, and simultaneous
coverage of 1/2. Platform diversity is explicitly optional for this fixture.

| Regime | Coverage gate | Diversity gate | Result |
|---|---|---|---|
| benign/sticking | pass | fail: one environment and one session short | abstain |
| adverse/sliding | fail: marginal and simultaneous | pass | abstain |

Thus high empirical coverage cannot erase source concentration, and diverse supplied
sources cannot erase poor coverage. All strata must qualify for collection
qualification; this collection correctly remains unqualified.

## Verification

- Native C/C++ suite: 143/143 passed.
- Focused ABI v140 verifier: all ten gates passed.
- Every individual threshold result and exact integer deficit is exposed.
- Outcome-derived policies are accepted only when explicitly exploratory, and an
  exploratory policy cannot produce a qualified result.
- Fifteen malformed-policy, zero-threshold, outcome-derived, inherited-corruption,
  reserved-field, hidden-tail, and alias attacks reject atomically.
- Inherited ABI v139 statistics and both risk rankings remain byte-preserved.
- Installed package version 1.40.0 exposes ABI v140.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v140 headers are byte-identical (SHA-256
  `8F4E8CE4D5E0C19B03D70B7F55B98AF9044A73D359624B251827CF81BB366D06`).

Machine-readable evidence is in
`data/round-476-declared-source-diversity-sufficiency-gate.json`.

## Claim boundary

This round proves only conformance to a supplied structural diversity-and-coverage
policy. It does not prove the thresholds are scientifically sufficient, sources are
independent, evidence is representative, the model generalizes, or the system is safe,
hardware-ready, or authorized to execute.

