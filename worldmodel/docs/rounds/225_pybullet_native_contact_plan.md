# Round 225 Plan: PyBullet Native Contact Semantics

Compare the Round 222 cone solution with PyBullet's native one-step sphere-plane
contact in controlled separation, normal impact, stick, slip, and oblique-impact
regimes. Use a sphere so the analytical tangential effective inverse mass includes
rotation:

`A_nn=1/m`, `A_tt=1/m+r^2/I`, with `I=(2/5)mr^2`,
`d=(-v_n,-v_t)`, and `|lambda_t|<=mu lambda_n`.

PyBullet runs in DIRECT mode with `dt=1/240 s`, zero gravity/damping/restitution,
`contactERP=0`, 100 solver iterations, sphere center exactly one radius above the
plane, and plane friction 1 so Bullet's multiplicative combined coefficient equals
the sphere's declared `mu`. Native impulse is reported force times `dt`; lateral
directions are projected into the declared tangent frame.

Exploratory characterization before preregistration found a stable native normal
impulse ratio `0.9976` for unit closing speed, unchanged by 10–1000 iterations and
zero solver residual threshold. Therefore require normal impulse relative error at
most `0.003`, full normalized impulse error at most `0.005`, and post-step velocity
error at most `0.005`; do not tune the cone solver to this engine bias.

Require exact separation, correct native/model stick-versus-slip classification,
sliding cone saturation and opposing friction direction, post-contact tangential
velocity/rotation consistency, parity across disjoint masses/radii/frictions and
incoming velocities, timestep stability at 120/240/480 Hz, deterministic replay,
contact-frame and force-to-impulse unit validation, corruption refusal with no
impulse state, connection cleanup, and nongranting outputs.

This is single-sphere, single-point, one-step parity with one engine. It does not
establish multi-contact native parity, persistent resting contact, frictional
manifold reduction, other shapes/engines, sensor grounding, real-time latency,
hardware safety, or deployment authority.
