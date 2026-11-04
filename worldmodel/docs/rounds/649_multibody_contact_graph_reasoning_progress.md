# Round 649 — Multi-Body Contact-Graph Reasoning Progress

Status: Gate 8 passed (8/10)  
Overall research-to-product completion: 94.40%  
Actual training: 2%

## Gate 1 — Dimensioned scene and typed contact graph

The scene contains an independently identified seven-node/four-element deformable
body, a `2 kg`, `0.1 m` rigid sphere with positive `0.008 kg m²` principal inertias,
and a moving ceiling. Two typed graph edges connect sphere→deformable-face and
sphere→environment, producing one connected three-node contact graph without
self-edges or duplicate identities.

Across `0.01 s`, the sphere/face signed gap moves from `0.20 m` to `-0.05 m`, while
the sphere/ceiling gap moves from `0.143462 m` to `-0.112201 m`. Both sphere/face
witnesses remain inside the declared triangular feature, the deformable mesh remains
positively oriented, and body-frame inertia and quaternion checks pass. Inertia,
topology, identity, lineage, authority, nonfinite, and dimensional attacks fail
closed. All 16/16 checks and registered test #502 pass.

Receipt: `4ac0c78f39f2236f1426bcf1e101f30ee64d98984512faf599808c70baa99f44`  
Evidence: `a0cd6478e0b85c394413c780b1f29620534eadb7de96f7164fdd7e9ff878b378`

This gate validates only the dimensioned scene and declared zero crossings. It does
not yet compute broad/narrow-phase candidates, event times, collision response,
dynamics, training, hardware, safety, deployment, or physical execution.

## Gate 2 — Broad-phase candidates and exact narrow-phase witnesses

The rigid sphere's endpoint centers and radius form one conservative swept AABB. It
overlaps the deformable face AABB, while the moving-plane signed-gap interval contains
zero. The broad phase therefore retains exactly the two declared contact graph edges
with zero false negatives relative to the frozen fixture.

Exact sphere–triangle closest points remain in the face interior at both endpoints.
Their barycentric reconstructions and unit contact normals satisfy the frozen
`1e-12` tolerances; the signed gap changes from `0.20 m` to `-0.05 m`. Exact
sphere–plane distance changes from `0.143462 m` to `-0.112201 m`. Candidate-set,
algorithm, authority, lineage, crossing, and tolerance attacks fail closed. All
16/16 checks pass, and registered tests #502–503 pass 2/2.

Receipt: `a848c88776949a0ffcd986b2a0034993954acdab871c47c6e949c72725d08f1f`  
Evidence: `b4c4256d89d0e574d1a73dfef22b4d031cafcaf115d417f1bef871d925f7133d`

This is bounded candidate/witness evidence for one repository fixture. Event times,
continuous collision proof, response, integration, training, hardware, safety,
deployment, and physical authority remain unproved.

## Gate 4 — Multi-body contact frames and Jacobians

At the exact simultaneous-event control, the generalized velocity contains 21
deformable-node coordinates plus rigid linear and angular velocity. Two geometry-
anchored right-handed contact frames produce a rank-six `6 x 27` stacked Jacobian
with 46 nonzero entries. The inter-body rows include all three face nodes and the
rigid sphere's angular surface velocity; the environment rows include rigid angular
motion and an affine moving-plane velocity bias.

Direct point kinematics and matrix evaluation agree to `1.01e-15 m/s`. Transposed
contact impulses satisfy affine body-plus-environment virtual-power duality to
`2.84e-14 W`. A proper rotation of the entire scene preserves contact components to
`1.63e-14 m/s` and rotates generalized impulses consistently. The initial fixed-axis
tangent construction was rejected because it was not covariant; the accepted frames
use physical geometry anchors. Order, rotation, authority, and lineage attacks fail
closed. All 16/16 checks and registered tests #502–505 pass 4/4.

Receipt: `9d3cdf191792f0b89b2e2ee8daff1eead90866da32cbd7fc441826fc6394fd4f`  
Evidence: `9a501bb5f1a8dbb4215574fb5002293ed8eb35c542f57c31f3bc0090258cf61a`

This gate certifies contact kinematics only. It does not build the coupled effective
mass/Delassus operator, solve impulses, integrate state, train a model, validate
hardware, approve safety/deployment, or authorize physical execution.

## Gate 5 — Coupled effective metric and Delassus operator

The 27-coordinate effective metric combines `1166.6667 kg` of dimensioned deformable
nodal mass, a 15-edge isotropic elastic graph tangent at `0.001 s`, the sphere's
`2 kg` translational mass, and all three `0.008 kg m²` rotational inertias. Its
minimum eigenvalue is `0.008` and it is symmetric to machine precision.

Projection through Gate 4 yields a symmetric positive-definite `6 x 6` Delassus
operator with minimum eigenvalue `9.00744e-4 kg^-1`. The environment/inter-body
cross block has Frobenius norm `1.17896 kg^-1`; deleting it changes the frozen probe
response by `1.34621 m/s`. Suppressing the rigid angular inverse-inertia block changes
the operator by `3.22749 kg^-1`, proving material rotational coupling. Contact-space
and generalized mass-metric quadratic forms agree exactly. Step, threshold,
authority, and lineage attacks fail closed. All 16/16 checks and registered tests
#502–506 pass 5/5.

Receipt: `f2b956207a6374bf6539cc2b5b92809b5923f935e4951079898ccdc3606229e6`  
Evidence: `1ef53fe3036d4c641b1d7b0caf52d10c8f6a698b50995cbf2f18acbb348b4310`

This certifies operator-level coupling only. It does not solve normal/frictional
response, advance state, train a model, validate hardware, approve safety/deployment,
or authorize physical execution.

## Gate 6 — Monolithic normal/Coulomb response with angular impulse

Both unilateral normals and both circular Coulomb disks are solved together through
the full Gate 5 operator. The preregistered ceiling-sliding/inter-body-sticking
hypothesis was falsified: shared rigid-body coupling makes both contacts slide. The
implementation preserves that finding rather than changing friction to force the
expected regime. A joint two-angle stationarity solve replaces coordinate refinement
and reduces maximum-dissipation alignment residuals below `4.68e-15`.

Both normal impulses are positive and both post-impact normal speeds close to zero.
Normal complementarity residual is `4.43e-12 N m`, cone residual is `1.42e-14 N s`,
and total friction work is `-5819.48 J`. One impulse produces `1.08975 m/s`
deformable velocity-change norm plus a large, explicit rigid linear and angular
response; no sequential overwrite occurs. Regime, friction, authority, and lineage
attacks fail closed. All 16/16 checks and registered tests #502–507 pass 6/6.

Receipt: `f905185d85924e08966434a434dc9178e45c675b454da08f75b8ffd0814c4155`  
Evidence: `7cf385ee45477369170b06d4588df0ba88b510b9cd694a283bdfd91bfe2f9f06`

This is one analytical impact response. It does not yet integrate the multi-body
state, establish lifecycle/refinement evidence, train a model, validate hardware,
approve safety/deployment, or authorize physical execution.

## Gate 7 — Event-driven implicit multi-body transition

The Gate 6 impulse is applied exactly once at the exact-tie event `0.008 s`. Two
`0.001 s` backward-Euler graph-elastic substeps advance all seven deformable nodes to
the `0.01 s` horizon. The rigid sphere advances under its post-impact linear and
spatial angular velocity, with orientation integrated by an exponential-map unit
quaternion.

The terminal ceiling gap is `8.33e-17 m`, so that contact persists. Tangential motion
releases the sphere/deformable-face pair to a positive `38.43 micrometers` gap while
its closest point remains in the face interior. Minimum tetrahedral volume is
`0.166382 m³`, quaternion norm error is zero, post-event total linear-momentum drift
is `6.03e-14 kg m/s`, and deformable implicit energy never increases. Schedule, gap,
integrator, authority, and lineage attacks fail closed. All 16/16 checks and
registered tests #502–508 pass 7/7.

Receipt: `85d56c2ad25de85d6dde31aab319da8a7483a6a5ddce7f849e31796a66121eac`  
Evidence: `5d33a0423f50e958fe6c35a6e5d5232623d674c5e62813d06fceac1b47b99ca9`

This remains one analytical transition with a linear graph-elastic deformable model.
General lifecycle/no-Zeno behavior, uncertainty/refinement, training, hardware,
safety, deployment, and physical authority remain unproved.

## Gate 8 — Persistent identity, lifecycle, and no-Zeno audit

Stable body and contact endpoints are carried from the pre-event state through the
event and terminal transition. Both positive-gap contacts begin inactive, then create
simultaneously at `0.008 s`; the two creations are coalesced into one event group.
At `0.01 s`, the ceiling edge remains persistent within gap and normal-speed
tolerances, while the sphere/face edge exceeds both the `20 micrometer` gap and
`0.02 m/s` separating-speed release thresholds.

The ceiling has one transition and remains active. The inter-body edge has exactly
two transitions and releases after `0.002 s`. Minimum dwell and distinct-event
separation are both `0.002 s`, above the frozen `0.0015 s` limit. The finite
transition bound holds and no Zeno sequence is detected. Release, dwell, active-set,
authority, and lineage attacks fail closed. All 16/16 checks and registered tests
#502–509 pass 8/8.

Receipt: `814ab76259977672fcf0b5eb1bbc09cbe750ac13e00d6ec75453ab86012c7204`  
Evidence: `b51bc33a6ef46f1bc5d085544a60f1feca031876c8e343389e001f98ee97764c`

This is a finite audit of one analytical trajectory, not a proof of general hybrid
completeness. Uncertainty/refinement, unified provider delivery, training, hardware,
safety, deployment, and physical authority remain unproved.

## Gate 9 — Uncertainty, refinement, and unified zero-code provider

Bounded radius uncertainty preserves strict environment-first event order across
`[0.0055722534, 0.0056504816] s` versus `[0.00796, 0.00804] s`. All four declared
mass/inertia corners retain a positive coupled Delassus operator, with minimum
eigenvalue `0.000900703 kg^-1` and minimum cross-contact block norm
`1.10993 kg^-1`. Refinement levels 1, 2, 4, and 8 strictly reduce exact-flow error,
with minimum observed order `1.05649`.

One JSON request now drives a platform-owned provider through all eight prior
scientific stages and returns the structured terminal state and nested receipts.
It executes no user code, callbacks, network, visual processing, training, hardware,
deployment, or actuation. Relocation and tamper controls fail closed. All 16/16 Gate
9 checks and registered tests #502–510 pass 9/9.

Receipt: `3cef307eb3f8c50487fbd51792202061e26d598a9a7dca62abce6a0dcad86780`  
Evidence: `e81fdfe57bd98112b1df631c57e9b8e1fdd732c9a1afcc475e216de1568eef9f`

This is still repository-fixture evidence. Authentic training, independent external
evaluation, simulator and hardware trials, safety approval, deployment, and physical
authority remained unproved before the packaging seal.

## Gate 10 — Packaging and complete regression seal

The frozen contract binds all nine exact Gate 1–9 evidence identities and the sealed
Round 648 predecessor. All nine scientific modules, nine command-line entry points,
and nine Round 649 templates install byte-exactly. Source and installed module-tree
digests match, strict Python compilation and the warning-as-error Release native build
pass, and the installed unified zero-code journey reproduces the Gate 9 receipt.

All nine focused harnesses replay 144/144 checks without changing their evidence
identities. The complete registered suite passes 510/510 with zero failures, errors,
or skips in 3496.38 seconds. All 16/16 seal checks pass.

Seal evidence: `cf7849760ae120331058801b133162cc7789c96737355c8f8f75e9d1646a0068`

Round 649 is sealed at 10/10. This closes the implementation round only. Overall
research-to-product completion remains 94.40% and actual training remains 2% because
authentic external training, independent evaluation, simulator trials, hardware
trials, safety approval, deployment approval, and physical execution authority remain
absent.

## Gate 3 — Continuous event order and simultaneous-event policy

Feature-persistent affine signed-gap roots place the moving-ceiling event at
`0.0056113675 s` and sphere/deformable-face contact at exactly `0.008 s`. Both roots
have sign-changing brackets narrower than `2e-12 s`, remain inside the `0.01 s`
horizon, and carry no-earlier-root certificates. The ceiling is first by
`0.0023886325 s`, exceeding the frozen `0.002 s` separation margin.

A derived ceiling endpoint moves its root to the exact inter-body event time. The
control deliberately supplies the two contacts in reverse order; the frozen
lexicographic policy restores environment then inter-body with absolute timing delta
`3.47e-18 s`. Order, margin, authority, lineage, crossing, and tolerance attacks fail
closed. All 16/16 checks and registered tests #502–504 pass 3/3.

Receipt: `4a310f043bbb1d22c56a7f964546c5b696087683091e62ba24d0255fa03ac615`  
Evidence: `9744ccbb55a13d5704a5471fc6891f674a2ec02b8615b4353259c5c8dcfd3a9f`

This gate computes continuous event timing and deterministic order only. Contact
Jacobians, angular impulse, response, integration, training, hardware, safety,
deployment, and physical authority remain unproved.
