# Round 493: held-out interventional residual coverage audit

## Result

PASS. ABI v157 constructs an exact split-conformal residual bound from calibration
intervention episodes and audits it on content-bound, disjoint held-out intervention
episodes. Strata are derived from pre-intervention physical context rather than
accepted as caller-selected labels.

For `alpha = 1/2` and three calibration residuals

\[
(1,2,2),\qquad
k=\left\lceil(3+1)(1-1/2)\right\rceil=2,
\]

the selected exact bound was `2/1`. Held-out residuals were `(2,4)`, so one of two
was covered and exact empirical coverage was `1/2`. The miss remained in the audit;
it was not discarded or used to retune the bound.

## Verification

- Native C/C++ suite: 160/160 passed.
- Focused ABI v157 verifier: all ten gates passed.
- Calibration and held-out episode, intervention-source, observation, state,
  upstream audit, action-transition, reference-transition, and partition lineage
  are unique and content-bound.
- Equal residual ties and arbitrary input permutations produce byte-identical
  canonical certificates.
- Real/simulator domain, assignment mechanism, physical regime, embodiment,
  action space, model version, horizon, entity, quantity, component, and unit are
  separate stratum axes and cannot be pooled to manufacture sample sufficiency.
- Unavailable ABI v156 calibration, split contamination, insufficient calibration
  rank, insufficient held-out count, and incomplete stratum correspondence return
  distinct accepted abstentions `1` through `5`.
- Duplicate or relabeled intervention identity, invalid or noncanonical `alpha`,
  altered upstream summary, reserved fields, and output aliasing reject atomically.
- Package version 1.57.0 exposes ABI v157.
- The independently configured installed-package C example compiled, linked, and
  ran with execution and hardware authority disabled.
- Installed and source ABI v157 headers are byte-identical (SHA-256
  `CDBC70859C72D11A9070ABDD30F2534FA104752D4DB47C4F5FB1AE56C59ED1AB`).

Machine-readable evidence is in
`data/round-493-held-out-interventional-residual-coverage-audit.json`.

## Claim boundary

Passing establishes only the observed coverage of the exact bound on the supplied
finite held-out episodes in the declared stratum. The observed `1/2` coverage is a
measurement, not a deployment qualification. Exchangeability, iid sampling,
guaranteed conformal or future coverage, transport to another environment or robot,
universal causal correctness, dynamics-model truth, safety, hardware approval,
controller authority, and execution authority remain unproven.

