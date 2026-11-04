# Round 148 Plan: Recursive Off-Grid Rollout Audit

Date: 2026-08-09  
Status: preregistered before implementation

## Objective

Test whether the frozen Round 146 transition can predict ten-step off-grid
programs when its own object displacement, velocity, contact decision, and
impulse become the next step's causal history. This is the first audit of the
model as a recursive world model rather than a teacher-forced transition.

## Frozen rollout contract

- Use only the reproduced Round 147 programs and the exact Round 146 checkpoint.
- Initialize from each recorded pre-program robot/object state and identified
  mechanism fingerprint.
- At each step, update object position and velocity only from model output.
- Integrate commanded robot velocity for the frozen `0.2 s` duration and apply
  the simulator-declared workspace clamp; do not read recorded intermediate
  robot or object states after initialization.
- Feed predicted contact and predicted impulse into causal history for the next
  step. Program phase and the already-known current action are allowed; future
  states, contacts, and actions beyond the current step are forbidden.
- Run an otherwise identical teacher-forced prediction and constant-motion
  recursive baseline for diagnosis. Do not train, recalibrate, or select.

## Measurements

Report displacement and velocity vector RMSE at horizons `{1,3,5,10}`, terminal
impulse error, contact Brier/precision/recall by horizon, physical-limit
violations, error amplification relative to teacher forcing, friction,
solver/cone group, program, and contact regime. Audit exact recursive reflection
equivariance by reflecting initial state and the entire action program.

One-step conformal intervals are not automatically promoted to trajectory-level
coverage. Record root-sum-square and worst-case accumulated widths only as
diagnostics; they carry no calibrated recursive authority.

## Frozen gates

- exact immutable Round 146 checkpoint/evidence and reproduced Round 147 lineage;
- exactly 6,480 ten-step recursive and teacher-forced programs;
- zero recorded post-initialization state/contact reads by the recursive path;
- finite trajectories within the declared workspace and speed bounds;
- exact recursive point/contact/certificate reflection equivariance;
- recursive displacement and velocity vector RMSE lower than the corresponding
  constant-motion baseline at horizons `{1,3,5,10}`;
- terminal displacement RMSE at most `0.25 m` and velocity RMSE at most
  `0.75 m/s`;
- contact Brier no worse than frozen fit prevalence at every reported horizon;
- exact serialization/model immutability and independent-process reproduction;
- zero training, calibration, selection, goal, or controller executions.

Passing Round 148 authorizes open-loop recursive prediction for the frozen
ten-step program family only. It does not authorize planning, closed-loop
control, other embodiments, or hardware deployment.

