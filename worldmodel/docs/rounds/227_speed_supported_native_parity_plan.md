# Round 227 Plan: Speed-Supported Native Parity

Keep the Round 226 normal-first physical law frozen. Treat PyBullet's residual
normal closing speed as an engine-resolution quantity. For each timestep
`dt in {1/120,1/240,1/480} s`, use 40 source impacts to measure
`rho=|v_n^native after|` and freeze `rho_upper=1.05 max rho`. For target relative
normal error `eta=0.005`, declare native-parity support only when

`|v_n before| >= rho_upper/eta`.

Use 60 new mixed normal/stick/slip impacts per timestep for evaluation. The
physical model always returns a prediction; only the engine-comparison claim may
abstain. Require all supported normal/full impulse and dimensionless surface-speed
errors at most `eta`; all unsupported cases return no parity record; residual
speed bounded by the source upper bound; at least 50% support per timestep;
correct regimes; threshold proportionality to timestep within 1%; disjoint roles;
deterministic dispatch; invalid calibration refusal; and nongranting outputs.

This is deterministic support calibration for one PyBullet build and controlled
sphere-plane impacts. It is not a probabilistic population guarantee, a change to
physical dynamics, support for arbitrary engine settings, multi-contact parity,
another engine, real-time latency, hardware safety, or deployment authority.
