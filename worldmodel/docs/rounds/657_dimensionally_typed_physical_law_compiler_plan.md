# Round 657 — Dimensionally Typed Declarative Physical-Law Compiler

Status: preregistered before execution on 2026-08-21.

Current progress: Gates 1–9 pass 144/144 frozen checks in registered tests #581–589.

## Scientific purpose

Round 656 accepts variable-cardinality scenes and composes a fixed registry of seven
physical relation kernels. That proves structural generality under declared semantics,
but a genuinely new physical law still requires new Python. Round 657 replaces that
remaining kernel boundary with a typed mathematical intermediate representation.

A company or researcher should be able to declare quantities, parameters, equations,
energies, constraints, constitutive relations, actuation maps, and hybrid guards/resets
as data. The compiler must reject invalid units, frames, domains, nonsmooth operations,
cycles, singularities, unsupported derivatives, and unbounded uncertainty before it
can create a certified reasoning operator.

This is a compiler for explicitly supplied mathematics. It does not discover unknown
laws from data, infer semantics from arbitrary names or natural language, calibrate
parameters, or prove that a declared law is true of the real world.

## Mathematical foundation

Every quantity carries an SI dimension vector

\[
d(x)=(d_L,d_M,d_T,d_I,d_\Theta,d_N,d_J)\in\mathbb Z^7.
\]

Addition and comparison require equal dimensions; multiplication and division add and
subtract dimension vectors; integer powers scale them. Transcendental functions require
dimensionless arguments. A time derivative obeys

\[
d\!\left(\frac{d^k x}{dt^k}\right)=d(x)-k\,d(t).
\]

Every expression is an acyclic, content-addressed DAG evaluated over closed intervals.
Symbolic derivatives must be derived from that same DAG and independently checked by
finite differences or interval remainder bounds before they can support forces,
Jacobians, tangents, or event normals.

## Frozen gates

1. Typed physical-law IR, dimensions, frames, resource bounds, and claim boundary.
2. Exact SI dimension algebra, reference resolution, and expression-DAG validation.
3. Outward-rounded interval evaluation with domain and singularity certificates.
4. Scalar energy compilation into gradient force and Hessian/tangent operators.
5. Equality/inequality constraint residuals, Jacobians, and admissible-set semantics.
6. Constitutive, contact, actuation, and hybrid guard/reset law compilation.
7. Held-out law-family and storage-order composition without source changes.
8. Law-compiled reachable consequences, constraints, and robust embodied selection.
9. Fresh zero-code provider that loads, updates, deletes, and abstains on laws.
10. Clean packaging, installed parity, predecessor preservation, and regression seal.

Every gate must pass 16 frozen checks. Unknown symbols, cycles, dimension or frame
mismatch, invalid intervals, singular domains, unsupported nonsmooth derivatives,
unbounded output, inconsistent guard/reset dimensions, excessive derivative order,
resource exhaustion, stale law revisions, and insufficient proof obligations fail
closed.

The round is nonvisual and performs no training, parameter identification, hardware
dispatch, independent safety approval, deployment, or physical execution. Overall
product completion remains 94.40% until authentic external evidence changes.

## Gate 1 result

Gate 1 binds the exact sealed Round 656 predecessor and freezes a mathematical IR
with all seven SI base dimensions, six-field quantity descriptors, eight-field law
descriptors, seven law families, eight expression-node kinds, sixteen algebraic and
domain-sensitive operators, and ten compiler stages. Eight dimension invariants, five
frame invariants, and five differentiation obligations make hidden units, implicit
frame conversion, detached derivatives, and unsupported nonsmoothness invalid.

Resource limits bound laws, DAG nodes, quantities, parameters, piecewise branches, and
derivative order. Twelve semantic, numeric, resource, and freshness failures require
abstention. The contract explicitly states that a declarative law is not discovered,
dimensionally valid is not physically true, and a compiled operator is not calibrated.

All 16 checks and registered test #581 pass. Receipt:
`d2fd54b5745909da9eb007c8ae6f400ab75a1c4596b4e93d1933f53883299a7b`.
Evidence identity:
`903291097a986b03243bb4ffe21df2fa1d028c11aa503b8a1e728eb40bd2752b`.

This gate materializes obligations only. It performs no dimension inference,
expression evaluation, symbolic differentiation, operator emission, training,
proposal, hardware dispatch, safety approval, deployment, or execution. Overall
remains 94.40%.

## Gate 2 result

Gate 2 validates a frozen seven-law benchmark covering every declared law family and
all eight expression-node kinds. Eight quantities, five parameters, thirty DAG
nodes, and seven outputs resolve without hidden references. Deterministic topological
orders and complete certificates are invariant to quantity, parameter, law, and node
storage order.

Exact SI algebra derives velocity from a position time derivative, elastic potential
energy from stiffness times squared displacement, opposing force from negative damping
times velocity, scalar length-squared from a geometric residual, a world-frame spatial
scalar from piecewise contact branches, a
robot-frame force vector from clamping, and a dimensionless exponential likelihood
from a normalized squared error. Unknown symbols, duplicate nodes, cycles, dimension,
frame, component, transcendental-domain, output, reachability, vector-product,
piecewise-condition, derivative-order, resource, and lineage attacks fail closed.

All 16 checks and registered test #582 pass. Receipt:
`022bb8f84baaefb92e4a5bdac7dbd8ef7ca0a846e98fd78a3f7b32ba008bf1b2`.
Evidence identity:
`efaae2e266d6f45d8503636d354a7b3e056fbe45bbb94fa3debd55fe7bdcfab1`.

This is type and graph validation only. It performs no numerical expression
evaluation, interval domain proof, differentiation, operator emission, training,
proposal, dispatch, deployment, or execution. Overall remains 94.40%.

## Gate 3 result

Gate 3 evaluates the dimension-certified DAG over closed binary64 intervals and
rounds every arithmetic or nonlinear primitive outward with directed `nextafter`
bounds. All seven laws, thirty nodes, seven outputs, and sixty-two scalar
intervals receive finite domain certificates. Declared derivative enclosures remain
explicit inputs rather than fabricated numerical derivatives.

The evaluator encloses signed damping products, uncertain elastic potential energy, squared
geometric residuals, componentwise force saturation, and normalized exponential
likelihoods. An uncertain contact condition retains and hulls every feasible branch.
Division intervals containing zero, negative square-root domains, nonpositive log
domains, exponential overflow, undefined negative powers, unordered uncertain clamp
bounds, nonfinite endpoints, missing derivative bindings, exhausted resources, and
broken predecessor lineage fail closed.

All 16 checks and registered test #583 pass. Receipt:
`b1dc5b333c09b6018e5751f17e1d806448a43f7f69579a003a86bb61c11d3997`.
Evidence identity:
`753cbc208056863bda28e2e6f5d4f7105aeb516f7abe915de1a03aca7ad14fa8`.

This proves bounded numerical enclosure for supplied fixture intervals. It does not
prove a law physically true, identify parameters, symbolically differentiate the DAG,
emit a runtime operator, train a model, authorize an action, or validate hardware.
Overall remains 94.40%.

## Gate 4 result

Gate 4 compiles the scalar elastic potential energy into restoring force
\(f=-\nabla_q U\), the energy Hessian \(H=\nabla_q^2U\), and the force tangent
\(K_f=-H\). The benchmark was deliberately corrected from kinetic energy before this
gate: a velocity derivative of kinetic energy is momentum, not force. Gates 2–3 were
regenerated so the complete lineage now uses stiffness times squared displacement.

All derivative expressions are generated from the same six-node energy DAG. Energy,
force, and Hessian dimensions are respectively joule, newton, and newton per meter;
the world frame and x/y/z basis remain explicit. Three outward force intervals and
nine Hessian/tangent entries are certified. Hessian symmetry is exact. Independent
central differences agree with maximum gradient and Hessian errors of `5.82e-09` and
`8.88e-08`, well inside the frozen tolerances. Nonsmooth energy operators, wrong
variables or dimensions, missing parameter bindings, altered lineage, and storage
order attacks either remain invariant or fail closed as required.

All 16 checks and registered test #584 pass. Receipt:
`8b7cf688b96ac9a75a2bd24299f4d4dca203e568da53fe0d5cd56f29df0db567`.
Evidence identity:
`12541cfc59cd630ac8f31409b726add8ad322f37f9f8d87d6c63799e437dc05b`.

This emits certified mathematical derivative expressions, not calibrated physical
parameters, a simulation rollout, a safety decision, dispatch, or hardware evidence.
Overall remains 94.40%.

## Gate 5 result

Gate 5 compiles equality and inequality set-membership constraints from the same
four-node squared-distance DAG. Each declared constraint receives a canonical
residual, a symbolic world-frame x/y/z Jacobian, outward interval enclosures, and an
explicit disposition under the supplied state uncertainty.

The outer reach ball has an inequality residual whose upper bound is below zero and
is therefore certified admissible. The tight reach ball has a lower bound above zero
and is certified inadmissible. The iso-distance equality interval crosses both sides
of its tolerance band and remains unresolved; unresolved is never promoted to
admissible. The three Jacobians enclose the analytic endpoint extrema and central
finite differences agree within `1.11e-10` maximum absolute error.

Negative tolerances, unsupported relations, wrong derivative dimensions, nonsmooth
constraint expressions, missing bindings, and stale predecessor lineage fail closed.
Law, node, and constraint storage order preserve the complete receipt.

All 16 checks and registered test #585 pass. Receipt:
`4503fd99df20532446bf333b79861f808eea9454118326adde2b8cf30a66a374`.
Evidence identity:
`c3c2de7128184e339fe088092bd8cd423ff0030509dbc52776ea75583b045a6c`.

These are conditional mathematical set certificates, not independent safety
approval, calibrated physics, action dispatch, or hardware evidence. Overall remains
94.40%.

## Gate 6 result

Gate 6 compiles four coupled operator families: passive constitutive damping,
interval contact guards, componentwise bounded actuation, and a hybrid Newton-impact
guard/reset. The constitutive fixture was corrected before certification so positive
damping now produces \(-c v\); its entire dissipation-power interval is strictly
nonpositive.

The contact gap crosses zero, so both separated and contact modes remain live. The
actuation operator remains inside every uncertain force limit in the declared
robot-base basis. For a guaranteed closing normal velocity and restitution in
`[0.2, 0.3]`, the impact reset encloses a separating velocity in `[0.16, 0.36]`.
Because the guard is unresolved, both `no_event` and `impact_reset` branches are
retained rather than selecting an unsupported event.

Wrong constitutive sign, possible positive dissipation, tighter actuation limits,
invalid restitution, nonclosing impact input, reset dimension mismatch, dropped
branches, altered interval receipts, and stale predecessor lineage fail closed.

All 16 checks and registered test #586 pass. Receipt:
`95c4ab4e000e20a029a5952bff4ea32d717e4c6db3052c9c79c3e8caaf23e58c`.
Evidence identity:
`4517c378b24edfa42b7257eb2648b9e99edb56254708e5a44617e1e11b3685ee`.

These are conditional mathematical operators, not an observed impact, selected mode,
safety approval, dispatch, or hardware validation. Overall remains 94.40%.

## Gate 7 result

Gate 7 compiles seven held-out law instances whose identifiers are disjoint from all
development laws. The set spans every law family, all eight node kinds, thirty nodes,
eight operators, seven outputs, and sixty-two scalar interval enclosures. It includes
a dot-product distance constraint not present in the development constraint law.

New acceleration bindings, elastic parameters, opposing viscous force, contact
uncertainty, force limits, and observation uncertainty all pass exact dimension,
frame, graph, interval, and domain checks. Quantity, parameter, law, and node storage
orders preserve the complete receipt. The dimension validator and interval evaluator
are SHA-256 identical before and after held-out compilation.

Unknown operators, wrong output dimensions, reused development identities, singular
held-out domains, altered compiler source, and stale predecessor evidence fail closed.
This is held-out composition under the declared grammar, not discovery of unknown
physics or proof of open-world semantic universality.

All 16 checks and registered test #587 pass. Receipt:
`1aba6073633fd02ad409f42a193024b393f7e257d78b43355f2ac7f30ed5bb8f`.
Evidence identity:
`5de36b1f9a48b83a5e6be3ecb6ebf84c664d4ddd6c22444de0cd8abbb4427083`.

No calibration, training, proposal, dispatch, safety approval, deployment, or
physical execution occurred. Overall remains 94.40%.

## Gate 8 result

Gate 8 compiles an action-conditioned one-step damped-force rollout from declarative
physical laws. For each of three candidate force intervals, the same typed DAG emits
bounded force, acceleration, next velocity, next position, and goal-cost intervals.
The aggressive candidate is saturated at the declared force limit but its reachable
position crosses the maximum bound, so it is ineligible. The gentle-forward and
reverse candidates satisfy every reachable constraint.

Selection minimizes the certified upper endpoint of the weighted goal-plus-effort
interval. `gentle-forward` wins over `reverse` by `0.064647007933885`, exceeding the
preregistered `0.01` margin. Outward rounding covers both objective weights. Negative
weights, nonpositive margins, inverted constraints, singular mass, nonpositive time,
malformed dimensions, stale lineage, no eligible candidate, and insufficient margin
all fail closed or abstain according to policy. Candidate storage order does not
change the receipt.

All 16 checks and registered test #588 pass. Source and installed execution reproduce
receipt `2022ca443f7dc1425aa01794af37429451eff70fbbc93f3e52df755f4b6e5b32`.
Evidence identity:
`ae49cbdcff4ffcbfdf127b247f796ce390241e1be8a5ffd7500c17b505fb4c85`.

This is a one-step fixture-level robust action proposal, not long-horizon
reachability, policy training, dispatch, independent safety approval, deployment, or
physical execution. Overall remains 94.40%.

## Gate 9 result

Gate 9 executes a content-addressed four-event law lifecycle. Sequence 1 loads the
Gate 8 semi-implicit damped-force law and exactly reproduces its `gentle-forward`
selection receipt. Sequence 2 updates the same law key to a dimensionally valid
explicit-Euler revision; the reachable certificate and selection margin change,
proving fresh compilation rather than cached selection reuse. Sequence 3 deletes the
only active law and abstains `no_active_law` without executing or retaining a stale
receipt. Sequence 4 reloads the original integration law with a fresh reverse-goal
request and recomputes `reverse` with margin `0.07098992561983453`.

Every upsert binds the exact SHA-256 of its law and request. Nonmonotonic event
sequences, stale revisions, unknown operations, deletion of unknown keys, path escape,
missing files, undeclared content substitution, invalid updated mathematics, invalid
fresh bindings, and stale predecessor evidence fail closed.

All 16 checks and registered test #589 pass. Source and installed execution reproduce
receipt `3f093d123968fafc2f138b0cf95b110125658b01e190fd1d459369dfeba5a870`.
Evidence identity:
`fba8961ad562cc927d41454239c54c69dd0779107e98cec27be4b17b77f340a7`.

This is a bounded local zero-code lifecycle fixture, not an external service, learned
law discovery, training, dispatch, safety approval, deployment, or physical execution.
Overall remains 94.40%.

## Gate 10 result

Gate 10 seals the bounded compiler round. It replays the nine scientific harnesses
for 144/144 checks with stable evidence identities, verifies byte-exact installation
of nine Python modules, nine zero-code CLIs, nine policy templates, and twelve example
assets, preserves the Round 656 predecessor seal, compiles Python strictly, rebuilds
the native library, and executes the installed dynamic load-update-delete-abstain-
reload journey.

The complete preseal regression contains 589 registered tests with zero failures,
errors, disabled cases, or skips. Registered test #590 passes all 16 seal checks,
bringing Round 657 to 10/10 gates and 160/160 focused checks. Seal evidence identity:
`6086f8d6535516014fcb424f8b8db503ed220718ff6c349c087737a44bf2b8e0`.

This seal establishes reproducible bounded software behavior. It does not establish
learned physical truth, authentic external evaluation, hardware safety, deployment
approval, dispatch authority, or physical execution. Overall remains 94.40%; actual
training remains 2%.
