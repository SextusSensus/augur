# Round 491: matched physical-intervention effect audit

## Result

PASS. ABI v155 adds finite-sample intervention evidence to the physical-reasoning
stack without treating model-generated counterfactuals as causal observations. It
computes exact action-minus-reference effects within declared pre-treatment matched
strata:

\[
\widehat{\tau}_{gk}=\overline{Y}^{\mathrm{action}}_{gk}
-\overline{Y}^{\mathrm{reference}}_{gk}.
\]

All outcomes use bounded fixed-point integers. Group sums, mean denominators, effect
subtraction, and canonical reduction use checked integer arithmetic.

The focused fixture produced:

| Stratum | Assignment | Evidence domain | Channel effects |
|---|---|---|---:|
| 10 | randomized | real | `4/1`, `6/1` |
| 20 | externally controlled | simulator | `4/1`, `4/1` |

The domains remain separate. Because the combined audit contains both real and
simulator strata, it does not assert that the entire audit is a real-world effect or
that the entire audit is a simulator effect.

## Verification

- Native C/C++ suite: 158/158 passed.
- Focused ABI v155 verifier: all nine gates passed.
- Insufficient counts, observational assignment, and unavailable grounded proposal
  produce distinct accepted abstentions.
- Post-treatment matching, crossed action identity, duplicate episodes or sources,
  evaluation-partition reuse, crossed horizon, out-of-range fixed values, altered
  summaries, hidden identities, reserved fields, and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Package version 1.55.0 exposes ABI v155.
- The independently configured installed-package C example compiled, linked, and ran.
- Installed and source ABI v155 headers are byte-identical (SHA-256
  `D68734C69AB27F273C1C3FB3BAC1DAC21850C1413B2C8F86A9138CBD376D4833`).

Machine-readable evidence is in
`data/round-491-matched-physical-intervention-effect-audit.json`.

## Claim boundary

Passing establishes finite matched effects only within the audited strata, outcomes,
assignment mechanisms, and explicitly labeled evidence domains. It does not prove
population transport, absence of unmeasured confounding, dynamics-model truth,
objective validity, universal physical causality, safety, or execution authority.

