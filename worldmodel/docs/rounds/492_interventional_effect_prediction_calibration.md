# Round 492: interventional-effect prediction calibration

## Result

PASS. ABI v156 compares transition-predicted action-versus-reference effects with
the finite matched intervention effects certified by ABI v155. Predicted effects
are reconstructed from exact transition endpoints; callers cannot supply an
unverified precomputed prediction score.

For matched stratum `g` and outcome channel `k`, the evaluator computes

\[
\widehat{\tau}^{\mathrm{predicted}}_{gk}
=Y^{\mathrm{action}}_{gk}-Y^{\mathrm{reference}}_{gk},
\qquad
e_{gk}=\widehat{\tau}^{\mathrm{observed}}_{gk}
-\widehat{\tau}^{\mathrm{predicted}}_{gk}.
\]

Every binary64 endpoint must round-trip bit-exactly through its bounded dyadic
encoding. Residuals and tolerance comparisons use exact rational arithmetic and
checked, overflow-free comparison.

The focused fixture produced:

| Evidence domain | Observed effects | Predicted effects | Residuals |
|---|---:|---:|---:|
| real | `4/1`, `6/1` | `4/1`, `6/1` | `0/1`, `0/1` |
| simulator | `4/1`, `4/1` | `4/1`, `4/1` | `0/1`, `0/1` |

All four cells passed the declared tolerance of `1/2` fixed unit. Real and
simulator evidence remain separately labeled; neither is silently transported to
the other.

## Verification

- Native C/C++ suite: 159/159 passed.
- A second focused ABI v156 rebuild passed all nine gates and exited successfully.
- Unavailable intervention evidence, incomplete correspondence, and well-formed
  out-of-tolerance calibration produce distinct accepted abstentions.
- Crossed initial state, regime, model, domain, horizon, schema, or action/reference
  identity; nonexact encodings; altered summaries; hidden identities; reserved
  fields; and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Package version 1.56.0 exposes ABI v156.
- The independently configured installed-package C example compiled, linked, and
  ran with `execution_authorized=0` and `hardware_approved=0`.
- Installed and source ABI v156 headers are byte-identical (SHA-256
  `612CFC9A87FC8505151E5E88C790DDB3FA4278D962A08C564409CF4A318F375C`).

Machine-readable evidence is in
`data/round-492-interventional-effect-prediction-calibration.json`.

## Claim boundary

Passing establishes only that the supplied model counterfactual effects match the
four finite audited intervention effects within their declared tolerance. Zero
fixture residual is not evidence of future calibration or generalization. This
round does not prove exchangeability, population transport, universal causal
identification, dynamics-model truth, objective validity, safety, hardware
approval, controller authority, or execution authority.

