# Round 351 preregistration: finite-scenario robust contact tracking

## Motivation

Round 350 accepts a nominal ABI-v20 tracking proposal only when its discrete
Lyapunov witness and the complete ABI-v19 contact-through-resource transaction pass.
It intentionally leaves model error and delay open. Round 300 provides a separate
finite-scenario robust-feedback precedent in Python, but it does not exercise the
native articulated/contact/resource stack.

Round 351 bridges these results using a finite, caller-declared scenario set. It does
not infer a probability distribution, continuous uncertainty set, or actual hidden
scenario. Passing every enumerated scenario is necessary and sufficient only for the
declared finite set.

## Scenario contract

Each scenario has a stable nonzero identity and supplies one additive joint-
acceleration disturbance for every active joint:

$$
\ddot q_{j,s}=\ddot q_{j,d}+d_{j,s}.
$$

For each scenario, ABI v21 recomputes predicted joint state and the Lyapunov witness
using disturbed acceleration, then invokes the unchanged ABI-v19 physical path. It
may not alter, optimize, or replace the ABI-v18-derived contact force.

A robust proposal exists only if every scenario satisfies acceleration/velocity
bounds, the contraction inequality, and full contact, inverse-dynamics, actuator,
electrical, thermal, and source feasibility. The certificate records each scenario
result plus the deterministic worst case, selected by maximum contraction residual
and then smallest scenario ID.

## No predicted-state commit

The actual scenario is not observed at proposal time. Scenario-specific predicted
joint, contact, actuator-exposure, thermal, and source states therefore cannot be
treated as realized state. ABI v21 publishes a robust proposal certificate but never
commits any scenario branch. A later observation/reconciliation interface is required
before mutable runtime state can advance.

## ABI-v21 requirements

- fixed capacities of at most 16 scenarios and 32 active joints;
- stable scenario and joint identities, exact cardinality, unit/timestamp validation,
  finite disturbances, and deterministic identity joins;
- full output/input overlap rejection and no writes on malformed contracts;
- one joint witness and complete ABI-v19 physical certificate per scenario, no heap;
- scenario permutation invariance and byte-deterministic replay;
- explicit robust-feasible, limiting-scenario, proposal-only, runtime-inactive,
  hardware-false, execution-false, and state-committed-false fields.

## Sealed gates

1. independent scalar two-sided disturbance reference;
2. nominal-pass/worst-scenario-fail contrast;
3. exact ABI-v18/v14/v9/v15/v19 force provenance in every scenario;
4. all-scenario physical feasibility including contact-balanced nonzero effort;
5. scenario, joint, actuator, and record permutation invariance;
6. deterministic worst-case tie-breaking by scenario ID;
7. contraction, acceleration, solver, contact, actuator, thermal, source blockers;
8. no predicted joint or physical state commits, including robust pass;
9. invalid identity/count/unit/time/nonfinite/capacity/alias fail without write;
10. allocation-free warning-clean C17 ABI-v21, deterministic timing, ABI-v1-v20
    package integrity, and nongranting authority.

## Claim boundary

Passing may establish all-scenario one-step tracking and physical feasibility for a
finite declared acceleration-disturbance set. It cannot establish continuous-set or
probabilistic robustness, calibrated uncertainty, delay robustness, recursive
feasibility, realized state, actuator servo behavior, global/continuous stability,
WCET, hardware safety, deployment, or execution authority.
