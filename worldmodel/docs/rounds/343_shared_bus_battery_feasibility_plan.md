# Round 343 preregistration: shared-bus and battery feasibility

Round 342 evaluates each actuator against a declared bus-voltage bound but does
not couple simultaneous actuator currents through a shared DC bus or finite
battery. Add a fixed-capacity source/bus network certificate and state transition.

Declare stable source and bus identities, open-circuit voltage bounds, internal
resistance, charge/discharge current and power limits, state-of-charge interval,
capacity, coulombic efficiency, regenerative acceptance, bus capacitance, and
bounded auxiliary load. Consume signed ABI-v11 terminal powers/currents from all
actuators on each bus. Solve the coupled source voltage/current relation, update
state of charge with direction-aware efficiency, and account for source loss,
stored energy, auxiliary consumption, and rejected regeneration.

The sealed harness must test:

1. analytic one-source/one-load motoring and regeneration equations;
2. multiple actuators sharing one bus and independent buses without leakage;
3. voltage sag, charge/discharge current, power, SOC, and regeneration-acceptance
   pass/fail boundaries with stable limiting witnesses;
4. source/bus power and stored-energy balance with nonnegative internal loss;
5. zero-duration identity, time subdivision for constant parameters, SOC boundary
   saturation/rejection, and passive bus-capacitor decay;
6. actuator/source/bus permutation, deterministic ties, identities, evidence
   binding, and no cross-candidate or cross-bus leakage;
7. nonphysical source parameters, inconsistent topology, duplicate/missing IDs,
   non-finite values, unit/time mismatch, capacity, overflow, stale state, and
   aliasing fail without partial output;
8. fixed-capacity/allocation-free C ABI integration while ABIs v1-v12 and the
   relocatable SDK remain intact;
9. warning-clean deterministic builds and empirical timing distributions;
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish shared-bus/source feasibility under declared lumped
parameters. It cannot establish battery chemistry, cell imbalance, BMS behavior,
switching transients, parameter identification, sensor truth, closed-loop
tracking, WCET, hardware safety, deployment, or authority.
