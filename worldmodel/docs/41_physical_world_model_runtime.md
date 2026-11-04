# Physical world model runtime

The research runtime exposes the implemented structured reasoning chain:

`structured state + causal history + candidate actions -> predicted physical successors -> utility/uncertainty/tail risk -> selected action`

## Install and run

From `worldmodel`:

```powershell
python -m pip install -r requirements-runtime.txt
python examples/decide_from_npz.py
python verify_physical_world_model_api.py
```

The public class is `src.physical_world_model.PhysicalWorldModel`. Its `decide(state, history, candidate_actions, goal)` method requires state `[4,31]`, history `[1..8,204]`, eight candidate actions `[8,8]`, and a goal mapping containing `task_id`, `task_geometry [6]`, `task_geometry_mask [6]`, and optionally `previous_action [8]`.

The result includes the selected action/index, predicted successor `[4,31]`, expected utility, ensemble uncertainty, regret 0.90 quantile, catastrophic probability, decision source, checkpoint identities, and explicit execution authority.

## Current scientific boundary

The API is deterministic, permutation-equivariant, finite, schema-checked, and fail-closed. It is a research inference package, not an approved controller. Round 741 learned-only calibration failed four of five gates. The one permitted persistence fallback also failed selection and calibration, so fresh closed-loop collection remains scientifically unauthorized. `execution_authorized` therefore remains false.

Training remains reproducible with the frozen commands:

```powershell
python train_round736_factorized_recurrent_belief_value.py
python train_round741_distributional_tail_regret.py
```

Those commands require their verified tensor manifests and a CUDA runtime; they fail closed when prerequisites differ.

## Optional natural-language interface

The local semantic layer uses Qwen3-0.6B Q8 for intent translation and explanations, strict Pydantic schemas for validation, and deterministic Python policy normalization for safety-critical meanings such as “carefully.” Qwen never selects an action.

```powershell
python download_qwen_semantic_model.py
python verify_semantic_world_model.py
python examples/semantic_decide.py
```

The GGUF is stored under ignored `models/`. Override it with `WORLDMODEL_QWEN_GGUF`. The pipeline is `instruction -> GoalIntent -> PhysicalWorldModel.decide() -> DecisionExplanation`.

## Browser test lab

```powershell
python ui/run.py
```

Open `http://127.0.0.1:8765`. The default button always evaluates all 128 selection cases, shows live progress and aggregate quality metrics, and lists every epsilon failure for one-click inspection. Calibration cases remain excluded from this tuning workflow. The dashboard also provides validated intent, candidate scores, predicted structured movement, uncertainty, tail risk, oracle regret, and explicit simulation/hardware authority indicators.
