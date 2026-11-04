# Round 224: PyBullet Impulse-Response Adapter

Result: **PASS**, 9/9 gates.

The first genuine external-engine adapter uses installed PyBullet API version
`202010061` in headless `DIRECT` mode. Twenty-seven disjoint chain, branching,
and cyclic scenes with 2, 4, and 8 contacts are instantiated as collisionless
point masses with SI units, zero gravity/damping, full state resets, and explicit
one-step force-to-impulse conversion.

PyBullet operators match analytic and local-probe backends within `8.89e-16`;
maximum demand error is `2.23e-16`. Passing the external operator into the
frictional cone solver changes impulses by at most `3.34e-16` and objectives by
`1.67e-16`. Extraction is identical at 120, 240, and 480 Hz. Rotation and body/
contact relabeling errors remain below `8.89e-16`, replay is deterministic, force/
step/reset accounting and SI metadata are exact, and every DIRECT connection is
cleaned up.

Wrong force sign, force timestep, damping, missing resets, and omitted compliance
all produce operator-mismatch abstention with no operator. Native collision solving
is deliberately disabled, so this validates PyBullet free-velocity impulse
semantics and adapter lifecycle—not its contact solver, cross-engine transfer,
sensor grounding, deformable contact, real-time latency, hardware, or deployment.
