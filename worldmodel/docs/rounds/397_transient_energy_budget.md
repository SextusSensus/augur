# Round 397: transient electrical-thermal energy budget

## Result

**PASS.** ABI v61 aggregates conservative finite-horizon electrical energy and copper
heat across shared buses and thermal nodes before accepting an ABI v60 proposal.

## Evidence

- required current magnitude is the force-demand magnitude divided by a conservative
  lower actuator conversion factor;
- bus energy uses upper supply voltage and ABI v58 duration;
- copper heat uses squared current magnitude, upper resistance, and duration;
- channels sharing bus `300` and thermal node `400` aggregate before budget comparison;
- either bus-energy or thermal-energy excess yields abstention with no candidate;
- membership permutation produces a byte-identical channel-ordered receipt;
- missing resource budgets, duplicate memberships, missing channels, negative budgets,
  invalid conversion, nonfinite resistance, and state mismatch fail atomically;
- upstream actuator abstention propagates without reading energy evidence;
- no hardware approval, device I/O, command delivery, or execution authority;
- package 0.61 advertises ABI v61; native/C17 suite passes 64/64.

Implementation: `native/worldmodel_transient_energy_budget.cpp`. Verifier:
`experiments/397_transient_energy_budget_harness.py`. Machine receipt:
`data/round-397-transient-energy-budget.json`.

## Model disclosure

ABI v61 holds worst-case demand constant over the full ABI v58 duration. This is
conservative for lower duty cycles but can overestimate energy. It grants no regenerative
credit and models no cooling during the horizon. Shared-resource aggregation is outward
rounded, so a resource cannot be double-spent by individually feasible channels.

## Claim boundary

ABI v61 trusts remaining budgets and membership identities. It does not prove temperature
trajectories, battery or cooling truth, peak-current safety, controller behavior,
regenerative recovery, hardware health, command delivery, or execution authorization.

