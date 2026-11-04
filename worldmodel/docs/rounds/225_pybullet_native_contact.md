# Round 225: PyBullet Native Contact Semantics

Result: **FAIL**, 8/11 gates.

Five controlled regimes pass their local gates: separation for the fixed mild-
tangent case, normal impact within the characterized 0.24% bias, exact stick,
and cone-saturated opposing slip/oblique friction. Native record units, frames,
cones, replay, corruption refusal, cleanup, and nongranting behavior also pass.

The 180-case population rejects broad parity. Classification accuracy is 94.44%,
maximum normal/full impulse relative errors are `0.37235`, maximum dimensionless
surface-velocity error is `0.23431`, and native impulse changes by `0.00264 N s`
across 120/240/480 Hz. Two mechanisms cause the failure:

1. the convex product-cone objective can create normal impulse from large
   tangential demand even when normal velocity is separating, because cone
   feasibility alone does not impose normal noninteraction;
2. PyBullet's native sequential frictional solve reduces normal impulse strongly
   in high-friction/high-slip cases despite the analytical single-sphere operator
   having diagonal normal/tangent blocks.

This invalidates a broad native-parity claim and narrows Round 222: its convex
cone mechanism needs an explicit normal-contact activation condition before it is
a physical transition rule. PyBullet parity must be stratified by native solver
regime and timestep rather than assumed from free-transition operator agreement.
