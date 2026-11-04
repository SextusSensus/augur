# Round 658 — Evidence-Bound Physical-Law Identification

Status: **sealed; 10 of 10 gates complete**

## Why this round

Round 657 compiles dimensionally typed physical laws and uses them for bounded
embodied decisions, but all physical parameters are declared inputs. The next
scientific gap is to infer defensible parameter sets from structured state-action-
next-state evidence while preserving units, frames, uncertainty, causality, and
honest non-identifiability.

This remains a nonvisual reasoning layer. A company may provide structured states
from cameras, lidar, proprioception, simulation, or another perception stack, but
Round 658 neither consumes nor generates images or video.

## Ten gates

1. Freeze the observation, parameter, identifiability, solver, evidence, and claim contract.
2. Validate and canonicalize content-addressed trajectory evidence with exact units and frames.
3. Construct interval residual constraints from compiled laws and uncertain transitions.
4. Prove excitation rank and expose observable, coupled, and unresolved parameter subsets.
5. Contract feasible inertial, damping, and stiffness parameter sets with witnesses.
6. Add hybrid contact identification for friction and restitution without hiding mode ambiguity.
7. Validate identified sets on disjoint held-out trajectories and causal interventions.
8. Emit calibrated law revisions into the Round 657 compiler and compare reachable consequences.
9. Provide a dynamic zero-code evidence-to-calibrated-law lifecycle with stale-data refusal.
10. Seal source/install parity, all focused checks, regression, and truth boundaries.

## Completion boundary

The round succeeds when bounded structured evidence can produce reproducible,
dimensionally valid parameter-set revisions and held-out predictions without code
changes. Repository fixtures can validate the mechanism, but cannot count as
authentic training, external calibration, real-robot evidence, safety approval, or
deployment authority. Overall product progress therefore remains 94.40% unless
authentic external evidence is accepted.

## Gate 1 acceptance

- Bind the exact Round 657 seal.
- Freeze five parameter families, nine observation fields, ten stages, eight
  identifiability obligations, six evidence invariants, and six solver requirements.
- Bound every resource and enumerate twelve mandatory abstention reasons.
- State explicitly that identification is neither policy training nor physical truth.
- Provide a deterministic zero-code CLI, mutation refusals, installed parity, and
  registered test #591.

## Gate 1 result

Gate 1 passes all 16 focused checks and registered test #591. The contract binds the
exact Round 657 seal; freezes five physical parameter families, nine evidence fields,
ten identification stages, eight identifiability obligations, six evidence invariants,
six solver requirements, six resource bounds, and twelve mandatory abstentions; and
refuses schema, lineage, solver, claim, modality, and authority substitutions.

The source and clean-installed module and zero-code CLI are byte-exact. Contract
receipt: `afbd660cea913dcff47b6ac8553ee1bfc073d477468b90c9a9f5d4125146bb5f`.
Evidence identity:
`6440e04d214ce3f28c0c1bc9dc58a898c55e55db45831b0b0e01267707ac7d6f`.

No trajectory was ingested, no parameter was identified, and no calibrated law was
emitted. No policy training, visual processing, hardware dispatch, safety approval,
deployment, or physical execution occurred. Overall remains 94.40%; training remains
2%.

## Gate 2 result

Gate 2 canonicalizes three content-addressed trajectories containing nine structured
interval transitions. Two trajectories are assigned exclusively to calibration and
one to validation. Every transition binds position, velocity, and force dimensions;
world and actuator frames; strictly increasing time; contiguous sequence indices;
exact adjacent-state continuity; finite closed uncertainty intervals; and four-field
provenance. Reordering trajectory or transition storage preserves the complete
receipt.

Missing, reversed, nonfinite, or null intervals; time or sequence violations; state
discontinuity; dimension/frame substitution; duplicate identities; missing split
roles; invalid provenance; altered policy; and stale predecessor evidence all fail
closed. All 16 checks and registered test #592 pass with byte-exact installed source,
CLI, policy, and dataset. Receipt:
`fedc5cbd2d928e6fb0280597319b863fdc72008576526fe5fe8192f6cdab5b99`.
Evidence identity:
`7d1b27281293161d20ee10874b32f6a8a1828b2c8d4cffd1be180637e5aa1461`.

This establishes evidence ingestion, not parameter recovery, external calibration,
training, safety approval, deployment, or physical authority. Overall remains 94.40%.

## Gate 3 result

Gate 3 converts every accepted calibration transition into an outward-rounded linear
interval residual for
`mass*acceleration + damping*velocity + stiffness*position - force = 0`.
Acceleration is derived from uncertain endpoint velocities and a strictly positive
time-step interval. The parameter and coefficient orders are explicit, and each term
is dimensionally a force.

Six calibration transitions emit six independently content-addressed constraints.
All six enclose zero for the fixture probe `(mass, damping, stiffness) = (2, 0.5, 4)`,
and exhaustive endpoint enumeration lies inside each emitted residual interval. All
three validation transitions are excluded. The residual transformation initially
exposed two inconsistent hand-entered trajectory records; those records were
corrected and all Gate 2 receipts were regenerated before Gate 3 acceptance.

Nonpositive, reversed, or nonfinite time; wrong laws, parameters, dimensions, dataset
content, escaped paths, stale lineage, and altered interval policy fail closed. All 16
checks and registered test #593 pass with byte-exact installed execution. Receipt:
`e59b573aebe5e3c885ebe7447300fbd883c96318324a7451665cd1b333f138cc`.
Evidence identity:
`0ecaa226c6b9471b0845a54040c1329b2baa6e981a02e23a9cbcd7678cff6654`.

These are feasible-set equations, not identified parameters or proof that the law is
physically true. No training, dispatch, safety approval, deployment, or physical
execution occurred. Overall remains 94.40%.

## Gate 4 result

Gate 4 analyzes the six-by-three interval regressor after dimensionless midpoint
column-L2 scaling. A deterministic Jacobi eigensolver produces singular values
`1.525249`, `0.723977`, and `0.386617`. Coefficient interval radii induce a normalized
Frobenius perturbation bound of `0.022350`; Weyl's inequality therefore certifies a
smallest singular-value lower bound of `0.364267`, above the frozen `0.1` threshold.
The uncertainty-aware condition-number upper bound is `4.248524`, below `10`.

Mass, damping, and stiffness are all observable under the complete excitation set.
The mass–stiffness correlation is `-0.849769` and is explicitly reported rather than
hidden. Using only the low-diversity release trajectory fails full-rank certification,
and widening coefficient uncertainty destroys rather than improves the certificate.

All 16 checks and registered test #594 pass with byte-exact installed execution.
Receipt: `1a81cf0386b2407961a11aeac0c11a2c2c31bc617e3406b3dde4cdd8c2e87c71`.
Evidence identity:
`fe9a0666ebf241397af1419fd594e0306c64c9bf765fd21d5dcad3c671067961`.

No parameter point or interval estimate is emitted yet. This is a fixture-bound
observability certificate, not external calibration, training, physical truth, or
deployment authority. Overall remains 94.40%.

## Gate 5 result

Gate 5 performs outward-rounded interval Gauss–Seidel contraction over the six
calibration equations. The declared prior box is mass `[1, 3]`, damping `[0, 1.5]`,
and stiffness `[2, 6]`, with explicit positive/nonnegative physical domains. After 28
deterministic sweeps, the outer enclosure is:

- mass: `[1.7993038215, 2.1916950720]`
- damping: `[0, 1.0992276242]`
- stiffness: `[3.4974421507, 4.5022609239]`

The resulting box occupies `0.0361171` of the prior volume. The known fixture point
remains enclosed and satisfies all six constraints. Eighty-three self-verifying
contraction witnesses bind every removed range to the exact transition constraint
that justified it. Negative physical priors, zero-width/reversed/nonfinite intervals,
dimension mismatch, infeasible boxes or probes, and lineage/policy substitutions fail
closed.

All 16 checks and registered test #595 pass with byte-exact installed execution.
Receipt: `0d4513eec2e92c9d3dbe84112a3bf66515902200e71e235365d4b0dceef83c62`.
Evidence identity:
`bc4561f3b17907595464b4ea1d8dc3a090b3ed88c098471ba30240d00f737be6`.

This box is a necessary outer enclosure: every surviving solution lies inside it, but
not every point inside is claimed feasible. It is fixture-bound parameter-set
identification, not exact truth, external calibration, training, or authority.
Overall remains 94.40%.

## Gate 6 result

Gate 6 identifies contact parameters using event-specific hybrid semantics. Two
strictly closing/separating impacts constrain restitution through post-impact speed
divided by closing speed. Two definite sliding events constrain Coulomb friction by
the absolute tangential-to-normal impulse ratio. A sticking event supplies only a
one-sided friction lower bound. One uncertain zero-slip event retains the union of
stick and slide explanations rather than intersecting or selecting them.

The final contact outer intervals are Coulomb friction
`[0.4962593516, 0.5037593985]` and normal restitution
`[0.3910891089, 0.4090909091]`. Six events retain seven mode branches; the ambiguous
event explicitly carries both `stick` and `slide`. Every event certificate is
content-addressed, and event storage permutations preserve the complete receipt.

Wrong dimensions or frames, duplicate/unknown events, nonpositive normal impulse,
nonclosing or nonseparating impact, impulse/slip direction mismatch, false sticking,
mode-collapse attempts, empty priors, content substitution, path escape, and stale
lineage fail closed. All 16 checks and registered test #596 pass with byte-exact
installed execution. Receipt:
`f8f3739ffb5d220d810770d5c72f420544c83246fe6432d76e01928ab82b546b`.
Evidence identity:
`731e109b6d4193a6c9391074bf6ded43f98b640069604b8ae2b537075ddaa3a4`.

This remains fixture-bound contact identification, not exact material truth, external
calibration, safety certification, dispatch, or physical execution. Overall remains
94.40%.

## Gate 7 result

Gate 7 freezes the Gate 5–6 parameter intervals and evaluates only disjoint held-out
identities. The previously untouched `validation-positive-pulse` trajectory supplies
three new force interventions. Three separately content-addressed contact cases cover
an unseen impact speed, sliding normal load, and sticking load. None of their IDs
appear in calibration constraints or contact-identification events.

All three observed next-velocity intervals are subsets of the smooth predictions.
The held-out impact velocity and sliding impulse lie inside restitution/friction
predictions, while the sticking impulse remains below the robust friction capacity.
Every identified prediction/capacity width is at most `0.05`. Their aggregate width
is `0.0316906` of the declared-prior baseline, and no held-out value updates an
identified interval.

This gate initially exposed inconsistent hand-entered validation transitions. Only
the untouched validation records were corrected, after which Gates 2–6 were replayed
and all lineage hashes regenerated. Smooth/contact parameter intervals remained
numerically unchanged, confirming calibration/validation isolation.

Out-of-envelope outcomes, identity leakage, wrong dimensions/frames, unknown cases,
nonimproving baselines, content substitution, path escape, and stale lineage fail
closed. All 16 checks and registered test #597 pass with byte-exact installed
execution. Receipt:
`d74e559ec1fce4151de985f1a5d0751a60301a429dc45866bd23a0d2a406ac76`.
Evidence identity:
`574c3439f847e3f79d812e8136768c0b403a23a6c21998a6d91827dec3c04405`.

This is repository-fixture held-out validation, not independent external evaluation,
real-world calibration, safety approval, or deployment authority. Overall remains
94.40%.

## Gate 8 result

Gate 8 binds the exact held-out, smooth-contraction, and hybrid-contact receipts and
emits a content-addressed typed revision for mass, damping, stiffness, Coulomb
friction, and normal restitution. Damping and stiffness become native Round 657
compiler bindings; mass, friction, and restitution remain explicitly dimensioned
supplemental bindings. The exact Round 657 seven-family law bytes remain immutable.

The existing Round 657 dimension compiler and interval evaluator are reused for both
identified and declared-prior bindings. Five consequence families—elastic energy,
damping force, smooth next velocity, impact velocity, and sliding impulse—are no
wider under the identified sets. Their aggregate width ratio is
`0.42593083690720157`. A corrected smooth law divides the complete net force
`u - c*v - k*x` by mass before time integration.

Lineage, certificate, policy, law-source, base-binding, prior, probe-domain, and path
substitutions fail closed. The deterministic zero-code CLI preserves every input.
All 16 checks and registered test #598 pass. Revision receipt:
`3935e4d89ef59bf0243c5a99c5ab778d7c86e2a3866466b2569bfbe35a85f78f`.
Evidence identity:
`76366b031dbf5e7e41f9a69beee0806f6b6c07736ce01aaae70873820860a0fe`.

This remains fixture calibration and a proposal-only law revision. It performs no
training or physical execution and grants no safety, dispatch, or deployment
authority. Overall remains 94.40%.

## Gate 9 result

Gate 9 implements a content-addressed four-event lifecycle. Sequence 1 loads and
exactly reproduces Gate 8. Sequence 2 consumes a fresh declarative request with wider
priors and changed probes, producing a distinct revision and consequence receipt.
Sequence 3 deletes the active law and abstains without retaining a stale receipt.
Sequence 4 reloads the original content through fresh recomputation.

Strict sequence and per-key revision monotonicity, bounded path confinement, exact
content hashes, resource limits, predecessor verification, and request validation are
enforced. Stale events, unknown operations/deletes, escaped paths, substitutions, and
fresh-but-invalid requests fail closed. All 16 checks and registered test #599 pass.
Lifecycle receipt:
`ae213a3ed16fc9d37749cc16eb32248785d350d81b356bc48e6ddfb6a126f6fd`.
Evidence identity:
`59afaa7adf8a667d63d0686f3c5375e30085d7eb8a7336cb37a4ab2cfb01b933`.

## Gate 10 result

Gate 10 seals the complete bounded identification chain. All nine scientific
harnesses replay 144/144 checks with stable evidence identities. Nine Python modules,
nine CLIs, nine policies, and ten examples have byte-exact clean-install parity. The
Round 657 predecessor seal is unchanged, strict Python and native builds pass, and
the complete preseal regression passes 599/599 tests in 3,114 seconds. The installed
zero-code Gate 9 lifecycle reproduces the source receipt. Registered seal test #600
passes, closing the round at 160/160 checks. Seal identity:
`ea099195af14bbab682969a4a149fb78eecab8b59803e7b9e779bfa72fd51a40`.

The seal proves a repository-fixture mechanism for evidence-bound typed parameter-set
revision. It does not prove authentic external calibration, learned quality, robot
hardware performance, independent safety, deployment readiness, or physical
authority. Overall product completion remains 94.40%; actual training remains 2%.
