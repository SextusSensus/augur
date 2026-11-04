# Round 397 preregistration: transient electrical-thermal energy budget

## Objective

Validate whether an ABI v60 continuous-capacity-compatible proposal also fits a finite
electrical and thermal energy budget over the ABI v58 duration, without granting any
unmodelled peak capability.

## Mathematical contract

For each channel, derive conservative current and copper-loss intervals from the ABI v59
force-demand interval and bounded actuator conversion. Over duration `T`, bound electrical
energy, copper heat, mechanical energy magnitude, and stored thermal-energy increase.
Require containment within explicitly supplied remaining bus-energy and thermal-energy
budgets. Shared-bus budgets must be aggregated with outward rounding.

## Gates

1. replay and byte-bind ABI v60;
2. bind energy-budget revision, shared bus, thermal node, sample time, duration, units,
   embodiment, and provenance;
3. invert bounded conversion conservatively to enclose required current magnitude;
4. propagate resistance uncertainty into copper-loss and heat intervals;
5. aggregate all channels sharing a bus or thermal node before budget comparison;
6. require explicit remaining-energy budgets and one unique membership per channel;
7. accept complete containment and abstain on any possible electrical or thermal excess;
8. reject malformed, nonfinite, negative, missing, duplicate, stale, or mismatched
   evidence atomically;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose steady-envelope, dependency, cooling, regeneration, and hardware boundaries.

## Claim boundary

Passing will establish finite-horizon compatibility with supplied remaining energy
budgets. It will not prove detailed temperature trajectories, cooling truth, regenerative
recovery, peak-current admissibility, controller behavior, battery health, hardware
approval, command delivery, or execution authorization.
