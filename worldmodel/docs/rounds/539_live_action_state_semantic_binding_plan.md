# Round 539 live action-state semantic binding: sealed evidence

Status: sealed; preregistered before implementation  
Target ABI: v202

## Objective

Restore the exact physical entity, component, quantity, and unit semantics that must
connect a body-coordinate ABI v199 proposal to the current ABI v196 physical state.
Bind the result to the complete ABI v201 temporal-feasibility certificate and its ABI
v200 revalidation lineage. This is a semantic join required before higher-order
dynamics, collision, or controller reasoning; it is not itself a feasibility proof.

## Gap established by audit

ABI v198 action coordinates identify canonical physical entities, while ABI v199
materialization intentionally publishes target body channels. ABI v199 retains the
source coordinate IDs but not their entity/component tuple. Consequently a downstream
gate cannot yet prove which measured joint or object state corresponds to a target
body channel. Older rate and temporal ABIs are tied to earlier trajectory/proposal
lineages and cannot repair this live-path identity gap.

## Semantic and mathematical contract

For each target channel, reconstruct the unique source ABI v198 action coordinate by
its retained coordinate ID. Position actions have a direct state analogue:

- robot joint position $\leftrightarrow$ joint-position state;
- object position component $j\leftrightarrow$ object-position component $j$.

Velocity actions similarly bind robot-joint velocity or object linear velocity.
Effort, gripper, and virtual-control actions have no universal state analogue in the
ABI v127 physical-state vocabulary and must be marked explicitly as such—never
silently treated as position or velocity.

For a direct state analogue with canonical interval $[l,u]$, action-map sign
$s\in\{-1,1\}$, and positive scale $a$, publish the body-coordinate state interval

$$[l',u']=[\min(sa l,sa u),\max(sa l,sa u)].$$

The declared target unit and transformation must agree with the exact ABI v186
manifest and ABI v199 interface used by materialization.

## Required gates

1. Export a fixed-capacity C17 ABI v202.
2. Require feasible ABI v201, current ABI v200, materialized ABI v199, complete ABI
   v198 inference, its exact action schema, current ABI v196 ingress, exact ABI v186
   adapter manifest, and exact ABI v199 interface.
3. Reconstruct and verify all content identities and mutual lineage.
4. Join channels by retained coordinate ID and target channel ID, never array
   coincidence alone.
5. Enforce unique source/target mappings, exact entity/component/quantity/unit
   semantics, finite intervals, and overflow-safe sign/scale transformation.
6. Distinguish direct kinematic state analogues from action kinds with no universal
   state analogue.
7. Test robot and virtual targets, mapping permutation/sign/scale, interval reversal
   under negative sign, mixed supported/unsupported action kinds, and declaration
   permutation where permitted.
8. Reject substitutions, missing or duplicate state channels, unit/kind mismatch,
   nonfinite overflow, trailing data, capacity, malformed request, and aliasing.
9. Keep dynamics, causality, collision, controller, policy, hardware, safety,
   deployment, runtime, and execution authority false.
10. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing will prove which current physical-state channel, if any, corresponds to each
body action channel and how its interval transforms into body coordinates. It will not
prove that the state estimate is correct, an effort command has achieved torque,
actions are dynamically reachable, trajectories are collision-free, controllers are
stable, or execution is safe or authorized.

## Sealed verification

- Robot and virtual targets pass with nontrivial permutation, negative sign, and
  positive scale.
- Position and velocity receive direct state relations; effort remains explicitly
  without a standard ABI v127 analogue.
- Missing state abstains; relabeling, unit mismatch, nonfinite transform, duplicate or
  trailing declarations, substitution, malformed input, and aliasing are covered.
- Complete suites pass 221/221 on Windows and 222/222 on Ubuntu 24.04 Linux.
- Independent installed consumers report ABI v202 and all 201 installed public
  headers are byte-identical to source on both platforms.
- Every authority field remains false.
