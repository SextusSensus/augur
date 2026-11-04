# Round 260 Plan: Full-Coupling Frictional Pair Impact

Round 258 is frictionless. Round 260 preregisters one frictional pair impact with
the full `3x3` contact mobility, including normal/tangent coupling.

Construct world mobility from both bodies,

`W_w=(1/m_a+1/m_b)I-hat(r_a)I_wa^-1 hat(r_a)
                         -hat(r_b)I_wb^-1 hat(r_b)`,

and transform it into an orthonormal right-handed contact frame. For approaching
normal velocity `u_n<0`, restitution requires

`W_nn lambda_n+W_nt lambda_t=d=-(1+e)u_n`.

Eliminate `lambda_n=(d-W_nt lambda_t)/W_nn`. The reduced tangential objective has
SPD Hessian `S=W_tt-W_tn W_nt/W_nn` and linear term
`g=u_t-W_tn u_n/W_nn`. Coulomb feasibility becomes

`||lambda_t||+c^T lambda_t<=r`,

where `c=mu W_nt^T/W_nn` and `r=mu d/W_nn`. If `||c||>=1`, abstain with no
impulse: the restitution plane/friction cone section is not bounded by this
sufficient nonparadox condition. Otherwise test the unconstrained minimizer for
stick. For slip, parameterize the boundary by unit direction `z(theta)` and
`lambda_t=r z/(1+c^T z)`, then minimize the reduced quadratic using a dense
global angular scan followed by deterministic golden refinement.

Preregister frictionless and block-orthogonal reductions, 1,000 random supported
full-coupling impacts, restitution, Coulomb feasibility, passivity, independent
dense-boundary objective agreement, observed stick/slip/separation, contact-frame
rotation, pair reversal and world-frame equivariance, mass/inertia scaling,
paradox/no-state abstention, replay/refusal/work accounting, and nongranting
authority. Simultaneous multi-contact impact and event detection are outside this
round.
