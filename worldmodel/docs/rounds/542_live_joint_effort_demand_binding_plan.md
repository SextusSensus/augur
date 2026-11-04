# Round 542 live joint-effort demand binding: sealed plan

Status: sealed after preregistered implementation  
Target ABI: v205

## Objective

Construct dimensionally correct live joint-effort demand records for robot targets by
joining each ABI v204 torque or force action to the current velocity interval of the
same physical joint. This is the required semantic input boundary before robust
actuator effort-speed evaluation.

## Gap established by audit

ABI v204 distinguishes torque from linear force, but neither an effort command nor
its adapter scale supplies joint speed. The legacy ABI v10 actuator model evaluates a
pair consisting of required joint effort and joint velocity. Applying an effort
channel's sign/scale transform to velocity would be dimensionally invalid. Moreover,
ABI v202 intentionally labels effort as having no direct state analogue; effort must
instead be paired with a separate velocity observation belonging to the same joint.

## Mathematical contract

For every target action channel $j$ whose ABI v204 dimension is torque or force, let
$i$ be its exact canonical source coordinate and $e_i$ its canonical proposed value.
Let the ABI v202 relation identify physical joint and component $(b_i,c_i)$. The
current ABI v196 snapshot must contain exactly one velocity channel with the same
identity tuple:

$$
(b_i,\operatorname{robot\_joint},
 \operatorname{joint\_velocity},c_i,u_i^v).
$$

Torque requires angular velocity in radians per second; force requires linear joint
velocity in metres per second. The output demand is

$$E_j=(j,b_i,c_i,d_i,e_i,[v_i^-,v_i^+]),$$

where $d_i\in\{\text{torque},\text{force}\}$. The effort value is taken from the exact
canonical ABI v198 provider proposal, not reconstructed from a target-unit value.
The velocity interval is taken from the exact current physical snapshot, not
transformed by the effort adapter.

## Required gates

1. Export a fixed-capacity C17 ABI v205.
2. Require exact content identities for the bound ABI v204 certificate, ABI v202
   semantic binding, ABI v199 materialization, ABI v198 inference result and schema,
   and ABI v196 current ingress certificate.
3. Require all embedded lineage identities and stable IDs to agree transitively.
4. Accept robot targets only; virtual targets abstain as unsupported for this physical
   joint-effort contract.
5. Select only explicit torque and force descriptors; do not reinterpret position,
   velocity, gripper, normalized, or opaque channels as effort.
6. Require an effort action kind, robot-joint entity, exact source coordinate and
   target channel identities, finite canonical proposal value, and exact unit/
   dimension agreement.
7. Match exactly one current joint-velocity channel by entity ID, entity kind,
   quantity kind, and component index.
8. Require radians per second for torque-bearing revolute coordinates and metres per
   second for force-bearing prismatic coordinates.
9. Preserve the complete current velocity interval and reject nonfinite or inverted
   intervals; do not collapse it to a nominal point.
10. Exercise mixed torque/force channels, nontrivial action permutation, snapshot
    permutation, negative effort adapter sign, interval endpoints, robot/virtual
    separation, missing/duplicate/wrong-unit velocity, relabeling, numeric unit-code
    collision, trailing data, capacity, substitution, malformed input, aliasing, and
    byte determinism.
11. Keep actuator feasibility, transmission correctness, calibration correctness,
    dynamics, collision, controller, hardware, safety, deployment, runtime, and
    execution authority false.
12. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing will prove that each live canonical joint-effort proposal is paired with the
correct current same-joint velocity interval under exact lineage. It will not prove
that the provider's effort is dynamically required, that a transmission is calibrated,
that an actuator can supply the demand throughout the interval, or that the command is
safe or authorized. Robust actuator-envelope evaluation remains the next layer.
