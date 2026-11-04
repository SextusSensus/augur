# Round 12 Configuration-Driven Training Stage A

Date: 2026-08-08

## Decision

Round result: **7/7 PASS**  
Accepted boundary: **local configuration-driven training, evaluation, and
package export for one canonical structured dataset and one fixed recipe**  
Project completion: **false**

## Implemented Workflow

A user invokes:

```text
python -m worldmodel.train --config worldmodel/configs/round12_self_service.json
```

The engine strictly validates the JSON project, loads a canonical trajectory
dataset, validates license/provenance/splits/embodiment coverage/action
variation, selects a supported recipe, fits using source train data, selects
regularization using source validation data, evaluates once on the held-out
target, runs its baseline and safety gates, and exports a self-describing
package. No model, loss, optimizer, loader, evaluation, or packaging code is
provided by the user.

The supported recipe is a 50-parameter structured physics-residual ridge model.
Its version, capability boundary, selection rule, baseline, uncertainty rule,
and unsupported uses are declared in `recipes/structured_transfer_residual_ridge_v1.json`.

## Evidence

The clean run ID is `33f5ef7c796b20fc`. Its target-heavy RMSE is 0.005460 m,
versus 0.014834 m for the unconditioned baseline. Source-validation conformal
radius is 0.001507 m and held-out target coverage is 83.33%. Maximum observed
command speed is 1.078717 m/s, with zero workspace violations.

All five configured gates pass, making this package eligible for the declared
synthetic simulation use. Hardware eligibility is always false. A counter-run
with an impossible zero-RMSE threshold completes training and evaluation but
is correctly denied acceptance and simulation eligibility.

The exported package contains safe JSON weights, four contract descriptors,
resolved training/runtime/safety configurations, normalization statistics,
validation/evaluation/baseline/failure reports, a model card, integration
instructions, and SHA-256 hashes for every artifact. Relocating identical data
does not change run identity; the reproduced checkpoint and evaluation report
are byte-identical.

## Adversarial Results

The platform rejects unknown configuration fields, unsupported recipes,
overlapping source/target identities, invalid workspace bounds, overwrite
requests, missing embodiments, and an already-existing export destination.
Arbitrary recipe code cannot execute. Target test data is excluded from fitting
and hyperparameter selection.

## Honest Boundary

This is Platform Stage A, not the complete no-code claim in document 36. It has
no graphical interface, external dataset converter or field-mapping workflow,
remote workers, model registry, arbitrary task recipes, independent external
user pilot, or runtime integration trial. Simulation eligibility applies only
to this narrow synthetic benchmark. It is not hardware, production, or
sim-to-real approval.

## Artifacts And Next Proof

- `src/platform.py`: validation, orchestration, evaluation, and packaging.
- `train.py`: thin CLI over the shared engine.
- `schemas/training_project.schema.json`: public project schema.
- `recipes/structured_transfer_residual_ridge_v1.json`: supported recipe.
- `configs/round12_self_service.json`: reproducible example project.
- `packages/round-12-transfer-v0_2/`: accepted package.
- `experiments/12_self_service_training_harness.py`: seven checks.
- `data/round-12-self-service-training.json`: machine evidence.

Round 13 must exercise runtime contracts in a real external simulator and then,
only with independent safety ownership, a restricted robot/hardware path.

