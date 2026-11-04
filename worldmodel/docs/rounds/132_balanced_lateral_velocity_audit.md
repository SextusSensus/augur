# Round 132: Balanced Lateral-Velocity Reflection Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 7/7 gates passed**  
Evidence: `data/round-132-balanced-lateral-velocity-audit.json`

Round 132 generates fresh, exactly matched `+0.06 m/s` and `-0.06 m/s`
lateral-velocity branches. The frozen population contains three held-out
frictions, twelve geometries, fifteen reflection-closed programs, 540 matched
pairs, and 1,080 independently reset simulator branches. All initializations
are acknowledged, the child-process digest matches, and no training, selection,
or controller execution occurs.

The substrate is approximately but not exactly reflection symmetric. Aggregate
terminal reflection RMSE is `0.03164`, maximum absolute error is `0.77598`, and
realized best-program selection is reflection-equivariant in only `13.89%` of
the 36 contexts. The analytic objective itself remains exact (`0.0` error).

The asymmetry is localized to contact-rich behavior rather than passive motion.
`idle_constant` and `retract_constant` substrate RMSE are `0.00043` and
`0.00003`; `speed_ramp` reaches `0.08715` with paired realized-cost MAE
`0.45333`. Substrate RMSE also increases with friction from `0.02084` at `0.20`
to `0.04372` at `0.95`.

On this balanced population, exact group averaging improves physical RMSE from
`0.20481` to `0.20218`, normalized regret from `0.13995` to `0.10014`, and
realized selected cost from `0.42450` to `0.39127`. It makes prediction
reflection error exactly `0.0` and raises selection equivariance from `25.0%`
to `52.78%`, although mean Spearman changes from `0.38133` to `0.37267` and the
repair is not uniformly better across every friction and program.

The result supports symmetry as a useful regularizer but rejects the stronger
claim that exact reflection is the simulator's complete physical law. Round 133
must localize contact-solver and execution-order sensitivity in the asymmetric
programs before training a balanced asymmetry residual or reopening control.
