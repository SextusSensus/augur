# Round 134: Solver-Ensemble Symmetry Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 7/7 gates passed**  
Evidence: `data/round-134-solver-ensemble-symmetry.json`

Round 134 runs the frozen three-program, 108-case population across six
diagnostic PyBullet settings: 50, 150, and 300 solver iterations with cone
friction disabled and enabled. The immutable simulator core is wrapped rather
than edited. Every one of 2,592 fresh-process branches acknowledges its effective
setting, and all same-sign repeats are exact.

Solver iteration count has negligible effect when cone friction is held fixed.
With cone friction enabled, the 50- and 300-iteration residuals have cosine
similarity effectively `1.0` with the canonical 150-iteration residual, norm
ratios effectively `1.0`, and RMSE differences below `0.000003`.

Friction formulation changes the conclusion. Disabling cone friction reduces
reflection RMSE from approximately `0.05031` to `0.01383–0.01523`; residual norm
falls to `27.5–30.3%` of canonical. Case-level cosine similarity falls to
`0.011–0.036`, sign agreement to about `40%`, and speed-ramp RMSE falls from
`0.08715` to `0.02248–0.02505`. The ensemble maximum/minimum RMSE ratio is
`3.639`.

The directional residual is therefore not solver-invariant physical structure.
It is epistemic uncertainty induced primarily by the numerical friction model.
The project must not train a universal asymmetric correction from it. The next
model should retain an equivariant reference mean and represent contact/solver
disagreement as calibrated predictive uncertainty.
