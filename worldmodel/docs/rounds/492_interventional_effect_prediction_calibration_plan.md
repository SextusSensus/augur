# Round 492 preregistration: interventional-effect prediction calibration

## Objective

Compare the world model's predicted action-versus-reference physical effects against
ABI v155 matched intervention effects. This tests whether counterfactual transition
differences agree with controlled observations instead of assuming that plausible
rollouts are causally calibrated.

For matched stratum `g` and outcome `k`, define

\[
e_{gk}=\widehat{\tau}^{\mathrm{observed}}_{gk}
-\widehat{\tau}^{\mathrm{predicted}}_{gk}.
\]

The evaluator will use exact rational arithmetic and declared, dimensioned tolerances.

## Preregistered gates

1. content-bind the ABI v155 intervention audit, candidate/reference transition
   hypotheses, action descriptors, outcome schema, and prediction correspondence;
2. require predicted candidate and reference transitions to share initial state,
   physical regime, embodiment, action space, horizon, dynamics-model version, and
   channel schema for each counterfactual comparison;
3. derive predicted action-minus-reference effects from transition endpoints rather
   than accepting precomputed prediction-effect scores;
4. require bit-exact bounded dyadic encodings for every binary64 endpoint used;
5. align each predicted effect only with an observed result having identical stratum,
   entity, quantity, component, unit, horizon, and evidence-domain declaration;
6. compute exact signed calibration residuals and compare their absolute values with
   declared per-channel rational tolerances using overflow-free arithmetic;
7. preserve observed effect, predicted effect, residual, tolerance, pass/fail, model
   identity, transition identities, and intervention evidence identity per cell;
8. certify finite interventional-effect calibration only when every required cell is
   aligned, intervention-qualified, and within tolerance;
9. return distinct accepted abstentions for unavailable intervention effects,
   incomplete prediction correspondence, and well-formed out-of-tolerance effects;
10. reject crossed counterfactual states, regimes, models, domains, horizons, schemas,
    units, nonexact encodings, overflow, hidden fields, altered summaries, reserved
    fields, and aliases atomically;
11. expose deterministic C17 ABI v156 while denying future calibration, population
    transport, universal causal identification, dynamics truth, objective validity,
    safety, hardware approval, and execution authority.

## Claim boundary

Passing will prove only that the supplied model counterfactual effects match the finite
audited intervention effects within declared tolerances. It will not prove that the
model remains calibrated in new states, robots, regimes, environments, or time periods,
and it will not authorize physical action.
