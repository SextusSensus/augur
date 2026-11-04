# Round 653 — Continuous Hybrid Reachability

Status: preregistered before execution on 2026-08-21.

Current progress: Gates 1–9 pass 144/144 frozen checks in registered tests #541–549.

## Purpose

Round 652 propagated 32 endpoint corners through a nonlinear contact tree, but it
correctly found that contact-mode switching can place a nominal trajectory outside
the endpoint hull. Round 653 addresses that exact mathematical gap: certify a union
of outward-rounded enclosures that covers every point of the declared continuous
uncertainty box, including hybrid guard crossings and reset maps.

This is a nonvisual, model-independent reasoning layer. It does not require or claim
training. It remains proposal-only and grants no hardware, safety, deployment, or
physical-execution authority.

## Frozen gates

1. Continuous uncertainty domain, validated-numerics, hybrid-mode, and claim contract.
2. Outward-rounded interval arithmetic and named dependency-symbol kernel.
3. Second-order Taylor flow enclosure for smooth separated dynamics.
4. Validated environment-contact guard isolation and reset-map enclosure.
5. Validated interbody-contact guard isolation and reset-map enclosure.
6. Coupled-contact and stick/slide mode subdivision with union coverage.
7. Adaptive cell subdivision, parent-cover proof, and finite-budget termination.
8. Multi-depth reachable-set propagation and terminal constraint certification.
9. Dynamic zero-code continuous-reachability provider with mandatory abstention.
10. Clean packaging, installed parity, predecessor preservation, and regression seal.

Every gate must pass 16 frozen checks. A continuous-containment claim is forbidden
until every reachable cell has guard, flow/reset, parent-cover, and terminal-bound
certificates. An unresolved cell or exhausted subdivision budget must abstain.

## Gate 1 result

Gate 1 binds the exact sealed Round 652 identity and freezes the same five physical
uncertainty axes as one closed, uncountable box. Its 32 vertices remain diagnostics,
not containment proof. The required validated method is a second-order Taylor model
with interval remainder, outward-directed rounding, and named dependency symbols
preserved across depth.

The contract enumerates four hybrid modes—separated, environment contact, interbody
contact, and coupled contact—and five physical subdivision triggers for ambiguous
gaps, normal velocity, stick/slide regime, or excessive remainder. Seven certificate
classes require initial coverage, gap-free mode guards, inclusive flows and resets,
child-union parent coverage, terminal bounds, and abstention on unresolved cells.

The compiler materializes obligations only; reachability has not executed and
continuous containment is not claimed. Source execution passes 16/16 checks with
receipt `59bce3e8a88f3d49665974767bb0b25fe563bbcd512cfc9fd792a7c61280e341`.
Evidence identity:
`fe992f84423ab503419096ebe56cf3b4c0fef0bd55959309e2be34eb8a970c47`.

Overall product completion remains 94.40%, actual training remains 2%, and authentic
accepted training runs remain zero.

## Gate 2 result

Gate 2 implements the validated numerical substrate: binary64 interval bounds are
expanded with `nextafter` toward negative/positive infinity after every primitive
bound calculation. Supported operations are addition, subtraction, multiplication,
square, reciprocal, division, square root, hull, intersection, and named-symbol
subdivision. Invalid nonfinite values, zero-containing divisors, negative square-root
domains, empty intersections, and unknown symbols fail closed.

Named affine forms retain a canonical linear dependency map plus an explicit interval
remainder. Same-symbol subtraction cancels its linear dependency rather than
incurring independent-interval width. Nonlinear operations fit their affine part
inside an outward interval target and retain the residual as a visible remainder.
Splitting a symbol reuses its identity and the child hull covers the parent.

The harness checks high-precision decimal inclusion, strict outward expansion,
nonlinear endpoints, cancellation, invalid-domain refusal, and 2,000 deterministic
nonlinear samples. Source and clean-installed module/CLI bytes match and return
receipt `f43a321e99dbc5ba326167b032cac4147ff4885d2ceca9d82b49b3d19639f7ed`.
All 16 checks and registered test #542 pass. Evidence identity:
`cb4fdbb5847339e3c73a30f5086ede01f96b2436b4f3e82006c0edb0b859c13d`.

This validates the kernel operations exercised by the frozen harness; it is not yet
a proof of continuous multi-step dynamics. Reachability and containment remain
unexecuted/unclaimed, with no training or execution-authority promotion.

## Gate 3 result

Gate 3 performs the first continuous-set flow calculation. On a frozen separated
rigid-sphere control fixture, it propagates all five uncertainty symbols through the
exact constant-force polynomial

\[
p(h)=p_0+h v_0+\tfrac12h^2(F/m)g,\qquad
v(h)=v_0+h(F/m)g.
\]

The resulting named-affine forms enclose the complete uncountable input box rather
than only its 32 corners. Two analytic plane-gap forms remain strictly above their
frozen separation thresholds. The harness independently checks the exact dependency
coefficients, an 80-digit decimal oracle, actuator endpoints, subdivision coverage,
4,096 deterministic interior points, lineage and policy tampering, and bounded truth
flags. All 16 checks and registered test #543 pass. Source and clean-installed CLI
outputs match exactly. Receipt:
`901c4e29d509ec546b2bf59ac4fff6a85fcf37934259980fa150f9ed4cc271d9`.
Evidence identity:
`d0da3a202aa41b3c683d9b2e95c59194e7bd6dd448e7eaf825bcab2c98e82285`.

This certificate proves only the exact smooth separated-mode flow on the frozen
repository fixture. It does not cross a contact guard, apply a reset map, construct
a hybrid branch tree, or prove full continuous hybrid containment. Training,
hardware dispatch, safety approval, deployment, and physical authority remain false.

## Gate 4 result

Gate 4 encloses the first hybrid event for the complete five-axis input box. A rigid
sphere approaches a static plane under bounded action-conditioned constant force.
Directed interval bisection proves every trajectory begins with positive gap, ends
with negative gap, and has a unique strictly incoming root in
`[0.000998777736346747, 0.0009992263610181015] s`.

The frictionless Newton reset with restitution `0.2` fixes the normal position to
the contact manifold, preserves tangential velocity, encloses a positive
`2.404218–2.405372 N s` normal impulse, dissipates `0.963339–0.964341 J`, and yields
strictly separating normal velocity. The adversarial harness checks exact quadratic
roots and complete pre/post states for 4,096 interior samples, all relevant 80-digit
corner roots, impulses, energy, policy and lineage tampering, deterministic CLI
output, and authority boundaries. All 16 checks and registered test #544 pass;
installed module, CLI, policy, and output match source. Receipt:
`f749943579692f9cb075936a52d2bb877e900e06fec6429383fd740a5b47bd9e`.
Evidence identity:
`0a0367fe9b9081a1c013c77ab8acf1a2e6ba7a297736f06b3ad933d51e5ed48c`.

This is one frozen environment-contact transition. It does not enclose interbody
contact, coupled contact, stick/slide subdivision, a multi-depth hybrid tree, or all
reachable cells. Therefore full hybrid reachability and continuous containment
remain false, as do training and all physical/deployment authority flags.

## Gate 5 result

Gate 5 encloses a distinct interbody event between two rigid bodies constrained to
one prismatic normal axis with parallel planar faces. Directed interval bisection
places every collision in `[0.000998583171647958, 0.0009994210186786124] s`.
The two-body Newton reset conserves normal momentum pointwise, enforces restitution
`0.1`, preserves tangential velocities, bounds positive impulse to
`1.322320–1.322955 N s`, bounds energy loss to `0.596089–0.596663 J`, and proves a
strictly positive post-reset separation speed.

The harness encloses 4,096 exact quadratic roots and full pre/post states, validates
momentum and restitution pointwise, checks an 80-digit corner-root oracle, and rejects
policy, lineage, modality, and authority tampering. All 16 checks and registered test
#545 pass; installed bytes and functional output match source. Receipt:
`bfa3349e15dab399227a07563ac28e75c923f677f55f678b1fc4c4b7cee3e794`.
Evidence identity:
`00205fabb74d43bf99fa8ee291e003e336266cb09f3c3a8ee3bc9a976db7fc91`.

This result is deliberately specific to the frozen prismatic planar-contact model.
It does not prove general 3D curved contact, coupled environment/interbody contact,
stick/slide branching, multi-depth reachability, or complete continuous containment.

## Gate 6 result

Gate 6 introduces nonzero cross-contact coupling in positive two-contact normal and
tangential Delassus operators. The full uncertainty box crosses the first contact's
Coulomb stick/slide threshold. Rather than forcing one label, the compiler creates
three closed actuator-gain slabs: guaranteed stick, a boundary band retaining both
stick and slide candidates, and guaranteed slide. Shared endpoints make the child
union cover the parent interval without a gap.

The nominal threshold is `0.9824227496641291`; normal-velocity uncertainty expands it
to `[0.9822262651141963, 0.9826192342140619]`. The slide candidate saturates contact
0, keeps contact 1 within its cone at zero tangential velocity, and has nonnegative
contact-0 residual velocity up to outward roundoff. The harness verifies 4,096
continuum points, a dense 10,001-point union audit, analytical impulse/threshold
oracles, both guaranteed regimes, ambiguous-mode retention, tamper refusal, and
packaged parity. All 16 checks and registered test #546 pass. Receipt:
`d9f4d506ab4d01ad2fc543a87e8d336f833a422b1655b626d88647510d154dff`.
Evidence identity:
`860056bf23ed3f977be333a4073df1005fc6ad663c91704c5635e44315759913`.

This proves one frozen coupled impulse/regime subdivision. It does not yet recursively
subdivide arbitrary cells, prove finite-budget termination, propagate multiple
depths, or support a full continuous-containment claim.

## Gate 7 result

Gate 7 recursively partitions the complete five-axis parent box around the curved
stick/slide threshold. It creates 353 cells through 176 binary splits and terminates
with 177 leaves at depth no greater than 12: 73 guaranteed-stick, 39 guaranteed-
slide, and 65 boundary leaves that retain both admissible modes. Every closed child
pair shares its split boundary and structurally covers its parent; spectator axes
remain complete in every leaf.

The harness reconstructs the acyclic tree, checks exact cell/split/leaf accounting,
audits every split boundary, and confirms coverage and correct mode retention for
8,192 continuum points. A forced one-cell budget executes the same algorithm and
returns `abstain` with an uncertified `budget_exhausted` leaf, proving the fail-closed
path. All 16 checks and registered test #547 pass with byte and functional installed
parity. Receipt:
`37c7dbca7483d14c4b8e09409e1d388dcc0e23d4c23cebeb082bb8669d8d8023`.
Evidence identity:
`0b4a4c9ab55d7038b13b13abe23d5a364e1f88c626df37e36ad7f87018315eb1`.

This proves finite subdivision and coverage for the frozen friction boundary. It has
not propagated these cells through multiple hybrid depths or certified terminal
physical constraints, so full continuous hybrid reachability remains unclaimed.

## Gate 8 result

Gate 8 propagates every one of Gate 7's 177 terminal cells and every retained mode
through a three-step contact horizon. The resulting reachable-set forest contains
242 paths and 726 interval states: 138 persistent-stick paths and 104 sliding paths.
Stick paths project to zero tangential velocity; slide paths follow the exact frozen
constant-deceleration flow. Every path preserves its complete source cell.

All terminal intervals satisfy the frozen contact-gap, mode-specific velocity, slip,
and nonnegative-energy constraints. Energy is nonincreasing, and 8,192 pointwise
three-step oracles are enclosed. Tightening the slip bound below the reachable set
executes the same compiler and produces `abstain`, proving failed constraints cannot
be promoted. All 16 checks and registered test #548 pass with byte and functional
installed parity. Receipt:
`f6b29e0348746d62600c0e1b259146434ec87902a65a8d41d8311a0b36d68db2`.
Evidence identity:
`6e7bb6d047319cd144ab9cec2d767bc3c4c9033d2a435670c56740994127ca74`.

This is bounded continuous hybrid reachable-set evidence for the frozen coupled-
contact fixture. It is not a general claim across arbitrary robot geometry or tasks,
and it grants no training, hardware, safety, deployment, or execution authority.

## Gate 9 result

Gate 9 exposes the bounded reachability chain through one structured JSON request and
installed CLI. The provider dynamically rebuilds the adaptive partition and reachable
paths for changed uncertainty sub-boxes, horizons up to three steps, bounded friction
deceleration, resource budgets, and constraints without editing source code. A
narrower two-step slide request and a one-step stick request both recompute and certify.

Requests outside the certified uncertainty/execution envelope, requests that weaken
the frozen constraints, exhausted subdivision budgets, and reachable sets that fail
tightened constraints return explicit abstention. User-code, callback, network, image,
and video fields are rejected; source bytes remain unchanged. The default request
recreates 353 cells, 177 leaves, and 242 paths. All 16 checks and registered test #549
pass with exact installed bytes and output. Receipt:
`4423e51c459c6a69d9cc44af02550469ec52d19e72cd46ef0bba7acc9e853d75`.
Evidence identity:
`6e2d4885d86451ffa055d3b14fd4c35d9963695b4131ba79a473205af5de254d`.

This is a zero-code interface to the frozen bounded model, not evidence of arbitrary
robot/task generalization. Training, external evaluation, hardware, safety approval,
deployment, dispatch, and physical execution remain absent.

## Gate 10 result

Gate 10 freezes and seals the complete Round 653 package. The independent harness
revalidates all nine immutable scientific evidence identities and replays their
144/144 checks. It verifies byte-exact clean-install parity for nine Python modules,
nine command-line entry points, and nine declarative templates, then executes the
installed JSON-only provider journey. Source and installed functional digests both
equal `08c177361047e63c1ab404fbbb8a330c7f5fb07ea0690fd3819956ba32b273f2`.

The exact Round 652 predecessor seal remains valid. Strict Python compilation and a
warnings-as-errors native build pass. After restoring the historical predecessor
install images and JUnit inputs required by their registered seal tests, the complete
pre-seal regression passes 549/549 in 2,850 seconds. Registered seal test #550 then
passes independently. Gate 10 passes 16/16, closing Round 653 at 10/10 and 160/160.
Seal identity:
`92f00ff100af24c955e1749689efa594d041dc6f1347279a522be693867deb67`.

The sealed claim is deliberately bounded: continuous hybrid reachable-set inclusion
is established for the declared repository fixture and request envelope. It is not
evidence of arbitrary robot/task generalization, trained-model quality, real sensor
integration, hardware behavior, safety approval, deployment readiness, or physical
execution authority. Overall product completion therefore remains 94.40%, actual
training remains 2%, and authentic accepted training runs remain zero.
