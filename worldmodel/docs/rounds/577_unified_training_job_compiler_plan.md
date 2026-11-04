# Round 577 unified training-job compiler: plan

Status: preregistered

## Product gap

The repository contains a one-template guided trainer and a separate recursive
resolve-only workflow, but neither is the common entry point for the current unified
world model. A user cannot yet select learned-transition versus hybrid
analytic-residual training, bind their own dataset and embodiment by content identity,
and obtain the same immutable job contract without editing source.

## Objective

Build a plan-only public compiler that consumes one declarative project plus
checksum-bound user data, dataset metadata, embodiment metadata, and a versioned
platform-owned recipe. It must emit a complete immutable training/evaluation/export
job without fitting weights or reading reserved test targets.

## Required recipe families

1. `learned-physical-transition@1.0.0`: learn structured state-action next-state and
   contact-occurrence predictions.
2. `hybrid-analytic-residual@1.0.0`: retain the analytic transition and learn only a
   structured residual plus uncertainty calibration.

Both recipes must declare inputs, outputs, split roles, objectives, baselines,
calibration, evaluation gates, export format, authority boundary, and estimated
resource coefficients. Users select a recipe; they do not provide model code, loss
code, optimizer code, or evaluator code.

## Preregistered gates

- One user project compiles under each recipe without source changes.
- Dataset bytes, dataset manifest, embodiment manifest, and recipe are bound by
  SHA-256 and included in the job identity.
- Train, validation, calibration, and test roles are explicit and nonempty; the plan
  declares test data forbidden to fitting, selection, and calibration.
- Required state/action fields, SI units, world frame, timing, embodiment limits, and
  recipe compatibility are validated.
- The compiler emits resolved job, data-role report, compatibility report, resource
  estimate, status, and hash manifest atomically into a new directory.
- Status remains `planned=true`, `trained=false`, `evaluated=false`,
  `simulation_eligible=false`, and `hardware_approved=false`.
- Repeated projects in different directories produce identical scientific job IDs
  and identical scientific artifacts.
- Wrong hashes, missing roles, overlapping row IDs, missing semantic fields, unit or
  frame mismatch, incompatible control mode, unsupported recipe, unsafe output path,
  existing output, unknown fields, and malformed JSON fail before output creation.

## Claim boundary

Passing proves deterministic no-code job compilation for two declared structured
model families. It does not train either model, validate learned performance, provide
a GUI, establish independent-user usability, authorize simulation, approve hardware,
or satisfy the 60% milestone.
