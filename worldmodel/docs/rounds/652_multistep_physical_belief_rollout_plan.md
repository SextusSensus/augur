# Round 652 — Multi-Step Physical Belief Rollout

Status: sealed on 2026-08-21.

Current progress: Gates 1–10 pass 160/160 frozen checks in registered tests #531–540.

## Purpose

Round 651 sealed complete fresh-state physical revalidation for one receding-horizon
step. Round 652 extends that reasoning boundary to a bounded multi-step causal belief
tree in which physical geometry, Jacobians, coupled operators, contact events, and
constraints are rebuilt at every depth. The system remains nonvisual,
hardware-neutral, proposal-only, and independent of model training.

## Frozen gates

1. Dimensioned horizon, branch-policy, and per-depth relinearization contract.
2. Root observation and predicted-state belief reconciliation at every depth.
3. Per-node contact geometry and contact-frame/Jacobian regeneration.
4. Per-node mass, compliance, and coupled Delassus regeneration.
5. Action-conditioned branch expansion with complete physical state transitions.
6. Bounded uncertainty propagation, infeasibility pruning, and ancestry preservation.
7. Multi-depth causal attribution and dimensioned terminal/path costs.
8. Robust minimax policy selection with strict abstention and first-action projection.
9. Dynamic zero-code multi-step physical belief-rollout provider.
10. Clean packaging, installed parity, and complete regression seal.

Each scientific gate must pass 16 frozen checks. Gate 10 must replay Gates 1–9,
preserve the Round 651 seal, and pass the complete registered suite.

## Truth boundary

Gate 1 materializes and verifies a rollout plan; it does not execute dynamics. Later
gates may execute analytical repository-fixture dynamics, but none may claim trained
weights, learned uncertainty, authentic external evaluation, simulator trials,
hardware trials, safety approval, deployment approval, or physical execution.
Overall completion remains 94.40% and actual training remains 2% unless separately
governed external evidence changes those scores.

## Gate 1 result

The frozen contract materializes a 1 ms, depth-3 tree with ordered reverse/hold/forward
branches: 40 total nodes and 27 unique leaf policies. Every non-root node requires
complete state materialization, fresh contact geometry, contact-frame/Jacobian
relinearization, mass/compliance/Delassus reconstruction, continuous event/contact
response, complete branch transition, and physical-constraint revalidation.

The contract preserves parent/action ancestry, monotone sequence/time semantics,
optional fresh-observation reconciliation, bounded 32-corner interval uncertainty,
infeasibility-only pruning, and strict abstention. The source and clean-installed CLI
produce the same receipt
`25491dd9d76dc3f6e20d56f004d57b6351b501d93cf0a97f7b0053a718ae7af8`.
All 16 checks and registered test #531 pass. Evidence identity:
`1b9a083f1be5c3059dd6620d133b85530f2f199cfa54de02e06341c7e8961b32`.

Gate 1 plans the computation but deliberately executes no rollout dynamics. Gate 2
must bind the root observation and reconcile predicted/fresh belief state at every
depth before any geometry or dynamics claim is allowed.

## Gate 2 result

Gate 2 binds the root to the exact sealed Round 651 Gate 8 evidence and feedback
receipt, then materializes complete states for all 40 belief nodes. Non-root nodes use
an explicitly provisional constant-velocity prior with no action or contact-effect
claim. A fresh depth-2 observation replaces only rigid translation and linear
velocity, records `2.236 µm` position and `1.414 mm/s` velocity residuals, retains
provenance for the four unobserved state channels, and propagates the corrected belief
to all three children.

Every node has a unique content receipt, complete parent/action ancestry, monotone
sequence/time semantics, and a complete seven-node plus rigid-body state. Source and
clean-installed reconciliation receipts match:
`354db230ef6b6260a03500176d5dc05ad4fc579143439434cf1742515b6862ef`.
All 16 checks and registered test #532 pass. Evidence identity:
`7d527ee96b0012b78e4eddf3dee601184de745faf30882227177b0f25c685063`.

Gate 2 performs no geometry, Jacobian, dynamics, training, or dispatch. Gate 3 must
regenerate contact candidates and contact-frame Jacobians from every complete belief
state before any physical branch expansion is permitted.

## Gate 3 result

Gate 3 regenerates the moving-environment and interbody candidates from each of the
40 complete belief states, producing 80 candidates and 40 independently relinearized
`6 x 27` Jacobians. Every Jacobian has rank 6. Direct contact-point relative velocity
agrees with affine Jacobian evaluation within `4.14e-14 m/s`; all contact frames are
right-handed and orthonormal at numerical precision.

The closest interbody feature changes rather than being frozen: 13 nodes use the
triangle face, while all 27 depth-3 leaves use edge `01`. Minimum interbody separation
is `1.19910 mm`; the moving-plane grazing gap closes within `2.67e-14 m`. The bounded
fresh observation changes the regenerated interbody gap by `0.581 µm`, proving that
geometry consumes the reconciled node belief. Source and clean-installed receipts
match:
`bb7ebe8400fb608c8febef03742cd0031bff3f3668dda8f335994d2e0e980cdf`.
All 16 checks and registered test #533 pass. Evidence identity:
`6456b8f8dff9bb721305ebe761bb53c300ac1e44e6f274c71fafcc12a584b7c4`.

Gate 3 executes no rollout dynamics or contact response. Gate 4 must reconstruct the
mass, compliance, and coupled Delassus operators independently at every belief node.

## Gate 4 result

Gate 4 reconstructs a 27D mass/effective metric and compliance operator at each of
the 40 belief nodes, then projects it through the node-local Gate 3 Jacobian into a
coupled `6 x 6` Delassus operator. Every effective metric and Delassus operator is
positive definite. Minimum eigenvalues are `0.008` and `0.00127761 kg^-1`;
cross-contact block norm never falls below `1.17925 kg^-1`.

Maximum inverse closure error is `6.67e-16`, symmetry remains within the frozen
tolerance, and contact/generalized compliance energy duality closes within
`1.78e-15 J`. The fresh observation changes the Delassus operator by
`1.15e-8 kg^-1`, proving that mechanics consumes the corrected belief and regenerated
Jacobian. Source and installed receipts match:
`e11d3cb8612459e26ccdcaad9172a9124e8940d4f003b5bb55b4a29ea8d33a1f`.
All 16 checks and test #534 pass. Evidence identity:
`d445a4c1f5456df7b67c59ee6dfbae121eee5187598d9140d60a7731d34698fa`.

Gate 4 solves no contact response and advances no state. Gate 5 must apply each
node's action, detect events, solve contact response, and create complete child-state
transitions from the reconstructed operators.

## Gate 5 result

Gate 5 recursively expands all 39 parent/action edges into 40 complete physical
states. Unlike the provisional Gate 2 belief tree, every child is advanced from its
actual action-produced parent. Contact geometry, the `6 x 27` Jacobian, the 27D
effective mechanics operator, and the coupled contact response are rebuilt locally
before every edge transition.

The balanced tree contains 13 reverse, 13 hold, and 13 forward edges and exercises
five measured event regimes: 14 free-separated, eight immediate-active, eight
separating, eight sustained-grazing, and one within-step contact. Nine edges solve a
nonzero unilateral Coulomb response; every impulse remains inside the frozen
friction cone. The single fresh observation at node 7 corrects position by at most
`7.97 µm` and velocity by `7.11 mm/s`, then its reconciled state becomes the parent
of subsequent recursive transitions.

Across the tree, the minimum environment gap is `-2.67e-14 m` (numerical closure),
minimum interbody separation is `1.79385 mm`, minimum tetrahedral volume is
`0.165762 m^3`, and maximum quaternion norm error is `2.22e-16`. All 39 edge
receipts are unique. Source and clean-installed CLIs produce the identical tree
receipt:
`3994ddffd34bc121452dfb1162179ae7f04f086cd912fe4add474e3be8c116c3`.
All 16 checks and registered test #535 pass; focused tests #531–535 pass 5/5.
Evidence identity:
`596ed87d2a360e409deca3f6559a55c8117c314cfa9dc7b5ad5c0f85dcd1a605`.

This is deterministic analytical repository-fixture dynamics, not training,
external evaluation, simulator execution, hardware dispatch, safety approval, or
deployment authority. Gate 6 must propagate bounded uncertainty through the
recursive tree, prune only physically infeasible branches, and preserve ancestry.

## Gate 6 result

Gate 6 propagates five declared uncertainties—three rigid-center offsets, normal
velocity error, and actuator gain—through the same recursive nonlinear transition
used by Gate 5. Exhaustive Cartesian endpoints produce 32 persistent corner
identities per reachable node. In total, 1,152 corner transitions are executed with
the corner identity held constant along each ancestry path; the fresh observation at
node 7 recenters the same declared measurement corner rather than erasing uncertainty.

Thirty-three nodes remain robustly feasible. Nodes 12, 30, and 36 are pruned because
24 of their 32 declared corners exceed the frozen `48.9913 m/s` rigid-speed limit.
Node 12's three descendants (37–39) are not evaluated and instead retain its exact
pruning receipt. Twenty-two depth-3 leaf policies survive. No branch is pruned by a
score, heuristic, nominal-only decision, or missing data.

The audit also exposes an important nonlinear limitation: at node 21, contact-mode
switching places the nominal trajectory outside the endpoint-corner gap hull.
Accordingly, Gate 6 explicitly makes **no continuous interval-containment claim**;
it certifies only the declared 32-point uncertainty set. A future continuous-set
claim would require interval/Taylor reachability with contact-mode subdivision.

All 16 checks and registered test #536 pass; focused tests #531–536 pass 6/6. The
source and clean-installed CLIs produce the same uncertainty receipt:
`7ef47a22313713e0179c8acffbb22ee55485e13ea6e315296d738e02c2957e90`.
Evidence identity:
`29944f09119fa86aa674b6e5e5f48c367fec6ff7c578906fa2bae43e04789911`.
Training, external evaluation, hardware dispatch, safety approval, deployment, and
physical-execution authority remain false. Gate 7 must compute multi-depth matched
causal attribution and dimensioned path/terminal costs over the retained policies.

## Gate 7 result

Gate 7 constructs 13 exact matched sibling intervention triplets: one at parent
depth 0, three at depth 1, and nine at depth 2. Every triplet compares reverse,
hold, and forward from the identical content-bound parent state and decomposes five
unit-explicit outcome channels into odd action effect and even nonlinear interaction.
The maximum algebraic reconstruction residual is `2.84e-14`; nine triplets expose a
nonzero nonlinear contact-mode interaction.

All 22 Gate 6 retained terminal policies receive three ordered stage costs plus a
dimensioned terminal cost. Terms cover control effort, contact impulse, angular
speed, position/velocity error, maximum declared-corner speed, and uncertain
clearance. Total costs range from `0.0580918` to `0.423993`; leaf 26 is the lowest
advisory cost, but no action or first action is selected in this gate.

All 16 checks and registered test #537 pass; focused tests #531–537 pass 7/7. Source
and clean-installed CLIs produce the same receipt:
`c4c04dec82fdc89cafcb888bbe84890707e6d43b914b84401ea3b62743fc4d5e`.
Evidence identity:
`ab76fd77ad236b93d61d6acf4cb707e3e057050fa3fdc8cfe7bc57a7a1dd61bb`.
The causal scope remains matched deterministic interventions on one repository
fixture. It is not population causality, learned calibration, training, external
evaluation, hardware validation, safety approval, or deployment evidence. Gate 8
must perform robust minimax selection, strict abstention, and first-action projection.

## Gate 8 result

Gate 8 evaluates all 22 retained complete policies under 32 exhaustive decision-
weight corners, producing 704 content-bound policy/corner costs. Minimax operates on
complete action sequences—not first-action groups—so later robot choices are not
incorrectly treated as adversarial uncertainty. Each policy is ranked by its maximum
corner cost.

The normal frozen policy selects leaf 26, `hold -> hold -> hold`, with worst-case
cost `0.0638469`. Leaf 25 is the runner-up and the selection margin is `0.0165422`,
which exceeds the normal `0.015` threshold. The selected complete policy projects
exactly to a first `hold` action with scale zero.

On the same evidence, the strict `0.05` margin policy abstains. That abstention makes
the projected action ineligible for execution and forbids dispatch; normal selection
does not override the strict safety control. All 16 checks and registered test #538
pass; focused tests #531–538 pass 8/8. Source and clean-installed CLIs produce the
same receipt:
`254365f10fa60fa33cedb177d53ed3714afeb7dfd24f4156b52e6370f1aa1523`.
Evidence identity:
`731a76bf044bf49d78435a6514fa13f54595b830607c6c4544520d1ad061c85d`.

This is advisory repository-fixture decision evidence. It grants no training,
hardware, safety, deployment, dispatch, or physical-execution authority. Gate 9 must
expose the complete multi-step reasoning chain through a confined dynamic zero-code
provider without weakening strict abstention.

## Gate 9 result

Gate 9 exposes the complete eight-stage reasoning chain through one confined JSON-
driven provider. It verifies ten evidence files and loads eleven structured inputs,
with no user code, callbacks, network access, image processing, or video processing.
The response includes the ordered evidence trace, all 22 complete policy alternatives,
704 policy/corner evaluations, three dimensioned first-action alternatives, the
selected complete policy, and the projected first action.

The provider first reproduces the exact sealed Gate 8 reference receipt. It then
permits a bounded fresh observation to recompute the chain without weakening evidence
verification. A `0.4 µm` position and `0.4 mm/s` velocity change produces new internal
causal-cost, minimax, and provider receipts without any source edit. The all-hold
policy remains selected under the normal rule, while strict abstention continues to
block execution and dispatch.

This required an explicit separation between reference replay and dynamic execution:
the sealed reference receipt must match exactly, while a new observation receives new
content-bound receipts rather than being falsely required to equal the reference.
All 16 checks and registered test #539 pass; focused tests #531–539 pass 9/9. Source
and clean-installed provider receipts match:
`07e6cb9eb1c5c41a8d94d8d81162cd5b62ab95a983381898ed86fe094269af6d`.
Evidence identity:
`c42dd1eb25895e5c24a9f46bd6b2b152beff8616c0e9935d2a24f7c48ea98a2d`.

The provider remains advisory, nonvisual, fixture-only, untrained, undispatched, and
nondeployable. Gate 10 must perform clean packaging, installed parity, predecessor
preservation, complete regression, and the final Round 652 seal.

## Gate 10 result

Gate 10 seals the round after a clean Release configure, build, and installation.
The installed package contains nine byte-exact Python modules, nine CLIs, and nine
request templates. Its functional-tree digest equals the source digest
`0aad715897b2f92bf9d53c716841a1ee06a7c1708cc82f3711fa76ba008e304c`.
All nine scientific harnesses replay 144/144 checks without changing their evidence
identities, and the installed dynamic provider reproduces the Gate 9 receipt.

The authoritative pre-seal regression passes 539/539 registered tests with zero
failures, errors, or skips. Historical Round 650 and Round 651 seals replay without
mutation; the required Round 651 predecessor identity remains
`f841c8fff987ba6d4dee7504b922e289babd351839941de4c2d3a04888225d43`.
The registered Round 652 seal test #540 passes, closing Gate 10 at 16/16 checks and
the round at 160/160 checks. Seal evidence identity:
`ba89646f39c349592edf378ddd53729ac3f528448928a0471522a66602c56fd1`.

During sealing, regression exposed that volatile JUnit duration had allowed replay
to rewrite historical seal identities. The seal writers now treat an existing
self-valid artifact as immutable: replay must match every stable scientific field,
while runtime duration is telemetry and cannot replace the canonical artifact.

Round 652 is analytical repository-fixture evidence. It does not prove continuous
interval containment, trained weights, authentic external evaluation, simulator or
hardware trials, safety approval, deployment approval, dispatch, or physical
execution. Overall completion therefore remains 94.40%, actual training remains 2%,
and authentic accepted training runs remain zero.
