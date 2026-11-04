# Round 415 preregistration: canonical dynamic-envelope coupling layer

## Objective

Canonicalize ABI v59 conservative interval dynamics as a typed parent of canonical ABI
v78, but only after proving the native receipt retains sufficient dynamics witnesses.

## Dependency audit

The current ABI v59 certificate retains derived force intervals and limits but not the
mass matrix intervals or bias, gravity, contact and disturbance intervals used to derive
them. Round 415 must first correct this evidence gap. Canonical ABI v79 will not be assigned
until those witnesses are retained and the native dependency chain passes.

## Contract after correction

Encode status, dimension, force unit, dynamics model/parameter/provenance and state
identities, candidate/action space, the symmetric interval mass matrix, every additive
dynamics interval, derived outward-rounded force intervals and limits, plus child tuple

`(kind=temporal_channel_envelope, logical_abi=58, canonical_abi=78,
id=H(E_58(temporal)))`.

The resolver must independently verify symmetry, strict interval diagonal dominance,
all derived force bounds, and force-limit feasibility from retained witnesses.

## Gates

1. audit and correct ABI v59 witness sufficiency before canonical assignment;
2. replay coupled, permuted, force-escape and upstream-abstention receipts byte for byte;
3. recompute and bind the canonical ABI v78 child digest and acceleration bounds;
4. validate complete finite interval dynamics terms and channel bijection;
5. recompute symmetry and strict interval diagonal dominance;
6. recompute exact outward-rounded force intervals and feasibility;
7. prove row-order-independent identity and exclude inactive matrix capacity;
8. reject wrong child, malformed, incomplete, non-SPD, NaN and capacity failures atomically;
9. report variable parent and complete descendant graph sizes;
10. deterministic C17/package API with command and execution authority false.

## Claim boundary

Passing will establish canonical ABI v59 over ABI v78 through v70. It will certify supplied
conservative interval dynamics, not identify a dynamics model, control a robot, produce a
device command, approve hardware, deliver commands, or authorize execution.
