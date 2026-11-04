# Round 647 — Nonlocal Self-Contact and Frictional Dynamics Progress

Status: sealed (10/10)  
Overall research-to-product completion: 94.40%  
Actual training: 2%

## Gate 1 — Connected tetrahedral chain and nonlocal pair

The dimensioned fixture contains seven nodes and four positively oriented tetrahedra
in one connected manifold chain. Three coherently oriented interior faces and ten
boundary faces are derived from incidence. Density-volume assembly gives
`1.1666666667 m³` and `1166.6666667 kg`. The terminal boundary face `[n4,n5,n6]`
shares no node or edge with vertex `n0`: every face node is exactly two graph edges
away, outside the frozen one-edge exclusion radius. The required pair is therefore a
genuine topology-admissible nonlocal self-contact pair rather than an incident or
one-ring false positive.

All 16/16 deterministic, relocation, conservation, and fail-closed checks pass in
registered test #484. Orientation reversal, nonmanifold duplication, local-pair
substitution, predecessor tampering, and authority escalation are rejected.

Receipt: `18f0f74979d9797ee3d6d07ba2064c09658a44e14dce68cf5e6db6ad347939e2`  
Evidence: `7f7e1512f421f23ee6d0aaf308d792b4a256a79da3b6d30b60617e883abf6133`

This proves topology and dimensioned state validity only. The reference fixture is
not yet folded into proximity, and no closest-point query, swept collision, contact
response, training, hardware behavior, safety, or deployment is claimed. No product
percentage is awarded.

## Gate 2 — Robust closest-point witnesses and nonlocal candidates

A folded current configuration keeps all four tetrahedra positively oriented while
bringing `n0` within `0.02513603 m` of the terminal triangle. Complete boundary
enumeration finds exactly two topology-admissible vertex–face pairs and exactly one
pair inside the frozen `0.05 m` proximity threshold. The selected closest point lies
strictly in the triangle interior with barycentric coordinates
`[0.46440359, 0.18812231, 0.34747410]`; they are positive, sum to one, and reconstruct
the witness to `6.55e-17 m`.

The classifier exercises all three vertex, all three edge, and the face Voronoi
regions. Distance, barycentrics, and the witness transform covariantly under a proper
rigid motion. All 16/16 checks and registered tests #484–485 pass; inversion,
degeneracy, threshold/pair substitution, nonfinite input, lineage tampering, and
authority escalation fail closed.

Receipt: `689e769b6b85250276332d32a990a823f9d2c58e67232fde07b394cc8df5aa34`  
Evidence: `162f817ea05de9c6186383d389162a8c4e97c67f82d808803f86f7e8322b79ad`

This is a static geometric witness. It does not yet establish swept collision time,
contact Jacobians, response impulses, coupled dynamics, training, hardware safety,
or deployment authority.

## Gate 3 — Swept continuous collision detection

The terminal triangle undergoes a rigid linear translation while `n0` remains fixed.
Its interior barycentric witness stays constant, making distance affine and strictly
decreasing from `0.07513603 m` to `0.02513603 m` over `0.01 s`. Against the declared
`0.03 m` contact thickness, the earliest event occurs at
`0.0090272059936781 s`. A sign-changing conservative bracket is only
`2.00e-14 s` wide, and affine monotonicity proves that no earlier crossing exists.
Relative normal closing speed is `5.0 m/s`.

All four swept tetrahedra remain positively oriented, with minimum endpoint volume
`0.0202718 m³`; midpoint equality certifies affine volume evolution. A thinner
contact envelope is correctly classified as a near miss, and reversed separated
motion as receding/no-contact. Time, distance, and barycentrics are invariant under a
proper rigid coordinate transformation. All 16/16 checks and registered tests
#484–486 pass; nonrigid face motion, inversion, invalid time, pair substitution,
lineage tampering, and authority escalation fail closed.

Receipt: `8720261c01bd3ecb6bc51e0f694bd7cca4eec7985cf76f81df60902a9b981019`  
Evidence: `cfa9935102c9fffcad38599f457f7d414612806c1d13015f4a10bc6636655bb4`

This certifies collision timing for the frozen affine interior-feature sweep only.
It does not yet compute a contact Jacobian or response, handle general nonlinear
trajectories/feature changes, train a model, validate hardware, or authorize use.

## Gate 4 — Contact frame and two-sided Jacobian

At the certified impact time, the face-to-vertex separation defines the normal; the
ordered `n4→n5` edge defines the first tangent, and their cross product defines the
second. The frame is right-handed with maximum orthogonality error `2.32e-15` and is
proper-rotation covariant. The `3×21` Jacobian has exactly 36 nonzeros: one vertex
block and three negative barycentric face blocks in each row. All unrelated nodes are
exactly zero, so both sides of the moving contact—not a fictitiously static face—enter
relative velocity.

For the frozen nodal velocities, direct kinematics and matrix projection agree within
`8.89e-16 m/s` and yield contact-frame velocity
`[-5.0, 1.2, -0.7] m/s`. A central finite difference of the geometric gap agrees with
the normal Jacobian row to `2.14e-10 m/s`. Transposed frame impulse balances total
internal nodal impulse to roundoff and satisfies impulse–velocity power duality
exactly. All 16/16 checks and registered tests #484–487 pass; velocity, expected
projection, sweep, lineage, and authority attacks fail closed.

Receipt: `a429133288993ac10eda212be24fe58a0aee21f2a4419778a6c4a24c277c6bc0`  
Evidence: `df27a167443dc916b67801e7d97030d6f957f120dda0b45859e3c706ecb2db6a`

This gate supplies contact kinematics and virtual-work structure, not a response
impulse or updated state. Coulomb solving, coupled dynamics, training, hardware
safety, and deployment remain unproved.

## Gate 5 — Monolithic equality, normal, and Coulomb impulse solve

Six equality rows require `n4`, `n5`, and `n6` to retain one translational face
velocity. These reactions are solved simultaneously with one nonnegative normal
impulse and a two-dimensional circular Coulomb impulse; they materially change the
contact effective inverse mass from `0.02652388` to `0.026`. At `mu=0.2`, the
unconstrained sticking impulse lies outside the cone, so the deterministic global
angular search selects sliding.

The frame impulse is
`[192.3076923, -33.2222643, 19.3796567] N·s`. Post-impact normal speed is below
`6.4e-16 m/s`; the tangential impulse exactly saturates `mu lambda_n` and opposes the
remaining slip. Equality and stationarity residuals are `1.11e-14 m/s` and
`4.98e-14 N·s`; complementarity is `1.22e-13 N·m`, and cone residual is zero.
Friction performs `-14.97094 J`; total kinetic energy falls by `514.97094 J`, while
linear momentum is conserved to roundoff. A `mu=0.3` control correctly selects
sticking. All 16/16 checks and registered tests #484–488 pass.

Receipt: `9a4acde44367062f7f78bd719678360eff3e1ff27ad831679d44224a5294535d`  
Evidence: `1b77f37b4939fcf950cf36557c171d0419d6bfe8f0eec57ea9fca5710a2e702c`

This is an instantaneous analytical impulse projection. It does not yet combine
elastic internal forces and time integration into a complete deformable step, train
a model, establish real-time scaling, validate hardware, or authorize deployment.

## Gate 6 — Coupled implicit deformable-contact transition

At the certified impact configuration, the solver assembles exact compressible
Neo-Hookean energy, gradient, and consistent tangent for all four tetrahedra. The
backward-Euler metric `M + dt²K`, six terminal-face equality rows, nonlocal normal
constraint, and circular Coulomb impulse are solved in one KKT system at
`dt=0.0001 s`. The initial elastic energy is `2146.20871 J` and internal-force norm is
`5278.05136 N`, so elasticity is materially present rather than a zero-force wrapper.

The coupled solver remains sliding and produces impulse
`[192.3216737,-33.2278743,19.3755882] N·s`. Elasticity changes the velocity by
`0.002315 m/s` relative to the impulse-only solution. Equality and stationarity
residuals are `8.89e-16 m/s` and `1.57e-13 N·s`; the next contact gap remains zero to
roundoff, every element stays positive with minimum volume `0.0239341 m³`, and total
mechanical energy falls by `514.97372 J`. A half-stiffness control halves the internal
force and reduces the elastic change as required. All 16/16 checks and registered
tests #484–489 pass.

Receipt: `37f1a6c4b4e26d53d6d7d6409fe88b531b299a5161b3165fa77031ba1930dbf7`  
Evidence: `4725360a880918bc74e39b11ab4916414769d2363c09ab54a73919086491488d`

This is a one-step consistent-tangent analytical transition, not a general nonlinear
multi-step production solver. Solver refinement, broader uncertainty, training,
real-time scaling, hardware safety, and deployment remain unproved.

## Gate 7 — Solver convergence, complementarity, and conservation audit

The frozen transition is recomputed at `dt = [1e-4, 5e-5, 2.5e-5, 1.25e-5] s`.
Its velocity difference from the impulse-only limit decreases strictly from
`0.00231496` to `0.000289369 m/s`; the minimum observed refinement order is
`1.00000088`, exceeding the preregistered `0.999` lower bound. Contact-impulse
errors against the Gate 5 limit also decrease strictly at every halving.

All four refinements remain sliding, dissipate frictional and total mechanical
energy, preserve positive element orientation and closed contact, and satisfy the
frozen equality, stationarity, complementarity, cone, momentum, contact-gap, and
angular-search bounds. The largest stationarity residual is `3.13e-13 N·s`, the
largest momentum change is `4.66e-13 kg·m/s`, the largest angular-oracle gap is
`1.02e-8`, and the minimum element volume is `0.0239019 m³`. Schedule, order,
threshold, regime, authority, and lineage attacks fail closed. All 16/16 checks and
registered tests #484–490 pass 7/7.

Receipt: `8e56c845c073012532c5cc053500685b637ce6324b65bc823bb19c77a98541b8`  
Evidence: `2291554c14cb0ffde5efd9eb3dd2a5a5e9bcb7fd9b7b5a3a2735306da1a86139`

This is deterministic refinement evidence for one analytical fixture. It is not
mesh/geometry/material uncertainty calibration, a general nonlinear convergence
proof, learned-model training, real-time scaling, hardware safety, or deployment
authority. No product percentage is awarded.

## Gate 8 — Geometry, friction, and time-step uncertainty refinement

The compiler now recomputes two signed geometric extrema, two Coulomb-friction
extrema, and four time-step refinements under a frozen uncertainty contract. Moving
the terminal face by `[-0.001, 0.001] m` along its sweep direction produces the
certified first-contact interval
`[0.00882720599, 0.00922720599] s`. Both endpoints retain no-earlier-contact proofs,
positive swept orientation, and `2.00e-14 s` sign-changing brackets. The analytical
affine event-time prediction agrees within `1.22e-17 s`.

At friction coefficients `[0.18, 0.22]`, both independently solved responses remain
sliding and dissipative. Tangential impulse norm increases monotonically from
`34.61538` to `42.30769 N·s`, while equality, stationarity, complementarity, cone,
angular-search, and momentum bounds all remain satisfied. Four coupled time-step
runs again exhibit strictly decreasing limit errors with minimum order `1.00000088`,
negative frictional/mechanical work, positive volumes, and closed contact. All 16/16
checks pass in registered test #491; geometry, friction, schedule, order, threshold,
regime, lineage, and authority attacks fail closed.

Receipt: `6969455ed85d2281f3e4b71a9715ea31137bd4137efa30ca142bbd407162e459`  
Evidence: `2c7ca38773b16705b1bd3723bfd3b00231fbb8ffd23abc86594150add92b7e86`

These are declared analytical extrema, not sensor-derived distributions, calibrated
friction, joint probabilistic uncertainty, learned dynamics, hardware safety, or
deployment authority. No product percentage is awarded.

## Gate 9 — Unified zero-code nonvisual self-contact provider

One strict request now drives the built-in
`builtin.round647.nonlocal_self_contact` provider. It confines eight canonical input
files, validates the self-hashes and identities of Gates 1–8, and recomputes closest
points, swept collision, contact kinematics, Coulomb response, the coupled implicit
transition, solver convergence, and uncertainty extrema. Every recomputed receipt
must equal its sealed gate receipt before a result is emitted.

The output is one structured seven-node next state plus earliest-collision, coupled
contact, convergence/conservation, and uncertainty certificates. The source call,
second deterministic call, and relocated CLI all produce receipt
`ac48fe664e2c4b2d91ff7ce0de5ed5bdb0b6297cae85c82882b42347b810538b`.
No user code, callback, network, image, or video operation occurs. Traversal,
provider substitution, user-code injection, authority escalation, and evidence
tampering fail closed. All 16/16 checks pass in registered test #492.

Provider receipt: `59300b70098edf2cc749473caa56f9763c3e738bbbc02228b93f4a40ab4cc6de`  
Evidence: `a8e13817517f02effdeb854ff7bc14c35c8081d7ae8d8b0fb865e0677a23a855`

This is a zero-code analytical repository journey, not learned or calibrated model
inference, a performance/scaling claim, hardware control, safety approval, or
deployment authority. No product percentage is awarded.

## Gate 10 — Packaging, complete regression, and round seal

The frozen seal contract binds the exact identities of Gates 1–9 and the sealed
Round 646 predecessor. All nine focused harnesses replay to 144/144 checks with
stable evidence identities. A clean Release installation has byte-exact parity for
nine Python modules, nine CLIs, and nine structured templates; source and installed
functional digests agree. Strict Python compilation and the warning-as-error native
build pass.

The complete registered suite passes **492/492** with zero failures, errors, or
skips. The installed `run_unified_nonlocal_self_contact.py` journey reproduces source
receipt `ac48fe664e2c4b2d91ff7ce0de5ed5bdb0b6297cae85c82882b42347b810538b`
while preserving the nonvisual, no-training, no-hardware, no-deployment authority
boundary. All 16/16 seal checks pass.

Evidence: `8589fb44fd76127dbc6be747c71e0a1597b894415694cf2ced34a5aab6192da5`

Round 647 is sealed at 10/10 and 160/160. This seals the analytical nonlocal
self-contact implementation only. Authentic training, independent external
evaluation, simulator and hardware trials, safety approval, and deployment evidence
remain absent, so overall completion stays 94.40% and training stays 2%.
