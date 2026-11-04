# Round 417 preregistration: canonical transient-energy budget layer

## Objective

Canonicalize ABI v61 shared finite-horizon energy budgets over canonical ABI v80, after
auditing whether the receipt retains sufficient membership and resource witnesses.

## Dependency audit

ABI v61 retains derived per-channel current/electrical/heat values and resource aggregates,
but does not retain membership conversion, resistance and voltage witnesses explicitly.
It also stores aggregate arrays without explicit active bus/thermal counts or resource-ID
arrays. Round 417 must correct these gaps before canonical ABI v81 assignment.

## Contract after correction

Encode channel membership tuples and all conversion witnesses, canonical bus and thermal
resource tables with remaining budgets and recomputed aggregates, exact duration linkage,
status and identities, plus child tuple

`(kind=continuous_actuator_derating, logical_abi=60, canonical_abi=80,
id=H(E_60(actuator)))`.

The resolver must recompute current, electrical energy, copper heat, shared-resource sums,
and feasibility with exact outward rounding and no regenerative credit.

## Gates

1. audit/correct ABI v61 witness and active-resource-count sufficiency;
2. replay shared, bus-excess, thermal-excess, permuted and upstream-abstention receipts;
3. bind canonical ABI v80 child digest, demand and duration;
4. validate channel membership and unique canonical resource tables;
5. recompute all derived channel energy and shared aggregates bit-for-bit;
6. recompute feasibility and prove input-order-independent identity;
7. reject wrong child, malformed, missing, duplicate, NaN and capacity failures atomically;
8. report variable parent and full graph sizes;
9. deterministic C17/package API;
10. preserve no hardware or execution authority.

## Claim boundary

Passing will establish canonical ABI v61 over ABI v80 through v70. It certifies a supplied
constant worst-case finite-horizon energy model without regenerative credit; it does not
measure energy, control hardware, deliver commands, or authorize execution.
