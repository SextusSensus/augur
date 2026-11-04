# Round 547 live dynamics actuator feasibility: sealed plan

Status: sealed  
ABI: v210

## Objective

Determine whether every generalized torque or force required by one accepted ABI v209
inverse-dynamics certificate fits its same-joint declared actuator model at the exact
joint velocity, including transmission, efficiency, signed operating quadrant,
effort-speed envelope, and accumulated peak-duration exposure.

## Mathematical contract

For required joint effort `tau`, joint velocity `v`, signed motor/joint ratio `r`, and
efficiency `eta`, motor speed is `omega_m = r v`. Motor effort is

- `tau_m = tau / (r eta)` when joint power `tau v >= 0`, and
- `tau_m = eta tau / r` when joint power `tau v < 0`.

The exact-state certificate evaluates `|tau_m|` against continuous and peak limits,
`|omega_m|` against no-load speed, and `|tau_m|` against the sign-selected piecewise-
linear effort envelope at `|omega_m|`. It also validates the motor speed/effort
quadrant and advances peak exposure exactly once using the request timestamp.

This is not interval robustness: ABI v209 contains one velocity and one demanded
effort. State uncertainty, parameter uncertainty, calibration error, and unmodelled
loads remain separate.

## Required gates

1. Export a fixed-capacity C17 ABI v210.
2. Consume the exact content identities of one accepted ABI v209 certificate and one
   valid ABI v206 dimensioned actuator registry.
3. Revalidate both complete child objects, including flags, trailing zero storage,
   dimensions, identities, uniqueness, finite values, and no-authority boundaries.
4. Join every active inverse-dynamics joint to exactly one same-joint actuator model;
   abstain if any model is missing and reject duplicates or dimension mismatches.
5. Evaluate continuous effort, peak effort, no-load speed, signed piecewise-linear
   envelope, operating quadrant, and peak duration at the exact demanded state.
6. Publish per-joint motor effort/speed, every constraint ratio, the limiting
   constraint, stable limiting actuator/joint witnesses, and next exposure states.
7. Independently test motoring and regeneration equations for positive and negative
   transmission ratios, revolute and prismatic joints, envelope interpolation,
   boundary equality, quadrant rejection, peak accumulation, and infeasibility.
8. Exercise registry permutation, exact ties, missing/duplicate models, stale exposure,
   malformed/trailing children, lineage substitution, output aliasing, and byte
   determinism.
9. Compare at least 500 generated finite cases to an independent scalar oracle.
10. Fail atomically without modifying caller outputs on malformed input.
11. Set inverse dynamics and required-effort use true; set declared actuator
    feasibility to the computed result. Keep model truth, parameter identification,
    uncertainty robustness, calibration correctness, feedback, collision, controller,
    hardware, safety, deployment, runtime, and execution authority false.
12. Pass full Windows/Linux suites, installed C consumers, metadata checks, and
    installed/source public-header parity.

## Claim boundary

Passing will prove that the ABI v209 effort demand fits the supplied declared actuator
curves at its exact declared velocity and timestamp. It will not prove that robot or
actuator parameters match reality, that uncertainty is covered, that contact loads are
complete, that a feedback controller tracks the motion, or that hardware execution is
safe or authorized.
