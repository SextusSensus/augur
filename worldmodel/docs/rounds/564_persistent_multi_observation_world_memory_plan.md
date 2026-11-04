# Round 564 persistent multi-observation world memory: preregistered plan

Status: preregistered  
Proposed ABI: v227

## Objective

Compose ABI v196 structured observation ingress with ABI v226 unified world state so
the system can update one persistent nonvisual environment across multiple observation
ticks. The update has the form

\[
M_{t+1}=U(M_t,O_{t+1},A_{t+1},R_{t+1};\tau_o,\tau_r),
\]

where `M` is persistent entity/relation memory, `O` is the already validated physical
snapshot, `A` is explicit entity association/lifecycle evidence, `R` is explicit
relation evidence, and the two `tau` values are declared occlusion and retirement
horizons.

This round deliberately accepts stable entity association from an external adapter.
It must not claim that consuming an entity ID proves raw-sensor perception, semantic
recognition, or general data association.

## State-transition semantics

For each prior entity ID, exactly one of the following applies:

1. **Observed:** refresh its observation tick and supplied entity fields, replace any
   matching physical channels with ABI v196 fused intervals, and mark it active.
2. **Unseen but within occlusion horizon:** preserve its last physical state, mark it
   occluded, set `observed=0`, and keep explicit age evidence.
3. **Unseen beyond occlusion but within retirement horizon:** retain a hypothesized
   record with no observation claim.
4. **Explicitly deleted or beyond retirement horizon:** remove it and emit a deletion
   receipt. Silence alone never means immediate deletion.
5. **New:** admit a previously unseen, explicitly associated entity with provenance
   and valid fused channels.

Relations are refreshed, persisted, hypothesized, or retired independently, but no
relation may survive when either endpoint has been retired. An explicit relation
removal takes precedence over persistence.

## Required gates

1. Freeze portable C layouts for entity evidence, relation evidence, update request,
   per-record receipts, persistent world certificate, and compact summary.
2. Bind the prior ABI v226 world and ABI v196 ingress certificate by byte identities,
   model, embodiment, action space, frame, clock, and monotonically increasing tick.
3. Require canonical, duplicate-free entity and relation evidence; reject ambiguous
   multiple updates for one persistent ID.
4. Preserve IDs across observed, occluded, and hypothesized states and assign no
   identity merely from proximity.
5. Replace ABI v226 physical entity fields only from matching, dimensionally typed
   ABI v196 channels; never silently reinterpret units or components.
6. Implement bounded occlusion and retirement using exact tick differences, including
   overflow-safe comparisons.
7. Retain relation endpoint integrity and canonical ordering after creation/removal.
8. Emit explicit observed, persisted, occluded, hypothesized, created, and retired
   counts and receipts.
9. Reject conflicting/incomplete ingress, stale lineage, time regression, duplicate
   evidence, invalid endpoint, capacity overflow, and recursive output aliasing without
   changing either output.
10. Prove permutation invariance of evidence order, byte-identical replay, C layout,
    strict Windows/Linux builds, sanitizer cleanliness, installed SDK use, metadata,
    and public-header parity.

## First fixtures

- Observe the same object at three increasing ticks and preserve one entity ID.
- Miss one observation and reacquire the object inside the occlusion horizon.
- Age an object through active -> occluded -> hypothesized -> retired states.
- Preserve a support relation while both endpoints persist, then remove it when one
  endpoint retires.
- Create a new object from explicit association evidence.
- Reject duplicate association, regressed time, mismatched frame/clock, stale content
  identity, conflicting ABI v196 ingress, invalid relation endpoints, and capacity
  overflow atomically.

## Claim boundary

Passing establishes deterministic persistent memory over structured observations with
explicit association evidence. It does not establish image/video processing, learned
object recognition, globally optimal data association, calibrated sensor uncertainty,
complete environment understanding, causal discovery, planning, safety, or execution.

## Progress accounting

No product percentage is awarded for this plan. A tracker change is allowed only after
the ABI, lifecycle fixtures, portability gates, and repository regression are sealed.
