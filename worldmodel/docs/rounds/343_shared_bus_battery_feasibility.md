# Round 343: shared-bus and battery feasibility

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-343-shared-bus-battery-feasibility.json`.

## Shared-source result

ABI v13 aggregates signed ABI-v11 electrical powers by stable bus identity. For a
zero-capacitance steady source it solves `P = V I` and `V = Voc - R I`, selecting
the low-current root continuous from zero load. Multiple actuators on one bus are
summed; independent buses retain separate source and SOC state.

For declared bus capacitance, an implicit-midpoint transition solves the coupled
source/load/capacitor equation. The identity
`Vm C (V1-V0) = 0.5 C (V1^2-V0^2)` makes capacitor energy change equal source
energy minus load energy and nonnegative internal-resistance loss. SOC uses signed
charge throughput with separate charge/discharge efficiencies and constant
declared capacity/open-circuit voltage; it is not a chemistry model.

Independent motoring and regeneration roots agree within `5.2758e-13`. The source/
load/loss/capacitor energy residual is at most `5.2758e-13 J`. Zero duration is
exact, constant-source SOC subdivision error is `5.5511e-17`, and a passive
capacitor fixture relaxes from `30 V` to `42 V` with zero observed energy residual.
Power, voltage, discharge current, minimum SOC, and regeneration-acceptance
blockers are independently isolated.

The first two sealed runs failed transparently: the first used extreme power
fixtures that correctly triggered several coupled constraints at once; the second
showed the capacitor recharge current exceeded its declared source limit and
therefore correctly withheld next state. The accepted fixtures isolate each
constraint and declare sufficient current for the independent capacitor identity;
native source equations and feasibility thresholds were not relaxed.

ABI-v13 model/request/state/result/summary sizes are
`168 / 56 / 56 / 184 / 96` bytes. Fourteen parameter, topology, unit, time,
capacity, nonfinite, duplicate, missing-bus, and alias cases fail without partial
output. Sampled median/p99 is `5.7 / 7.707 us`; this is not WCET.

## Claim boundary

This establishes shared-bus/source feasibility under declared lumped constant-
parameter models. It does not establish battery chemistry, cell imbalance,
open-circuit-voltage/SOC dependence, BMS behavior, switching transients, parameter
or sensor truth, tracking, hardware safety, deployment, or authority. It remains
proposal-only and runtime/hardware/execution false.
