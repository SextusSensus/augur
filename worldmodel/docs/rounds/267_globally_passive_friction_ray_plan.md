# Round 267 Plan: Globally Passive Simultaneous Friction Ray

Round 266 scales the accepted frictionless normal-impact law. Round 267 adds a
first graph-wide tangential law without claiming the full cone-constrained
maximum-dissipation solution.

First obtain Round 265's certified normal post-state `q_n`, normal impulses
`lambda_n`, and post-normal velocities `p>=0`. For each contact construct the
world point-relative velocity Jacobian `G_i` and tangent projector
`P_i=I-n_i n_i^T`. Let

`g_i=P_i G_i q_n`, `d_i=-g_i`, and `delta_q_d=M^-1 sum_i G_i^T d_i`.

All tangential impulses share one nonnegative scale `beta`, so `tau_i=beta d_i`.
Define `h=J_n delta_q_d`, `S=sum_i ||g_i||^2`, and
`K=d^T G M^-1 G^T d>=0`. Along this ray the tangential energy change is

`Delta T_t(beta)=-beta S+0.5 beta^2 K`.

Choose the unconstrained ray minimizer `beta*=S/K`, then cap it by every Coulomb
bound `mu_i lambda_n_i/||d_i||` and every normal-feasibility bound `-p_i/h_i`
where `h_i<0`. Because `0<=beta<=beta*`, tangential energy is nonpositive,
`||tau_i||<=mu_i lambda_n_i`, and `p+beta h>=0`. The complete impact remains
globally passive because both the normal and tangential stages are passive.

Preregister: zero-friction and zero-slip reductions; a decoupled single-contact
classical Coulomb reduction; random coupled graphs through eight contacts;
Coulomb, tangency, normal-feasibility, direct/analytic energy, and slip-descent
gates; explicit observation of cone-limited, normal-limited, and free ray cases;
contact/body/world equivariance; internal wrench cancellation; deterministic
replay, validation/refusal, exact normal mode accounting, and nongranting output.

This round does not claim full multidimensional maximum dissipation, independent
per-contact restitution, persistent friction, stick-slip memory, scalable large
friction graphs, collision discovery, hardware safety, or execution authority.
