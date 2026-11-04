# Round 145 Plan: Anchor Fit/Calibration Role Assignment

Date: 2026-08-09  
Status: preregistered before implementation

## Question

Can the acquired probe-space anchors be split into disjoint model-fit and
conformal-calibration supports without reading rollout targets, residuals, or
reserved validation outcomes?

## Frozen role rule

Within each cone stratum, use the ascending Round 143 anchor order. Assign
zero-based even indices to model fit and odd indices to conformal calibration.
This fixes the following roles before model training:

- cone-off fit: `{0.15,0.185,0.195,0.22,0.25}`;
- cone-off calibration: `{0.18,0.19,0.20,0.23}`;
- cone-on fit: `{0.15,0.19,0.215,0.25}`;
- cone-on calibration: `{0.185,0.20,0.235}`.

All three solver-iteration settings inherit the same friction role. Programs,
geometries, and reflected velocity signs remain factorial within each role; no
row-level random split is permitted.

## Audit

Using the immutable Round 142 probe vectors selected and analyzed by Round 143,
plus Round 144 causal input metadata, report
the nearest opposite-role distance for every anchor and the maximum fit-to-
calibration and calibration-to-fit gaps within each cone stratum. Preserve the
complete deterministic role manifest and row counts. Do not read terminal
targets, transition post-states, contact outcomes, point-model residuals, or
future off-grid populations.

## Frozen gates

- exact Round 143 and Round 144 lineage;
- complete, disjoint, exhaustive anchor roles matching the frozen sets above;
- identical roles across solver iterations;
- complete program/geometry/reflection factorial within each role;
- finite source-only opposite-role probe distances;
- zero target, post-state, contact, residual, sealed-validation, goal, or
  controller reads;
- immutable upstream population and evidence.

Passing Round 145 authorizes a training/calibration manifest only. Round 146
must preregister the actual regime-aware transition and uncertainty model,
train exclusively on the fit role, calibrate exclusively on the calibration
role, and still make no off-grid transfer claim until a newly generated sealed
population is evaluated.
