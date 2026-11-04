# Round 341 preregistration: actuator thermal-electrical state

Round 340 treats effort-speed and peak-duration envelopes as declared static
limits. Real continuous capability depends on winding/drive temperature and the
available electrical bus. Add a dimensioned, fixed-capacity electrothermal state
transition and feasibility certificate without claiming parameter truth.

For each actuator declare stable identity, torque/force constant, phase or
effective resistance at reference temperature, resistance temperature
coefficient, winding thermal capacitance, winding-to-case and case-to-ambient
thermal resistances, case capacitance, current limit, voltage limit, bus identity,
and admissible winding/case temperatures. Consume motor effort/speed from Round
340, ambient/case observations, bus voltage bounds, and elapsed time. Compute
required current, back-EMF, resistive voltage, copper loss, mechanical power, and
a two-node passive RC thermal update using a numerically stable exact or
energy-dissipative discretization.

Output next caller-owned winding/case temperature state; instantaneous current,
voltage, and temperature margins; energy accounting; stable limiting witnesses;
and a conjunctive proposal-only feasibility result. Fail closed when electrical
or thermal parameters are insufficient rather than inventing defaults.

The sealed harness must test:

1. stalled DC motor, no-load rotation, motoring, regeneration, and linear-
   actuator equivalents against independent analytic electrical equations;
2. exact single-node reductions and independent matrix-exponential/tight-step
   two-node RC references for heating and cooling;
3. current pass/fail, voltage pass/fail, winding/case temperature boundaries,
   ambient equilibrium, and coupled limiting outcomes;
4. electrical power balance and nonnegative copper loss; thermal stored-energy,
   ambient-flow, and generated-heat balance within declared numerical tolerance;
5. time-step subdivision convergence/invariance, zero-duration identity, long-
   duration equilibrium, and monotonic passive cooling bounds;
6. bus/actuator storage permutation, deterministic ties, stable identities, and
   no cross-bus, cross-actuator, or cross-candidate leakage;
7. nonphysical resistance/capacitance/thermal resistance/constants, invalid
   temperature ordering, insufficient bus bounds, non-finite values, time
   reversal/gaps, unit mismatch, duplicates, capacity, overflow, and aliasing
   fail without partial state/output;
8. fixed-capacity/allocation-free C ABI integration while ABIs v1-v10 and the
   relocatable SDK remain intact;
9. warning-clean deterministic builds and empirical timing distributions;
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish electrothermal feasibility under declared lumped parameters
and bounded inputs. It cannot establish parameter identification, inverter
switching/current-loop dynamics, battery chemistry or state of charge, spatial
temperature gradients, insulation aging, gearbox thermal behavior, sensor truth,
closed-loop tracking, WCET, hardware safety, deployment, or authority.
