# Round 650 — Embodied Multibody Action Planning Progress

Sealed at 10/10 gates. The round begins from sealed Round 649 evidence
`cf7849760ae120331058801b133162cc7789c96737355c8f8f75e9d1646a0068`.

Overall research-to-product completion remains 94.40%; actual training remains 2%.

## Gate 1 — Dimensioned actuator action injection

Two stable actuator identities expose a body-frame six-axis wrench for the rigid
sphere and three world-frame nodal-force ports for the deformable chain. Their 15
command coordinates map through a sparse full-column-rank `27 x 15` operator into
the shared multibody generalized coordinates. Commands respect declared force and
torque limits, both rigid force/torque and deformable forces are nonzero, and affine
virtual power agrees to `8.88e-16 W`.

Limit, identity, coordinate-order, authority, nonfinite, and lineage attacks fail
closed. The action is not applied to dynamics and no training, hardware dispatch,
deployment, or physical authority occurs. All 16/16 checks and registered test #511
pass.

Receipt: `610697b2440b1c0599a307f547550ec605b42840c2b71129784f859547fd60d0`  
Evidence: `62a70837ec80ca03d1860997c8d1a51d94ab8df33333c3f082560744b251a813`

## Gate 2 — Action-conditioned geometry and event timing

Reverse, hold, and forward branches start from the same multibody state and scale the
same Gate 1 command by `-1`, `0`, and `+1`. Dimensioned rigid acceleration is applied
analytically before response. Both declared contact candidates remain feature-valid,
all gap endpoints cross, and continuous roots have `2e-11 s` brackets.

The hold branch exactly recovers the Round 649 ceiling and inter-body event times.
Action produces monotonic counterfactual shifts: the ceiling event spans `1.8474 µs`
and the inter-body event spans `5.91207 µs`. Every branch remains ceiling-first with
minimum separation `0.00238475 s`. Scale, order, tolerance, authority, action, and
lineage attacks fail closed. All 16/16 checks and tests #511–512 pass 2/2.

Receipt: `f3e3a420029e36f05356036d29092d00d8528c6c3398e8da7004f7dd58ab6965`  
Evidence: `2ee1016bbd6fe555177746b0465ec6f36a8d06fbd9fd85a88e70816e7bc83799`

This gate does not yet compute contact response or a complete action-conditioned
state transition.

## Gate 3 — Two-event coupled response and complete next states

Gate 3 implements the preregistered two-event hybrid transition rather than reusing
Round 649's simultaneous-impact fixture. Each branch solves the earlier ceiling
impact, maintains the environment constraint, re-detects inter-body arrival after the
first response, solves that arrival jointly with the active ceiling contact, and
advances the complete deformable/rigid state under piecewise-constant generalized
force.

The first ceiling impact selects sticking. The coupled arrival selects environment
sliding plus inter-body sticking, falsifying inheritance of Round 649's two-sliding
regime. First-impact response moves the second event `0.674755–0.682514 ms` earlier
than its free-flight estimate. Every coupled operator retains cross-contact norm at
least `1.17896`; complementarity, Coulomb, alignment, and nondriving-friction checks
pass. Terminal contacts are nonpenetrating, all element volumes remain above
`0.166351 m³`, orientations remain unit, and all three complete next states differ.
Maximum disclosed pre-projection inter-body drift is `0.281725 mm` and remains below
the frozen `0.3 mm` bound.

All 16/16 checks and tests #511–513 pass 3/3. No physical dynamics process, training,
hardware dispatch, deployment, or actuation authority occurs.

Receipt: `9f7194fbcafe804e4281b392085579c918152a0ff7b4ce153c90400d12c5316b`  
Evidence: `5a5227f12c3c83f9449a311a22ce1d979b62c423f2b1aa16b1fafb310c0bc6c7`

## Gate 4 — Matched-action causal effect attribution

Reverse, hold, and forward are treated as structural interventions on command scale
while initial state, horizon, parameters, and solver remain byte-identical. Eight
outcome channels are decomposed into an odd action effect and an even nonlinear
interaction. Positive and negative treatment effects reconstruct from those terms
with maximum residual `2.84e-14`.

The odd action effect changes rigid position by `0.199655 mm`, rigid angular velocity
by `0.451010 rad/s`, deformable position by `3.27595 µm`, re-detected event time by
`0.923702 µs`, and coupled impulse by `0.0313344 N s`. Subtracting the free-action
displacement leaves a nonzero `0.127518 mm` contact-mediated rigid-position effect.
Nonlinear interaction is disclosed rather than folded into the direct effect.

Baseline, outcome-channel, threshold, authority, transition, and lineage attacks fail
closed. All 16/16 checks and tests #511–514 pass 4/4. The causal claim is explicitly
limited to deterministic structural interventions on one repository fixture.

Receipt: `a9afb43bec5bbbfdf0f7d838b99802f381b3461b28087327b0bb6f32d11b60b2`  
Evidence: `da03441d612cf3ae626965d9a9ecfd29a51db3733e430a14e5dcb78ea043e72b`

## Gate 5 — Physical goal, costs, and hard constraints

A dimensioned placement/velocity goal evaluates all three causal branches with seven
explicit normalized costs: position, velocity, control effort, contact impulse,
deformation, angular speed, and disclosed stabilization drift. Eight hard constraints
cover volume, both contact gaps, linear/angular speed, total impulse, pre-projection
drift, and orientation normalization.

All branches remain feasible. Advisory costs are forward `0.712932`, hold `0.935572`,
and reverse `1.440842`; position and velocity errors improve monotonically from
reverse to hold to forward while reverse/forward control effort remains symmetric.
The ranking is explicitly advisory and no action is selected.

Goal, weight, constraint, ranking-authority, and lineage attacks fail closed. All
16/16 checks and tests #511–515 pass 5/5 without training, hardware dispatch,
deployment, or physical execution authority.

Receipt: `2f2c58c35451d0edb4f09633b8776b45f70e44159f1f374274a2707dbef342e0`  
Evidence: `04c1fc2200192f9249f28b89c06519d6687e68bf324fe5d304246f4e466cf911`

## Gate 6 — Robust minimax selection with abstention

The decision layer exhaustively evaluates 32 Cartesian endpoint combinations across
declared goal-position and cost-weight intervals for each feasible action, producing
96 branch-corner evaluations. Worst-case cost ranks forward, hold, then reverse.
Forward is selected with worst-case cost `1.019979` and margin `0.297790`, satisfying
the frozen `1.2` cap and `0.05` minimum margin. A stricter `1.0`-margin control
correctly abstains.

This is bounded goal/decision uncertainty, not learned physical uncertainty. The
selection remains advisory: nothing is dispatched or physically executed. Query,
corner-policy, threshold, authority, and lineage attacks fail closed. All 16/16
checks and tests #511–516 pass 6/6.

Receipt: `ec2449fe63f2602f41de713f9bb80001cec804b4b882cfe660dac7ea0315ce76`  
Evidence: `439142fd34e786a5970a440bd5ecbb29d38060125aa10d6d276178177bd21ac6`

## Gate 7 — Fresh-state receding-horizon feedback

A strictly newer, age-bounded observation is compared with the prior selected
terminal prediction. Its `0.694065 mm` position residual forces replanning rather
than stale-plan reuse. Candidate increments are re-anchored to the fresh state and
the full 32-corner minimax evaluation is repeated for all three actions (96 rows).
The ranking changes from forward/hold/reverse to hold/forward/reverse, revising the
proposal from forward to hold with margin `0.219047`.

Only the first replanned action is proposed, and nothing is dispatched. The update is
explicitly a local branch-increment surrogate; fresh contact geometry is not claimed
as revalidated. Sequence, freshness, validity, policy, expected-revision, authority,
and lineage attacks fail closed. All 16/16 checks and tests #511–517 pass 7/7.

Receipt: `1cabb2eb11568c615e650c8867e69da03ef5b38ab0ebcd2924ccd467191e2120`  
Evidence: `c798e18fcd900341eaee73553beed5358a77059af7e9588f4c8e5dc34697a1a7`

## Gate 8 — Canonical-to-embodiment action mapping

The complete 15-coordinate canonical action library is mapped into two distinct
hardware-neutral SI embodiments: canonical axes and a proper +90-degree yaw mount.
One proper orthogonal transform is applied independently to rigid force, rigid
torque, and three nodal-force vectors for all reverse/hold/forward branches.

All six mapped records preserve dimensioned units and Euclidean group limits.
Forward and reverse remain nontrivial and sign-symmetric; inverse mapping and virtual
power both close with exactly zero reported error. The replanned hold selection is
propagated as a proposal only. Nonorthogonal, improper/reflected, selection, limit
policy, proposal-authority, and lineage attacks fail closed. All 16/16 checks and
tests #511–518 pass 8/8 without hardware dispatch or physical authority.

Receipt: `652ab83ba0fb5476cbab16b004fbee8d4c6f01f47018e498418cc0e8f622576a`  
Evidence: `c9a1c456dcaaeb7e2aaa28be37ae837c8876807ad08f55e6ce0f127926ce9bde`

## Gate 9 — Unified zero-code state-to-action provider

One confined JSON request now composes Gates 1–8 without user-authored code. The
provider verifies eight evidence files, loads nine structured inputs, replays the
complete chain, and emits an ordered eight-stage reasoning trace. It preserves the
robust forward choice, the fresh-state revision to hold, the selected yaw-mounted
embodiment proposal, and all six branch/embodiment alternatives with their units,
limits, and inverse certificates.

Path traversal, provider substitution, user-code injection, network, visual-mode,
authority, and lineage attacks fail closed. No callbacks, network requests, images,
videos, training, hardware dispatch, deployment, or physical authority are used.
All 16/16 checks and tests #511–519 pass 9/9.

Receipt: `831ed01121de6fb751b264babe7da4451d7243fa6da146c35863ef352c878dd5`  
Evidence: `3066e176bd7700a32b50ad8326ba8fed571683933fc9bd31827e4cba925510ce`

## Gate 10 — Packaging and complete regression seal

The frozen seal independently verifies all nine evidence identities and replays all
144 scientific checks. Nine Python modules, nine CLIs, and nine request templates are
byte-identical between source and a clean Release installation. The installed
zero-code provider executes from outside the source tree and reproduces receipt
`831ed01121de6fb751b264babe7da4451d7243fa6da146c35863ef352c878dd5`.

The Round 649 seal remains intact. Strict Python compilation and the native shared
library build pass. The complete 519-test pre-seal suite passes with zero failures in
`3585.29 s`, followed by registered seal test #520 passing independently in `84.25 s`.
Round 650 therefore closes at 10/10 gates and 160/160 focused/seal checks.

This seals the repository implementation round, not the complete product. Authentic
training, independent external evaluation, simulator trials, hardware trials, safety
approval, and deployment evidence remain absent. Overall completion stays 94.40%
and actual training stays 2%.

Evidence: `2477af9e31623db9db4056b87c02c1d68164ffafadf8788d2c28ba077c2161a4`
