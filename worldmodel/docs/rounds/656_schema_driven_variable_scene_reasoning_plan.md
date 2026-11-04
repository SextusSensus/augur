# Round 656 — Schema-Driven Variable-Scene Physical Reasoning

Status: sealed on 2026-08-21.

Final result: Gates 1–10 pass 160/160 frozen checks in registered tests #571–580.

## Scientific purpose

Round 655 proves a complete nonvisual environment-affordance chain for one bounded
six-entity scene and five named action families. It does not prove that the reasoning
system can accept a different number of entities, new declared entity types, or new
compositions of already supported physical predicates without changing Python code.

Round 656 replaces that fixture-bound surface with a schema-driven variable-scene
contract. Structured sensor, simulator, robot, or virtual-experience adapters may
declare entity types, geometry models, physical quantities, relation operators,
affordance predicates, and causal effects in data. The reasoning kernel must validate
those declarations, instantiate only supported mathematics, preserve uncertainty and
lineage, and abstain on unknown or incomplete semantics.

This is not unrestricted natural-language understanding. Generality is measured over
a frozen typed grammar and held-out compositions, not by accepting arbitrary labels.

## Mathematical invariants

Every scalar interval is a nonempty compact set

\[
X=[\underline{x},\overline{x}],\qquad
-\infty<\underline{x}\leq\overline{x}<\infty.
\]

Every vector quantity declares SI dimensions, reference frame, and component order.
For a relation operator \(R\), a certificate is valid only when its declared domain,
geometry prerequisites, uncertainty propagation rule, tolerance, and truth semantics
are complete. An affordance is a conjunction of certified predicates and capability
bounds, not a type label:

\[
\mathcal A(a,x)=\bigwedge_k R_k(x)\;\land\;C_a(x)\;\land\;F_a(x).
\]

Variable-cardinality permutation invariance requires that relabeling entity storage
order changes neither canonical scene identity nor certified physical conclusions.

## Frozen gates

1. Variable-scene schema, mathematical invariants, resource bounds, and claim boundary.
2. Declarative entity-type registry and variable-cardinality scene ingestion.
3. Schema-instantiated physical relation operator registry.
4. Declarative affordance predicate/effect compilation.
5. Held-out entity-count and storage-permutation generalization.
6. Held-out relation/affordance composition without code changes.
7. Variable-scene joint reachable consequences and universal constraints.
8. Robust goal-conditioned selection across variable scenes and embodiments.
9. Fresh dynamic zero-code provider with add/update/delete and abstention controls.
10. Clean packaging, installed parity, predecessor preservation, and regression seal.

Every gate must pass 16 frozen checks. Unknown geometry, unsupported operator,
dimension mismatch, frame ambiguity, invalid interval, unresolved identity, incomplete
predicate set, resource exhaustion, stale state, or insufficient robust margin must
fail closed.

The round does not process images or video, train weights, claim open-world semantic
understanding, dispatch hardware, approve safety, deploy a model, or authorize physical
execution. Overall product completion remains 94.40% until external evidence changes.

## Gate 1 result

Gate 1 binds the exact sealed Round 655 predecessor and freezes a variable-cardinality
grammar supporting 1–256 entities, at most 4,096 relation queries, and at most 1,024
action candidates. Entity types are six-field data descriptors rather than fixed
Python classes. Five geometry models and seven physical relation kernels are explicit.

Six quantity invariants require finite ordered closed intervals, SI dimension vectors,
reference frames, vector component order, and preservation of uncertainty. Relation
operators require typed domains, geometry prerequisites, uncertainty propagation,
tolerances, and truth semantics. Affordances require typed actor/target domains,
capabilities, predicate conjunctions, matched causal effects, constraint families, and
failure semantics.

Permutation invariance, directional relations, dimension agreement, matched causal
interventions, complete reachable consequences, and robust dominance are frozen.
Ten explicit conditions mandate abstention. Cardinality, schema, mathematics,
composition, claim, modality, authority, and predecessor attacks all fail closed.

The zero-code CLI is deterministic and preserves its inputs. All 16 checks and
registered test #571 pass. Receipt:
`c37e29acbf7bdb672b64b9ab4d390ee2abd365d26698f0d8f9f584a718c06ee1`.
Evidence identity:
`8ecaa26d3e7fc17f593552db702304b7394170dd106d54bc259c351b3171904d`.

Gate 1 materializes obligations only. It constructs no scene, evaluates no relation or
affordance, emits no proposal, and performs no training, hardware dispatch, safety
approval, deployment, or physical execution. Overall remains 94.40%.

## Gate 2 frozen inputs

Before Gate 2 implementation, two benchmark scenes are frozen at cardinalities four
and nine. Together they declare seven entity types and exercise all five Gate 1
geometry models. Eight storage-order permutations per scene must produce identical
canonical scene identities. Duplicate identity, undeclared type, unsupported geometry,
invalid interval, dimension/frame error, missing quantity, budget excess, stale state,
and predecessor mismatch must fail closed.

Policy SHA-256:
`b3cdf11261039888aa594fe0046d1e4d202cf52c43abd700e47718651db5e7e4`.
Benchmark SHA-256:
`d217966317a1971568cb4bdad4594712268bb46abab37677ace538f891705262`.

The original pre-execution benchmark draft hash was
`280e31b566863818eab2aff28dcb9ed5b2fe5aaff1fe596492a6567442004a41`.
The scientific audit found that geometry models were declared by type but their
instance parameters were absent. Before any Gate 2 execution, the benchmark was
corrected to require and provide dimensioned geometry and physical-property fields;
the replacement hash above is authoritative.

## Gate 2 result

Gate 2 canonicalizes seven data-declared entity types and three dimensioned quantity
definitions into registry identity
`624c014a21f43095f3bd2c167aa1ab9dd543b3fdce120a31d66bdf91d1df29e9`.
It materializes a four-entity compact workcell and a nine-entity shared aisle, for
thirteen entities covering all seven declared types and all five geometry models.

Every entity supplies its declared state quantities, physical-property intervals, and
geometry parameters. State intervals are finite and ordered, quantities bind seven-axis
SI dimension vectors and component order, frames are explicit, identities are unique,
and sequences/timestamps are fresh. Canonical entity sorting makes all sixteen frozen
storage-order permutations preserve the exact scene identities.

Duplicate identity, undeclared type, unsupported geometry, invalid interval,
dimension/frame corruption, missing geometry, stale sequence, and predecessor attacks
fail closed. Source and installed module, CLI, policy, and benchmark are byte-identical;
installed execution reproduces the source receipt. All 16 checks and registered test
#572 pass. Receipt:
`1f61e7cdfa992a9364ef2d88e59463e221aca49156da352ae286c31729198e8f`.
Evidence identity:
`f54997a80892aaaa55c106ba03efeb5e69545e8215bb4ddddff8f1ab7f33da30`.

This proves bounded schema-driven ingestion for two repository fixtures, not relation
certification, affordance reasoning, open-world generalization, training, hardware
dispatch, safety approval, deployment, or physical execution. Overall remains 94.40%.

## Gate 3 result

Gate 3 instantiates all seven declared relation kernels over typed entities in the two
Gate 2 scenes. Every operator binds its domain geometry, prerequisites, uncertainty
rule, dimensioned tolerance, and truth semantics. Seven content-bound certificates
produce five true, one false, and one unresolved result.

The parcel/bench surface gap is [-0.01, 0.01] m within a 0.015 m contact tolerance.
Projected containment margins are 0.53 m and 0.33 m. Arm-to-parcel interval distance
has upper bound 0.764461 m against a 0.8 m reach capability. Attachment remains
unresolved because proximity is never treated as an attachment receipt. Removing the
certified support changes vertical acceleration from [0, 0] to [-9.82, -9.80] m/s².

Over a closed 0.5 s horizon, base/person relative motion retains 0.49 m horizontal
clearance against a 0.05 m requirement. The bollard is certified not to occlude the
base-to-door ray: its uncertainty-inflated distance lower bound is 0.259095 m versus a
0.19 m inflated radius/tolerance threshold.

Operator, domain, geometry, uncertainty, tolerance, entity, scene, and predecessor
attacks fail closed. Source and installed module, CLI, policy, and benchmark are
byte-identical; installed execution reproduces the source receipt. All 16 checks and
registered test #573 pass. Receipt:
`fcb4f7d1b0059a67a328a76b4b5ab8c403ed70852623157120a8774e75c2d215`.
Evidence identity:
`e8d4a0a31a3e0b2e5c9886414fbd1b835165a85e1aac8e71c13bf5bdaab46bfa`.

These are seven bounded physical relation witnesses, not affordances, arbitrary-scene
generalization, training, proposals, hardware dispatch, safety approval, deployment,
or physical execution. Overall remains 94.40%.

## Gate 4 result

Gate 4 compiles five action-name-agnostic affordance descriptors through a generic
four-form predicate grammar: certified relation truth, actor capability presence,
dimensioned property upper bounds, and dimensioned geometry full-extent bounds.
Sixteen predicate certificates yield three available and two unresolved affordances.

Pick is available only because reach, manipulation capability, 1.2 kg worst-case mass
against a 2 kg limit, and 0.10 m full extent against a 0.12 m aperture all pass. Passage
requires swept clearance and locomotion. Stabilization requires contact, overlap,
dependency, and manipulation. Place remains unresolved because attachment has no
explicit receipt. Open remains unresolved because its required reach relation is absent.

Every descriptor carries a typed causal-effect schema and constraint families, but no
effect is executed. Repeated physical predicates share content identities, while all
five complete affordance certificates remain distinct. Grammar, predicate, entity,
capability, dimension, effect, resource, and predecessor attacks fail closed.

Source and installed module, CLI, policy, and benchmark are byte-identical; installed
execution reproduces the source receipt. All 16 checks and registered test #574 pass.
Receipt:
`9b103e3d599d0f1e884b54a800c493f3a05ec92ecd5ea7406cedb5d4943e7cf3`.
Evidence identity:
`2818abe71e11d9056b7c112f0b0df801b51b42230ce83c71b52ad49a4ce9e7a1`.

This is declarative conditional-affordance compilation, not effect execution, action
selection, open-world action understanding, training, hardware dispatch, safety
approval, deployment, or physical execution. Overall remains 94.40%.

## Gate 5 result

Gate 5 reuses the exact Gate 2 type-registry identity and schema-driven ingestion
substrate on two inputs frozen outside the Gate 2 fixtures. The new scenes contain six
and twelve entities rather than four and nine. All eighteen entity identifiers and both
scene identifiers are unseen, while the compositions cover all seven declared types
and all five supported geometry models.

Every held-out entity preserves its required dimensioned state, physical-property
intervals, and geometry parameters. Twelve storage permutations per scene—twenty-four
total—and both scene storage orders preserve exact canonical identities. Training-scene
reuse, duplicate identity, undeclared type, missing quantity/physics/geometry, invalid
interval, frame mismatch, and predecessor attacks fail closed.

Source and installed module, CLI, policy, base registry, and held-out scenes are
byte-identical; installed execution reproduces the source receipt. All 16 checks and
registered test #575 pass. Receipt:
`5ea5e0af241a5af4454eefe306939c2950c2fdd30f9fb58e4612a034e3b5bd80`.
Evidence identity:
`8ed11c913794ff698fd5bda820916d7eb956467c746de1f6b1f7ebbe09ee07cd`.

This demonstrates new cardinalities, identifiers, and type compositions under an
unchanged declared grammar. It does not demonstrate new type semantics, learned or
open-world generalization, relation/affordance reasoning on the held-out scenes,
training, hardware dispatch, safety approval, deployment, or physical execution.
Overall remains 94.40%.

## Gate 6 result

Gate 6 applies the seven relation kernels and generic affordance predicates to the
held-out twelve-entity crowded-aisle scene. It produces two true, three false, and two
unresolved physical relations, followed by two available, two unavailable, and one
unresolved affordance.

The parcel is 0.5 m away from the bench surface and has a -0.31 m projected x margin,
so support predicates fail. Arm-to-parcel interval reach remains valid with 0.1795 m
robust margin, but lift is unavailable because worst-case mass 2.1 kg exceeds the
declared 2 kg bound. Attachment and dependency remain unresolved. Moving-agent
clearance is robustly positive, while the bollard is certified not to occlude the door.
Accordingly passage and door observation are available, placement is unresolved, and
lift/support are unavailable.

All certificates are content-bound; operator, entity, domain, geometry, predicate,
effect, resource, and predecessor attacks fail closed. Source and installed module,
CLI, policy, and held-out data are byte-identical; installed execution reproduces the
source receipt. All 16 checks and registered test #576 pass. Receipt:
`68e5794ef2e8e98275f987b8ad8d93b146b031c954e28bf7794a4a8fb15144ae`.
Evidence identity:
`df25abb733699d35598da6b47a3787f69dc4af90ece6cf313e1ac0b9525a21f6`.

This is finite held-out composition under existing semantics, not learned or open-world
generalization, effect execution, action selection, training, hardware dispatch,
safety approval, deployment, or physical execution. Overall remains 94.40%.

## Gate 7 result

Gate 7 converts only the two Gate 6 affordances certified as available into joint,
action-conditioned reachable consequences. Passage retains lower, midpoint, and upper
person-motion hypotheses; door observation retains a nonmutating observation-hold
branch. Every branch carries all twelve entities over three time slices and both
adjacent tube hulls. The three unavailable or unresolved affordances receive no
reachable branch.

Five constraint families—entity completeness, finite ordered intervals, forbidden-pair
collision clearance, capability eligibility, and effect semantics—are evaluated on
all 20 slice/tube domains. All 100 family verdicts pass. Forty forbidden-pair checks
retain at least `0.3386887232248307 m` clearance, above the frozen `0.05 m` requirement.
The loader recomputes actual entity cardinality and canonical scene identity, and
freezes the complete policy bytes; lineage, disposition, scene deletion, grid, action,
collision-pair, expected-count, and resource-limit attacks fail closed.

All 16 checks and registered test #577 pass. Receipt:
`90e1f797a203fa2e511205cf0c941bdf4ae1a712b1583c7a135a5e18c15c625c`.
Evidence identity:
`bd0e0a9622361c89ebc7c794866e714c5344cd666a9dff833b56b2e4f01854f2`.

This is bounded analytical rollout and universal constraint evidence, not learned
prediction, independent safety approval, action selection, training, dispatch,
deployment, or physical execution. Overall remains 94.40%.

## Gate 8 result

Gate 8 evaluates two explicit goals rather than assigning one fixed preference to an
action name. `advance-through-aisle` selects `pass-person-c`; `resolve-door-state`
selects `observe-door-d`. Each candidate is evaluated against every retained Gate 7
physical branch and two configuration-only embodiment profiles: a warehouse mobile
manipulator and a virtual-experience agent. Both share world/action semantics while
retaining distinct effort intervals.

The robust objective combines goal failure, worst universal-clearance risk, widest
terminal branch uncertainty, and embodiment-specific effort. Eight complete
goal/candidate/embodiment scenario scores are produced. Passage dominates observation
by `0.5599043540193942` for aisle progress; observation dominates passage by
`0.6125484963040739` for door-state information, both above the frozen `0.05` margin.
The three unavailable or unresolved affordances never enter ranking.

All 16 checks and registered test #578 pass. Receipt:
`b70702cfe518df871d1850e04b29cdce2438a7d5f2114af4be06676a4e086447`.
Evidence identity:
`42cfc45905375d7da0f559df90e1156d0653f75195fc49f3b8200994aa96a33e`.

Selection is advisory. It is not a learned policy, proposal, independent safety
approval, hardware dispatch, deployment approval, or physical execution authority.
Overall remains 94.40%.

## Gate 9 result

Gate 9 accepts a fresh sequence-403 structured request containing one add, one update,
and one delete without user code or callbacks. It deletes `person-c`, updates the door
joint interval, and adds a fully declared `parcel-f`. The unchanged Gate 2 type grammar
rematerializes all twelve active entities, advances source sequence/time, and produces
fresh scene identity
`2f03961c2992b52e3fb6ebe30642a2eb4209f5b4d327da1bcc616ea335b7ef25`.

The provider recomputes arm-to-parcel interval reach and door visibility, derives a
new available lift affordance, retains observation, and invalidates passage because
its target was deleted. For the requested door-information goal it selects
`observe-door-d`; changing only the goal to parcel acquisition selects `lift-parcel-f`;
an unsupported goal abstains. Reordering the operation array preserves the complete
scene and provider receipt. Freshness, duplicate target, invalid add/update/delete,
type mutation, malformed interval, raw modality, schema, policy, and lineage attacks
fail closed.

All 16 checks and registered test #579 pass. Receipt:
`23ed2645979b4d7b1efe54879ee1c1d796cc107927d54bee1066dfbe4f728db3`.
Evidence identity:
`cf3157c28528c1ed657b371f524357b345c1058df52f2928194d7d7a53a6a991`.

The provider is structured and nonvisual. Its selection is advisory and grants no
training, proposal, independent safety, dispatch, deployment, or execution authority.
Overall remains 94.40%.

## Gate 10 result

Gate 10 seals the complete bounded Round 656 chain. All nine scientific harnesses
replay 144/144 checks without changing their evidence identities. Nine Python modules,
nine zero-code CLIs, nine policy/contract templates, and three declarative examples
match their clean-installed bytes. The installed add/update/delete journey reproduces
the exact Gate 9 receipt, the strict Python and native builds pass, and the exact
Round 655 seal remains immutable.

The complete pre-seal regression passes **579/579** tests in **3,430.76 seconds** with
zero failures, errors, or skips. Registered seal test #580 then passes. All 16 seal
checks close. Contract SHA-256:
`7e60e7e20f7e523b82242a7d2951150addebf97175daa24eb4ad1bfa381a089f`.
Seal evidence identity:
`c8251d66f2519871db4d33d5c092430d171516cfaa0c1597b3680b18f95c4fa1`.

Round 656 is sealed at 10/10 gates and 160/160 checks for its declared bounded scope.
It does not establish learned or open-world generalization, authentic training,
external evaluation, real-hardware safety, deployment, or physical execution authority.
Overall remains 94.40% and actual training remains 2%.
