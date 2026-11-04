# Round 258: State-Derived Frictionless Pair Collision Impulse

Result: **PASS**, 10/10 gates.

The model now derives a two-body point-impact impulse from body states, full
inertias, contact point, oriented normal, and restitution. Effective inverse mass
includes both translational and moment-arm rotational response. Approaching
contacts satisfy Newton restitution and passive kinetic change; separating
contacts return exact zero.

Across 1,000 cases, 532 impacts have maximum restitution residual `2.66e-15` and
zero positive energy change; 468 separations are exact. Central analytic impact,
Newton-third-law provenance, pair reversal, world/body frames, origin translation,
common mass/inertia scaling, replay, refusal, and nongranting gates pass.

The contact point and normal are supplied at impact. Collision-event detection,
frictional impact, persistent constraints, learned action selection, hardware
safety, and execution authority remain unsupported.
