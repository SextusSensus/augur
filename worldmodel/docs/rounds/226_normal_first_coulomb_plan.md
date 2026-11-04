# Round 226 Plan: Normal-First Coulomb Impact

Round 225 shows that the joint cone quadratic can increase normal impulse to gain
tangential dissipation. For the single sphere-plane spatial operator, replace it
with the physically ordered law:

1. `lambda_n = max(0,-v_n/A_nn)`;
2. if `lambda_n=0`, set `lambda_t=0` regardless of tangential speed;
3. otherwise `lambda_t = clip(-v_t/A_tt,-mu lambda_n,+mu lambda_n)`.

Here `A_nn=1/m` and `A_tt=1/m+r^2/I`. This separately enforces unilateral normal
noninteraction and conditional tangential maximum dissipation. The friction bound
shrinks continuously to zero as closing speed approaches zero.

Reuse Round 225's fixed regimes and deterministic 180-case population without
retuning them. Require exact zero impulse over an additional 1,000 separating
states with arbitrary tangential speed; removal of old cone normal inflation;
exact model regime classification; native classification parity; normal/full
impulse relative error at most 0.005; dimensionless surface-speed error at most
0.005; stick cancellation; slip saturation/opposition; passivity; reflection
equivariance; normalized timestep variation at most 0.003; deterministic replay;
validated records, corruption refusal, cleanup, and nongranting output.

This repairs single-contact diagonal spatial impact. It is not yet a multi-contact
normal LCP plus bounded friction solve, persistent contact, a proof for coupled
normal/tangent operators, other shapes/engines, real-time control, or hardware.
