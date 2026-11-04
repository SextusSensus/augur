# Round 135 Plan: Solver-Robust Equivariant Uncertainty

Date: 2026-08-09  
Status: preregistered before implementation

## Objective

Keep the Round 131 reflection-equivariant transition as a structural reference
mean while adding calibrated uncertainty that covers solver-dependent contact
outcomes. Do not learn a directional mean correction from Round 134.

## Data separation

- Generate the frozen reflection-closed programs under all six Round 134 solver
  settings.
- Use only source/calibration frictions to choose uncertainty parameters.
- Seal interpolation frictions until the envelope is frozen.
- Preserve exact paired velocities, geometries, initialization acknowledgements,
  and independent resets.
- Treat solver configuration as an environment variable for coverage, not an
  inference input required by downstream users.

## Initial model

Construct per-coordinate, finite-sample conformal radii around the unchanged
Round 131 mean for displacement, terminal velocity, and cumulative impulse.
Calibrate radii from source absolute residuals across the solver ensemble at a
preregistered coverage level. The point prediction must remain bit-identical to
Round 131 and exactly reflection-equivariant; lateral interval bounds must map
exactly under reflection.

## Authorities

- finite-sample source marginal coverage at the preregistered level;
- sealed per-solver and pooled transfer coverage without radius adjustment;
- interval width and worst-group coverage reported per coordinate, program,
  friction, contact regime, and solver setting;
- exact reflection of point predictions and interval sets;
- comparison with a solver-blind zero-width point baseline;
- no goal, reward, ranking outcome, controller execution, or transfer selection.

## Decision rule

Accept only if the unchanged point model retains exact equivariance and frozen
intervals achieve source and sealed transfer coverage without invalid widths.
Failure requires richer observable contact-regime conditioning or set-valued
dynamics, not a solver-specific directional correction.
