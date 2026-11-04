# Round 416 preregistration: canonical continuous-actuator derating layer

## Objective

Canonicalize ABI v60 continuous electrothermal actuator capacity over canonical ABI v79,
but only after correcting its receipt to retain every physical derating witness.

## Dependency audit

The current ABI v60 receipt retains derived current and force capacity but omits motor
constant, continuous-current, transmission, efficiency, supply-voltage, back-EMF,
resistance and thermal-factor intervals. Round 416 must retain these witnesses and rebuild
the dependency chain before canonical ABI v80 is assigned.

## Contract after correction

Encode status, dimension, revision/model/provenance and sample identities, channel/actuator
bijection, all electrothermal interval witnesses, dynamics demand, derived outward-rounded
current and symmetric force capacities, plus child tuple

`(kind=dynamic_envelope_coupling, logical_abi=59, canonical_abi=79,
id=H(E_59(dynamics)))`.

The resolver must independently recompute voltage headroom, resistance-limited current,
continuous-current clipping, thermal derating, motor/transmission/efficiency capacity and
demand feasibility.

## Gates

1. audit and correct ABI v60 witness sufficiency before canonical assignment;
2. replay nominal, thermal derating, supply derating, permuted and upstream-abstention receipts;
3. recompute and bind canonical ABI v79 child digest and demand intervals;
4. validate complete finite physical intervals and channel/actuator bijection;
5. recompute exact outward-rounded current and force capacities and feasibility;
6. prove actuator-order-independent identity and exclude inactive capacity;
7. reject wrong child, malformed, incomplete, nonphysical, NaN and capacity failures atomically;
8. report variable parent and complete descendant graph sizes;
9. deterministic C17/package API;
10. preserve no-device-I/O, hardware-approval or execution authority.

## Claim boundary

Passing will establish canonical ABI v60 over ABI v79 through v70. It certifies supplied
continuous actuator evidence; it does not characterize a real actuator, open device I/O,
approve hardware, deliver commands, or authorize execution.
