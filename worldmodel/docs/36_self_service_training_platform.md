# Self-Service Training and Open Data Platform

## Document Status

- **Purpose:** Define how external users train and adapt the world-action model
  without implementing model code, mathematics, physics, losses, or evaluation
  logic.
- **Status:** Platform Stage A is implemented narrowly; Rounds 18-20 add one
  declarative converter, one independent public structured-data source, and a
  pilot-ready guided workflow. Rounds 577-578 add unified learned-transition and
  hybrid-residual job compilation, backend-neutral lease/checkpoint/recovery mechanics,
  and content-addressed backend conformance/binding without running training.
  Independent-user acceptance, actual execution
  through the unified worker, and the remaining Stage B-E platform stay open.
- **Primary users:** Robotics companies, research laboratories, simulator
  developers, hardware teams, and open-source contributors.
- **Relationship to the core:** This platform configures, trains, evaluates,
  and packages the core model and its adapters. It is not the world model
  itself.

## 1. Product Objective

The platform should allow a user to bring a robot, environment, task, and
structured trajectory dataset and produce an evaluated deployable model package
without modifying source code.

The desired workflow is:

```text
Describe robot and task
          |
          v
Import or collect trajectories
          |
          v
Map data to standard contracts
          |
          v
Validate semantics and quality
          |
          v
Choose a supported training recipe
          |
          v
Train, evaluate, and calibrate
          |
          v
Export model, adapters, report, and runtime configuration
```

The mathematical models, architecture, objective functions, optimization
methods, uncertainty methods, baselines, and evaluation procedures should be
implemented and versioned inside the platform.

## 2. Meaning of No-Code Training

No-code means a standard user should not need to:

- implement neural-network modules,
- derive or code training losses,
- write a physics engine,
- implement optimizers or training loops,
- write model-predictive control algorithms,
- implement uncertainty calibration,
- write dataset loaders,
- build evaluation harnesses,
- modify deployment-runtime source code.

No-code does not mean no domain knowledge. A user or integration engineer must
still provide or verify the physical meaning of the data, task, robot, and
safety boundary.

### 2.1 Responsibility Boundary

The intended product contract is deliberately simple: for a supported robot,
task, dataset format, and training recipe, the user should only need to supply
or collect data, describe its physical meaning, select the desired training
mode, and start the run. They must not need to edit source code, derive
equations, choose an optimizer implementation, or construct an evaluation
harness.

The platform owns:

- the implemented mathematics and physics priors,
- model architectures, losses, optimization, and calibration,
- canonicalization, split construction, and leakage checks,
- baseline, robustness, safety, and held-out evaluation,
- checkpointing, reproducibility records, and deployment packaging,
- clear refusal when the requested data or embodiment is unsupported.

The user owns or confirms:

- the trajectories or access to a supported data source,
- units, coordinate frames, timestamps, and action semantics,
- embodiment limits, task goals, success criteria, and operating envelope,
- licenses, consent, provenance, and permission to use the data,
- final hardware safety review and deployment authorization.

The platform may recommend defaults and diagnose problems, but it must expose
every resolved choice in a reproducible configuration. It must never invent
missing physical semantics or convert a completed training run into an
automatic claim of safety or deployment readiness.

### 2.2 Open-Source Data Flywheel

This design enables an open-source training ecosystem because datasets,
converters, embodiment descriptions, task templates, and recipes can improve
independently while sharing stable contracts. A contributed dataset should
become usable by other people without requiring them to reimplement the model
or its mathematics. Conversely, accepting more data is not automatically an
improvement: each contribution must pass provenance, schema, semantic,
leakage, coverage, and benchmark checks before it can be included in a
supported recipe.

The desired loop is:

```text
collect or import data
        -> validate and canonicalize
        -> train with a versioned recipe
        -> evaluate against frozen gates
        -> publish reusable evidence and artifacts
        -> improve the next dataset or recipe
```

This makes community data useful while keeping scientific claims tied to
reproducible evidence rather than dataset size alone.

### 2.3 Bring-Your-Own-Data Training Contract

Yes, the system should be built so organizations can train or adapt it on
their own data without changing the model, mathematics, physics, loss, or
evaluation code. For a supported task and embodiment, the normal user journey
must be limited to:

1. select or describe the robot, action interface, and task;
2. upload or connect a trajectory dataset;
3. map source fields, units, coordinate frames, and action meanings through a
   declarative form;
4. review validation errors and the resolved canonical representation;
5. select a versioned training recipe and compute target;
6. start, pause, resume, and monitor training;
7. inspect held-out metrics, uncertainty, safety gates, and failure cases; and
8. export a signed model package, adapter, model card, and runtime contract.

The platform may generate the configuration behind this workflow, but the
user must not have to edit it or write a loader. Every graphical or CLI choice
must resolve to the same inspectable, versioned configuration so that a run is
reproducible and auditable.

This promise applies only to supported semantics. A file containing numeric
columns is not automatically robotics training data. If the platform cannot
establish the physical meaning of a state, action, timestamp, unit, frame,
goal, or outcome, it must stop with an actionable compatibility report. It
must not guess a mapping or silently manufacture missing physical meaning.

The minimum outputs of a successful run are:

- canonical dataset and provenance manifest;
- immutable split and recipe identifiers;
- checkpoints and reproducibility metadata;
- baseline and held-out evaluation results;
- uncertainty and operating-envelope calibration;
- failure report and model card;
- compatibility-checked deployment package; and
- an explicit status separating `trained`, `evaluated`,
  `simulation-eligible`, and `hardware-approved`.

This architecture directly supports an open-source data flywheel. Community
members can contribute mappings, converters, embodiment descriptions, task
templates, datasets, and evaluation suites without rewriting the scientific
core. A contribution becomes supported only after its license and provenance
are recorded and its converter, leakage, semantic, quality, and benchmark
tests pass. More community data broadens coverage; it does not weaken the
evidence standard.

The complete no-code claim is accepted only when independent users who did
not implement the platform can complete this journey on independently sourced
compatible data without source edits or developer intervention, reproduce the
result from the recorded configuration, and correctly understand the model's
deployment status and limitations.

### 2.4 Product Promise: Train the System, Not Rebuild It

The intended product is a trainable reasoning system that robotics companies
and researchers can adapt on their own infrastructure. They should train the
provided model or adapters through supported recipes; they should not have to
reimplement the architecture, mathematical objectives, physical priors,
optimizers, validation logic, benchmarks, or deployment package.

| Activity | Platform responsibility | User responsibility |
| --- | --- | --- |
| scientific implementation | version the model, physics terms, losses, trainers, baselines, and evaluators | choose a supported capability and recipe |
| data | provide schemas, converters, diagnostics, split construction, and leakage checks | collect or select lawful data and confirm its physical semantics |
| training | resolve tested defaults, estimate resources, execute/recover runs, and preserve lineage | provide compute or select a compute target and approve the run |
| evaluation | run frozen held-out, uncertainty, robustness, and safety-related gates | review failures and decide whether task requirements are met |
| deployment | export a compatibility-checked runtime package and explicit eligibility status | perform integration, site-specific validation, and hardware safety approval |

The shortest supported user journey should therefore be:

```text
select robot/task -> connect data -> confirm semantics -> validate
-> choose recipe/compute -> train -> review evidence -> export
```

This is possible, but only inside an explicitly supported compatibility
envelope. New sensor meanings, action spaces, embodiments, or data formats may
first require a reviewed declarative mapping, converter, or recipe contribution.
That extension should be reusable by the community; it must not require every
downstream user to change the scientific core.

The platform must never advertise any of the following false equivalences:

- no code does not mean no data, compute, evaluation, or domain knowledge;
- completed training does not mean the model generalizes;
- passing simulation gates does not mean hardware approval;
- a large open dataset does not mean its semantics, provenance, or coverage are
  adequate; and
- community-contributed weights do not become trusted without reproducible
  lineage and the same acceptance tests.

For the open-source ecosystem, datasets, converters, recipes, model or adapter
weights, and evidence reports should be independently versioned. This allows
one contributor to improve data coverage and another to improve the training
recipe while frozen benchmarks reveal whether either change actually improves
physical-world reasoning.

## 3. Required User Inputs

### 3.1 Embodiment Description

The user supplies or selects:

- robot and embodiment identifier,
- kinematic structure,
- joints and degrees of freedom,
- joint and actuator limits,
- available control modes,
- end-effectors and grippers,
- sensors and observation fields,
- coordinate frames and transforms,
- control frequency and known latency,
- reachable workspace,
- payload, contact, and force restrictions.

Common robot descriptions should be importable from supported formats and
reviewed through a generated human-readable summary.

### 3.2 Task Definition

The user defines:

- initial-state requirements,
- goal or target condition,
- success criteria,
- failure and timeout criteria,
- safety constraints,
- cost or performance objective,
- required actions and resources,
- permitted operating envelope.

The interface should provide benchmark templates such as reaching, pushing,
grasping, pick-and-place, and navigation while still allowing custom tasks
through a validated declarative schema.

### 3.3 Trajectory Data

The user imports or collects:

- observations and timestamps,
- state or state estimates,
- actions and execution metadata,
- resulting states,
- contacts or events where available,
- goals and constraints,
- task progress and outcomes,
- uncertainty, masks, and data-quality indicators,
- embodiment and environment metadata.

The platform must show which required fields are present, inferred, unavailable,
or incompatible with a selected training recipe.

## 4. User Experience

### 4.1 Guided Interface

A graphical interface should guide the user through:

1. Create a training project.
2. Select or import an embodiment.
3. Select or define a task.
4. Import, connect, or generate trajectory data.
5. Map source fields to canonical fields.
6. Confirm units, frames, timing, and action semantics.
7. Run data validation and inspect failures.
8. Select adapter training, fine-tuning, or from-scratch training.
9. Select a supported model size and compute target.
10. Preview dataset splits, estimates, and expected artifacts.
11. Start or schedule training.
12. Monitor training, validation, and safety metrics.
13. Review the evaluation and model card.
14. Export a deployable package.

### 4.2 Configuration and Automation Interface

Every graphical choice must map to a versioned declarative configuration so
that a run can be reproduced without clicking through the interface again.

Advanced and automated users should receive:

- a command-line interface,
- configuration-file support,
- a library or service API,
- batch and remote-worker support,
- machine-readable reports.

The graphical, command-line, and API paths must invoke the same underlying
training and evaluation engine.

### 4.3 Templates and Recipes

Supported recipes should define:

- compatible state and action schemas,
- model architecture and size,
- normalization,
- losses and weights,
- optimizer and schedule,
- training horizon and curriculum,
- validation and early stopping,
- required baselines,
- uncertainty calibration,
- export target,
- acceptance thresholds.

Recipes must be versioned, testable, and accompanied by a capability boundary.

## 5. Training Modes

### 5.1 Embodiment or Environment Adapter Training

Default for most users:

```text
frozen shared reasoning core + trainable adapter
```

Use when the shared model already covers the task family but must understand a
new robot, action interface, sensor contract, or environment dynamics. This
mode should minimize compute, data requirements, and the risk of forgetting
existing capabilities.

### 5.2 Task Adapter Training

Train a small goal, outcome, value, or action-proposal component for a new task
while preserving the shared dynamics core where possible.

### 5.3 Partial Fine-Tuning

Update a declared subset of the shared model when adapter-only training cannot
meet the acceptance bar. The platform must state which weights are trainable and
run the shared regression suite before export.

### 5.4 Full Fine-Tuning

Allow qualified users to update the complete model using sufficient data and
compute. Require stronger regression, safety, and overfitting checks.

### 5.5 Training from Scratch

Support reproducible full training for researchers and organizations that need
independent weights, different licensing, or substantially different physical
domains. This mode requires the most complete dataset, baseline, compute, and
evaluation configuration.

### 5.6 Local and Private Training

Users must be able to train adapters or models locally or in their chosen
infrastructure without uploading proprietary trajectories to a central service.
Raw data ownership, retention, telemetry, and artifact destinations must be
explicit.

## 6. Canonical Open Dataset Standard

### 6.1 Objective

The platform should make separately collected robotics datasets interoperable
through common state, action, embodiment, task, timing, uncertainty, and
provenance contracts.

```text
Dataset A ----\
Dataset B -----+--> converters --> canonical trajectories --> training recipes
Dataset C ----/
```

Canonicalization must preserve information and record transformations. It must
not create false equivalence between incompatible action spaces, reference
frames, sensors, or task meanings.

### 6.2 Dataset Manifest

Each published or private dataset should include:

- dataset name and version,
- source organization and contact,
- license and permitted uses,
- collection method,
- simulator, environment, or hardware version,
- embodiment descriptions,
- task and outcome definitions,
- state and action schemas,
- units, frames, timing, and control rates,
- episode and transition counts,
- data splits and split-generation procedure,
- missing fields and observation masks,
- quality checks and known defects,
- safety incidents and failure coverage,
- demographic or human-interaction considerations where applicable,
- checksums and artifact locations.

### 6.3 Converter Requirements

Every dataset converter must:

- declare its source and target schema versions,
- preserve raw source identifiers,
- make unit and frame conversions explicit,
- test time alignment,
- report dropped or inferred fields,
- be deterministic where possible,
- include fixture-based conversion tests,
- produce a conversion report.

### 6.4 Community Contributions

Open-source contributors should be able to add:

- dataset manifests,
- converters,
- embodiment definitions,
- task templates,
- training recipes,
- evaluation suites,
- model and adapter cards,
- reproducible benchmark results.

Contributed artifacts must pass schema, licensing, provenance, leakage, and
reproducibility checks before being listed as supported.

## 7. Automated Validation and Quality Gates

The platform must validate before training:

### 7.1 Schema and Semantic Validation

- required fields and types,
- legal status values,
- units and dimensional compatibility,
- coordinate-frame graph consistency,
- joint and actuator ranges,
- action semantics and durations,
- timestamps and ordering,
- embodiment/action compatibility.

### 7.2 Temporal Validation

- observation/action/result alignment,
- control-rate consistency,
- clock discontinuities,
- excessive missing intervals,
- duplicated or reordered transitions,
- action commands without observable consequences.

### 7.3 Statistical and Coverage Validation

- state and action distributions,
- task and outcome balance,
- success and failure coverage,
- intervention and action diversity,
- near-constraint and safe-failure examples,
- rare or impossible values,
- correlated duplicates,
- coverage of declared deployment conditions.

### 7.4 Split and Leakage Validation

- complete episodes remain within one split,
- duplicates do not cross splits,
- held-out objects, environments, dynamics, or embodiments are genuinely held
  out,
- normalization and preprocessing statistics use training data only,
- test results cannot influence automatic model selection.

### 7.5 Licensing and Provenance Validation

The platform must require license and provenance metadata, surface incompatible
licenses when datasets are combined, and prevent a public export from silently
including data or weights that prohibit redistribution.

### 7.6 Stop Conditions

Training should refuse to start, or require an explicit reviewed override, for
conditions such as:

- unknown or mixed units,
- unresolved coordinate frames,
- state/action time misalignment,
- values outside declared hardware limits,
- insufficient train/test isolation,
- missing license or provenance,
- incompatible action and embodiment definitions,
- no useful action variation for dynamics learning,
- invalid safety configuration for a hardware-connected run.

Warnings should explain the consequence and remediation rather than merely
display an error code.

## 8. Automated Training Orchestration

The platform should automate:

- dataset indexing and sharding,
- normalization from the training split,
- model and adapter initialization,
- checkpointing and recovery,
- mixed precision where verified,
- resource-aware batch and sequence sizing,
- validation and early stopping,
- baseline execution,
- uncertainty calibration,
- selected hyperparameter search,
- multiple seeds for accepted experiments,
- regression evaluation,
- model export and quantization,
- report and model-card generation.

Automation must not silently change the scientific question. Every automatic
choice must appear in the resolved run configuration.

## 9. Model and Compute Selection

The user may choose a supported size profile, while the platform estimates
whether the dataset and hardware are adequate:

| Profile | Intended use | Typical training mode |
| --- | --- | --- |
| Small | embedded or first experiment | adapter or compact from-scratch model |
| Medium | standard robotics deployment | adapter, task training, or partial fine-tuning |
| Large | server-side planning and broad research | fine-tuning or full training |

The platform should display estimates for:

- trainable and total parameters,
- checkpoint and optimizer storage,
- peak memory,
- expected trajectory storage,
- approximate training duration,
- target runtime memory and latency.

Estimates must be labeled as estimates and replaced by measured values after a
pilot run.

## 10. Evaluation Before Export

No trained package should be marked accepted solely because the training loss
decreased. The platform must run the evaluation suite associated with the
recipe and task.

Required report categories include:

- one-step and multi-step prediction,
- action and intervention sensitivity,
- uncertainty calibration,
- task success and cost,
- safety and constraint behavior,
- in-distribution and held-out performance,
- baseline comparisons,
- latency and memory,
- regression status,
- failure examples and operating boundary.

The user interface must distinguish:

- training completed,
- evaluation completed,
- acceptance bar passed,
- model eligible for simulation deployment,
- model eligible for restricted hardware evaluation,
- model eligible for a declared production use.

## 11. Export Package

A successful export should be self-describing:

```text
trained_worldmodel_package/
  model/
    core_reference_or_weights
    embodiment_adapter
    task_adapter
  contracts/
    observation_schema
    state_schema
    action_schema
    embodiment_schema
  configuration/
    resolved_training_config
    runtime_config
    normalization_statistics
    safety_envelope
  evidence/
    evaluation_report
    baseline_report
    failure_report
    model_card
    data_manifest_references
  runtime/
    supported_export_format
    integration_instructions
```

The package must identify the compatible core, schema, adapter, runtime, and
recipe versions. Incompatible combinations must fail clearly.

## 12. Model and Adapter Cards

Each shared model, fine-tune, or adapter should document:

- intended purpose,
- model and recipe version,
- training datasets and licenses,
- supported embodiments and actions,
- tested tasks and conditions,
- metrics and baselines,
- uncertainty and safety behavior,
- known limitations and failure modes,
- unsupported uses,
- compute and latency measurements,
- contact and reporting information.

## 13. Local, Cloud, and Federated Direction

The first platform should support local execution and user-selected remote
compute through the same configuration and artifacts.

Federated learning may be investigated later for organizations that cannot
share raw data. It is not an initial requirement because it introduces
additional privacy, security, aggregation, distribution-shift, and evaluation
complexity. Local adapter training and publishable aggregate reports provide a
simpler first path.

## 14. Security and Safety Boundary

The training platform must treat imported datasets, converters, checkpoints,
and recipes as potentially untrusted artifacts. Future implementation should
define:

- safe serialization formats,
- restricted converter execution,
- artifact integrity and signatures,
- dependency and license scanning,
- secrets and credential handling,
- access controls for private datasets,
- audit logs for training and export,
- protection against unsafe runtime configuration.

No-code convenience must not bypass hardware safety review or make automatic
deployment the default after training.

## 15. Platform APIs and Extensibility

The public extension surface should be contract-driven. Supported extensions
may include:

- data-source connectors,
- dataset converters,
- embodiment definitions,
- task templates,
- controlled model components,
- training recipes,
- evaluators,
- exporters and runtimes.

Extension interfaces must be versioned. Core physical meaning and evaluation
rules must not depend on undocumented plugin behavior.

## 16. Open-Source Repository Direction

An open-source release should separate small reproducible artifacts from large
data and weights:

```text
worldmodel/
  schemas/
  recipes/
  converters/
  training/
  evaluation/
  runtime/
  ui/
  examples/
  model_cards/
  dataset_cards/
```

Git should contain code, schemas, configurations, fixtures, documentation, and
small examples. Large trajectories and checkpoints should use versioned
external storage with manifests and checksums.

## 17. Evidence Required for the Self-Service Claim

The project may claim self-service or no-code training only after a user who did
not write the model code can:

1. Import a previously unsupported but compatible dataset.
2. Map it to the canonical contracts.
3. Resolve validation problems using platform feedback.
4. Configure and run a supported training mode.
5. Reproduce the run from the exported configuration.
6. Receive baseline, uncertainty, safety, and held-out evaluation results.
7. Export a compatible model or adapter package.
8. Integrate it through the documented runtime contract.
9. Complete the supported workflow without editing model, mathematical,
   training-loop, or evaluation source code.

This must be tested with at least one external-style integration and one
negative case where the platform correctly refuses invalid data or an unsafe
configuration.

## 18. Staged Delivery

### Platform Stage A: Configuration-Driven Core

Provide schemas, command-line training, fixed recipes, validation, evaluation,
and export. No graphical interface is required for the first internal version.

### Platform Stage B: Dataset and Adapter Toolkit

Add converters, embodiment templates, dataset manifests, adapter training, and
open contribution rules.

### Platform Stage C: Guided User Interface

Add project creation, field mapping, validation reports, training monitoring,
evaluation exploration, and export through a graphical workflow.

### Platform Stage D: External Reproducibility Pilot

Ask independent users to train supported adapters without modifying code.
Record confusion, failures, manual interventions, and reproducibility results.

### Platform Stage E: Open Ecosystem

Publish stable schemas, contribution tests, dataset and model-card standards,
supported recipes, compatibility policy, and release lifecycle.

## 19. Decisions Still Required

Before implementing the self-service platform, decide:

1. The first canonical serialization format and schema technology.
2. The first simulator and robot-description import formats.
3. The initial supported task and action families.
4. The local training runtime and packaging format.
5. The minimum supported hardware profile.
6. The user-interface technology and whether it begins after the CLI stabilizes.
7. The license for code, schemas, recipes, pretrained weights, and datasets.
8. The artifact registry and version-compatibility policy.
9. Which overrides require expert review.
10. What evidence qualifies a model for simulation, restricted hardware, or
    production deployment.

## 20. Round 12 Stage-A Implementation Note

The first configuration-driven path is implemented in `src/platform.py` and
`train.py`. It supports one strict JSON project schema, one versioned compact
transfer recipe, canonical dataset validation, source-only training/selection,
held-out evaluation, baseline and safety gates, safe JSON packaging, model and
failure reports, artifact hashes, and separate completion/acceptance/deployment
states. Its 7/7 evidence is in `data/round-12-self-service-training.json`.

This does not yet satisfy Section 17's complete self-service claim because an
external unsupported dataset cannot yet be interactively mapped and converted,
and no independent user has completed runtime integration.

## 21. Round 18 Declarative Conversion Note

Platform Stage B now has one narrow implemented slice. A strict versioned CSV
mapping, provenance file, checksum verification, centimetre/millisecond unit
conversion, episode/split/continuity validation, canonical export, conversion
report, and CLI feed the existing Stage-A trainer without source changes.
Round 18 proves exact semantics and training equivalence on a repository-derived
external-style fixture and rejects ten malformed inputs before training.

This does not satisfy Section 17's full claim. The format family is narrow, the
fixture is not independently collected, mapping is not graphical, and no person
outside the implementation process has completed onboarding and runtime
integration.

## 22. Round 19 Independent Structured-Data Note

The platform now has evidence from one genuinely external public source.
Round 19 pins and checksum-verifies LeRobot's Apache-2.0 simulated Push-T
keypoint Parquet file, validates 206 episodes and 25,650 frames, creates
episode-isolated splits, and learns next-environment keypoint changes without
reading images or video. The action-conditioned learner beats persistence and
a matched action-ablated learner on all and dynamic test transitions.

This advances the external-data mechanism but does not complete the no-code
product claim. The adapter was implemented and run by the project team, the
source uses native rather than declared SI coordinates, and no independent
user has completed the workflow. Complete acceptance still requires the
independent-user test in Section 17; hardware approval additionally requires
separate physically calibrated data and safety evidence.

## 23. Round 20 Pilot-Ready Guided Workflow

Round 20 implements `catalog`, `create`, `validate`, `train`, and `inspect`
through `onboard.py`. Project configuration is generated from a disclosed
supported template; the user provides only project identity, owner, and
destination. Two fresh relocated automated executions produce identical
packages and exactly reproduce Round 19's selected weights and metrics. All ten
mechanism gates and six refusal cases pass.

This is **pilot-ready**, not an independent-user pass. The qualifying human
procedure is frozen in `docs/rounds/20_fresh_user_pilot.md`. Complete no-code
acceptance remains open until a non-implementer completes it without source or
configuration edits or developer intervention and correctly distinguishes
simulation eligibility from hardware approval.

## 24. Round 580 Fit-Input Isolation

The configuration-driven path now prepares an exact fit-phase request bound to the
compiled job, conformant backend, active worker lease, recipe, and dataset checksum.
Only rows declared `train` are copied into the fit payload. Validation, calibration,
and test rows are withheld by construction and represented only by count and hash
commitments, preventing accidental fit-time leakage.

This remains infrastructure rather than training. The reference backend declares
execution unavailable, the request is not dispatched, and no optimizer, weights,
evaluation, export, or deployment is produced. A real executable backend and later
phase-specific envelopes remain necessary before an external user can train.

## 25. Round 581 Validation-Only Selection Input

After the worker records a hash-verified fit checkpoint, the platform can now prepare
the next least-privilege package: exact checkpoint bytes plus validation rows only.
Train, calibration, and test content remains outside the selection payload. The
package is bound to the job, backend, worker, and unexpired lease and is independently
inspectable.

The verification checkpoint is a disclosed synthetic byte fixture, not learned
weights. No selection or validation metric was computed. This infrastructure must
later be exercised with real trainer output before it earns training or performance
credit.

## 26. Round 582 Calibration-Only Input

The next phase boundary now provides only calibration rows and the exact
selection-stage checkpoint recorded by the worker ledger. Train, validation, and
test bytes remain withheld. The request is tied to the same job, backend, owning
worker, and live lease and can be inspected without executing a backend.

The sealed checkpoint is synthetic and calibration did not run. Coverage, interval
quality, or model performance cannot be inferred from this infrastructure result.

## 27. Round 583 Single-Use Final-Test Access

The held-out test partition now has a stronger boundary than the earlier phases. It
can be packaged only after a calibration checkpoint exists, and the worker records
an irreversible envelope-specific access event before publication. The same run
cannot request test content twice or create a later checkpoint after seeing test
data. Only test rows and the exact calibration checkpoint enter the package.

This prevents infrastructure-level test reuse but does not evaluate anything. The
sealed checkpoint is synthetic, all metrics remain absent, and no model authority is
granted. Real evaluation begins only after a genuinely trained and calibrated model
reaches this boundary.

## 28. Round 584 External-Process Transport

The platform now has the framed process boundary a company trainer can implement.
It transfers the already-isolated phase payload and prior checkpoint, checks the
driver executable hash, enforces time and byte limits, validates ordered events and
finite metrics, and content-addresses the returned artifact before publication. The
same protocol covers fit, selection, and calibration.

The current driver runs only in `protocol-conformance-only` mode. It is required to
consume zero examples, perform zero model updates, and return a visibly synthetic
artifact. This tests integration mechanics without overriding the backend's
`execution_available: false` declaration. Installing a genuinely executable trainer
remains the next boundary.

## 29. Round 585 Framework-Neutral Trainer Contract

The platform now compiles each supported job into the exact numerical contract a
trainer must implement: tensor shapes and types, learned outputs, analytic-residual
composition, loss equations, optimizer and gradient policy, seed scope, batching,
selection and stopping, role routing, resources, and safe checkpoint contents.

The hybrid recipe can no longer leave “analytic transition” ambiguous. Its baseline
operator equation and identity are content-addressed inputs to residual target
construction. The learned recipe has no such dependency. These contracts are
framework-neutral so PyTorch, JAX, or a company runtime can implement them without
changing the pipeline's scientific semantics. No framework execution occurred.

## 30. Round 586 Real PyTorch Construction

The framework-neutral contracts now instantiate real PyTorch learned and hybrid
graphs, real AdamW objects, and non-executable SafeTensors checkpoints. A synthetic
zero-input probe verifies every declared output shape, the hybrid analytic-plus-
residual composition, and finite loss construction. Seeded initialization reproduces
identical checkpoint bytes after relocation.

This is deliberately an epoch-zero boundary. The adapter reads no dataset row,
performs no backward pass or optimizer step, and labels every parameter initialized
rather than learned. The remaining no-code gap is actual user-triggered fitting,
evaluation, export, and deployment—not framework construction.

## 31. Round 587 Self-Contained Training Launch

Each recipe can now be handed to a user as one immutable bundle containing fit-only
rows, exact trainer mathematics, initialized SafeTensors, and complete source
lineage. Preflight reconstructs the real module and verifies every tensor and row.
The same CLI then contains the actual loss, backward, clipping, AdamW, finite-loss,
and trained-checkpoint publication path.

Training cannot begin accidentally: the runtime requires the explicit phrase
`I_AUTHORIZE_MODEL_TRAINING`. Our verification intentionally supplies the wrong
phrase and proves refusal before output creation. Therefore this round establishes
user-runnable infrastructure without claiming that we trained either model.

## 32. Round 588 Environment Doctor and Admission

Users can now capture their actual Python, OS, CPU, memory, disk, PyTorch,
SafeTensors, CUDA, and deterministic-kernel environment and compare it with a launch
bundle before confirming training. The assessment emits either a ready result or
specific failed checks rather than beginning an uncertain run.

Both learned and hybrid bundles are ready on the captured local machine. Readiness
does not authorize execution: the report keeps authorization false and performs no
model operation. With this step, the first declared no-code CLI infrastructure is
complete. Real training, evaluation, export, and deployment remain separate evidence
categories and still gate the 60% milestone.
