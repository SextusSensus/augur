# Round 536 live embodiment-action materialization: sealed evidence

Status: sealed; preregistered before implementation  
Target ABI: v199

## Objective

Transform one complete ABI v198 canonical action proposal into declared robot or
virtual-body coordinates using an adapter already proven conformant by ABI v186. The
result remains a proposal and must not bypass live-state revalidation, safety policy,
controller arbitration, or hardware authorization.

## Gap being closed

ABI v186 verifies state/action mapping with sealed probes but exposes no runtime
mapping function. The ABI v55 and ABI v105 typed-action paths are bound to older
recommendation-candidate lineages, not to an authenticated ABI v198 provider result.
Reusing those interfaces by inventing a candidate certificate would destroy lineage.

## Required gates

1. Export a fixed-capacity C17 ABI v199.
2. Require a complete ABI v198 proposal and its exact canonical-action schema.
3. Require the exact ABI v186 adapter manifest and a complete conformant ABI v186
   certificate whose identities, target class, dimensions, and schemas agree.
4. Bind a target interface declaring embodiment, action space, target schema, channel
   identity, control kind, and target unit for every output coordinate.
5. Apply exactly the ABI v186 permutation/sign/positive-scale mapping; do not learn or
   infer an adapter at runtime.
6. Reject nonfinite mappings and abstain—not saturate—when any mapped proposal exceeds
   a declared target bound.
7. Require a bijective complete mapping and canonical zero in every unused slot.
8. Preserve provider-result, adapter, interface, embodiment, and action-space lineage
   in the certificate.
9. Exercise robot and virtual mappings, permutations, signs, scales, bounds, and
   provider/action-schema substitution.
10. Reject malformed, duplicate-axis, nonfinite, identity, alias, capacity, and
    trailing-data cases atomically.
11. Keep runtime-active, controller, policy, hardware, safety, deployment, and
    execution authority false.
12. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing this round proves deterministic conversion of an authenticated canonical
proposal into declared body coordinates through a previously conformance-tested
adapter. It does not prove the live state is still current, the proposal is safe, the
controller will accept it, the hardware matches the declaration, or execution is
authorized.

## Post-implementation audit correction

ABI v186 names the registered canonical-action schema, whereas ABI v198 binds the
complete live schema by content identity. These identities are intentionally distinct.
ABI v199 therefore requires both: `schema_id` must equal the ABI v186 registered
identity, while the request and interface bind the full ABI v198 schema content. This
prevents either registration lineage or exact live coordinate semantics from being
discarded during the join.

## Sealed verification

- Robot and virtual target mappings pass with permutation, sign, positive scale,
  target bounds, and deterministic repeated output.
- Unavailable targets and target-bound violations abstain and publish no action values.
- Schema/provider substitution, target mismatch, duplicate target axes, duplicate
  channels, nonfinite overflow, unused-slot data, trailing schema data, false
  conformance, malformed requests, and output aliasing are rejected or abstain at the
  preregistered boundary.
- Complete suites pass 215/215 on Windows and 216/216 on Ubuntu 24.04 Linux.
- Independent installed consumers report ABI v199; all 198 installed public headers
  are byte-identical to source on both platforms.
- Controller, policy, hardware, safety, deployment, runtime-active, and execution
  authority remain false.
