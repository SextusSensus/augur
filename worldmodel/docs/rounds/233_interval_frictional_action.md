# Round 233: Interval Frictional Prediction and Action

Result: **FAIL**, 9/10 gates.

This round propagates bounded mass, friction, velocity, position, and force through
the exact grounded single-body Coulomb update

`v_next = soft(v + h F / m, mu h g)`.

Zero-width intervals match both the point law and the supported one-body case of
the persistent solver to `4.44e-16`. Endpoint interval evaluation contains every
corner and 10,000 sampled interior states, including 61 stick/slip mode crossings.
Recursive interval prediction contains all sampled trajectories for 80 cases over
50 steps. Wider input intervals never produce a narrower terminal-velocity
interval, and tangential reflection is exact.

The separate action layer evaluates constant-force candidates by worst-case speed
safety and worst-case terminal target cost. It selects only under strict robust
dominance; otherwise it abstains. Its selections agree with the explicit corner
oracle in all 300 decision cases, wide uncertainty produces 71 abstentions versus
9 under paired narrow uncertainty, unsafe and near-tied sets abstain, invalid
intervals fail closed, and every output remains a nongranting proposal with
`execution_authorized = false`.

The preregistered midpoint-policy ablation fails: none of 100 sampled cases makes
the midpoint-selected action violate the speed limit at an uncertainty corner.
Therefore this experiment does **not** demonstrate that midpoint planning is
unsafe on the sampled one-dimensional domain. The robust layer remains supported
by direct enclosure, oracle, dominance, and abstention tests, but its claimed
safety advantage over midpoint planning is not established here.

This is deterministic one-dimensional grounded dynamics with interval boxes. It
does not establish probability calibration, coupled or vertical contacts, sensing
latency, feedback control, actuator constraints, arbitrary tasks, real-time
operation, hardware safety, or deployment authority.
