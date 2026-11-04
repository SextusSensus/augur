# Physical World Model

The Physical World Model predicts how structured physical scenes may change under candidate actions. It is designed for robotics, simulation, and embodied-agent systems that need more than a next-state estimate: the runtime also reports uncertainty, tail risk, provenance, and whether a result is allowed to influence execution.

## Runtime contract

The implemented decision path is:

```text
structured state + causal history + candidate actions + goal
    -> embodiment and task normalization
    -> action-conditioned successor prediction
    -> expected utility, uncertainty, regret, and catastrophic risk
    -> constrained action selection or analytic fallback
    -> decision record with evidence and authority
```

The public entry point is `src.physical_world_model.PhysicalWorldModel`.

```python
from src.physical_world_model import PhysicalWorldModel

model = PhysicalWorldModel()
decision = model.decide(
    state=state,
    history=history,
    candidate_actions=candidate_actions,
    goal=goal,
)

print(decision.selected_action)
print(decision.predicted_successor)
print(decision.uncertainty)
print(decision.catastrophic_probability)
```

Inputs are finite, typed arrays with explicit task geometry and masks. Malformed shapes, non-finite values, incompatible semantics, or missing evidence fail before inference. The result includes the selected action and index, predicted structured successor, expected utility, ensemble uncertainty, 90th-percentile regret, catastrophic probability, decision source, checkpoint identities, and execution-authority flags.

## Architecture

### Typed world state

Adapters translate robot, simulator, or environment data into a shared representation without discarding native meaning. Units, coordinate frames, masks, topology, contacts, task geometry, and provenance remain explicit. Missing information is represented as missing information; the system does not infer undocumented semantics from numeric columns.

### Shared dynamics with bounded adapters

Embodiment and task adapters map native state and actions into a shared relational dynamics core. Native decoders return predictions in the original interface. This keeps common physical structure reusable while limiting how much must be retrained for a new task or body.

### Analytic proposal plus learned correction

Where physical structure is known, the runtime starts from an analytic proposal and learns a bounded correction. This reduces the data and compute needed to learn basic behavior, improves extrapolation, and leaves a deterministic fallback when learned confidence is insufficient.

### Multi-horizon uncertainty

The model separates expected behavior from uncertainty and tail risk. Ensemble disagreement captures epistemic uncertainty; distributional heads estimate regret and catastrophic probability. Calibration and acceptance are evaluated independently rather than inferred from training loss.

### Evidence-gated planning

Candidate actions are compared under the same goal and scene. The planner can select a learned action, use a conservative analytic fallback, or refuse authority. Every evaluated campaign is content-addressed and tied to immutable splits, checkpoints, baselines, and gate results.

## What makes it different

**One core across tasks and embodiments.** Shared relational dynamics carry reusable structure, while explicit adapters isolate differences in robot state, action space, and task geometry. This is the main path to transfer without losing traceability.

**Counterfactual action sensitivity.** The runtime scores candidate futures, not only the most likely continuation of the current state. Evaluation includes action permutation, multi-step rollout, and closed-loop decision tests so a model cannot pass by ignoring the action input or copying persistence.

**Uncertainty changes the decision.** Uncertainty is part of selection and fallback logic. The runtime exposes the full candidate score, uncertainty, regret, and risk vectors for inspection.

**Fail-closed authority.** Training completion does not imply deployment approval. Diagnostics distinguish experimental simulation, validated autonomy, hardware enablement, and execution authorization. The current public runtime keeps physical execution disabled.

**Reproducible evidence.** The repository contains frozen role assignments, data commitments, evaluation harnesses, baselines, negative results, and replay checks. Failed transfer or calibration results are preserved rather than overwritten by later tuning.

## Quality at controlled cost

| Lever | Cost effect | Quality protection |
| --- | --- | --- |
| Structured state instead of raw video in the decision core | Reduces input bandwidth and runtime memory | Preserves units, masks, contacts, topology, and causal history |
| Shared dynamics plus small adapters | Avoids a full model per robot or task | Keeps native encoders/decoders and task-specific evaluation |
| Analytic proposal with bounded residual | Requires fewer learned parameters and examples | Retains physically meaningful fallback behavior |
| Fixed candidate-set evaluation | Predictable latency and batch size | Compares actions under identical state and goal context |
| Small uncertainty ensembles | Lower cost than unrestricted sampling | Measures disagreement and supports selective fallback |
| Content-addressed checkpoints and cached tensors | Avoids repeated preparation and accidental retraining | Makes runs reproducible and detects changed inputs |
| Interruptible training workers | Reduces accelerator cost for resumable jobs | Checkpoint, lease, and recovery contracts prevent silent partial promotion |
| CPU control plane, GPU only for training/inference | Keeps always-on services inexpensive | Heavy computation remains isolated and observable |

The recommended production sequence is to validate data semantics on CPU, compile immutable training tensors once, train on interruptible accelerators with resumable checkpoints, calibrate on a frozen role, and promote only a package that passes the required held-out gates. Higher-cost models or longer horizons should be introduced only when they improve a named metric or close a documented failure.

## Run locally

From `worldmodel`:

```powershell
python -m pip install -r requirements-runtime.txt
python examples/decide_from_npz.py
python verify_physical_world_model_api.py
```

To open the browser test lab:

```powershell
python ui/run.py
```

Then open `http://127.0.0.1:8765`. The lab evaluates the frozen selection cases and exposes candidate scores, predicted movement, uncertainty, tail risk, regret, and authority state.

## What is included

- state, action, goal, topology, and uncertainty contracts;
- adapters and canonicalization logic;
- dynamics, decision, uncertainty, and fallback runtime code;
- training, calibration, and evaluation harnesses;
- frozen specifications, manifests, and evidence records;
- local runtime examples and browser test lab;
- reproducibility, replay, and packaging checks.

## What is not included

Source control does not contain production credentials, private datasets, hosted model weights, customer data, or provider-managed infrastructure.

Google Cloud and Nebius are replaceable compute and storage providers. Their account-level assets cannot be transferred through GitHub:

- service-account credentials, API secrets, IAM bindings, quotas, and billing;
- GPU reservations, provider images, warm disks, caches, and autoscaling state;
- private object-storage contents and generated customer artifacts;
- private checkpoints or datasets whose rights require a separate agreement;
- production telemetry and provider support arrangements.

The repository includes the interfaces and orchestration needed to connect equivalent services. Reproducing the exact hosted environment requires separately provisioned cloud accounts, model artifacts, and authorized data access.

## Scientific and product boundary

The present runtime is suitable for research inference, offline comparison, and simulation experiments. It is not an approved robot controller. Current evidence includes both successful within-domain results and rejected transfer/calibration campaigns. Unsupported or weakly calibrated conditions must fall back or stop rather than acquire authority from a demo result.

The detailed historical ledger is preserved in [`docs/42_experiment_status_archive.md`](docs/42_experiment_status_archive.md). The current runtime contract is described in [`docs/41_physical_world_model_runtime.md`](docs/41_physical_world_model_runtime.md).
