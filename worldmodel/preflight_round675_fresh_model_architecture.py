from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from src.structured_physical_world_model_v2 import StructuredPhysicalWorldModelConfig, build_model, parameter_inventory


ROOT = Path(__file__).resolve().parent
POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
TENSOR_VERIFY_PATH = ROOT / "build-round675-source" / "round675-development-tensorization-verification.json"
NPZ_PATH = ROOT / "data" / "round675-development-train" / "structured-transitions.npz"
OUT_PATH = ROOT / "build-round675-source" / "round675-fresh-model-architecture-preflight.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    tensor_verify = json.loads(TENSOR_VERIFY_PATH.read_text(encoding="utf-8"))
    implementation = ROOT / policy["implementation"]
    config = StructuredPhysicalWorldModelConfig(**policy["configuration"])
    checks = {
        "tensor_evidence_bound": tensor_verify["passed"] and tensor_verify["evidence_id"] == policy["tensorization_evidence_id"],
        "implementation_bound": hashlib.sha256(implementation.read_bytes()).hexdigest() == policy["implementation_sha256"],
        "fresh_initialization_required": policy["fresh_initialization_required"] is True,
        "old_weights_forbidden": policy["round673_weight_import_forbidden"] is True,
        "training_closed": policy["training_authorized"] is False,
        "protected_closed": policy["protected_access_forbidden"] is True,
    }
    torch.manual_seed(67501)
    model = build_model(config)
    checks["parameter_inventory_exact"] = parameter_inventory(model) == policy["parameter_inventory"]
    model.eval()
    with np.load(NPZ_PATH, allow_pickle=False) as data:
        indices = np.asarray([0, 1557, 2957], dtype=np.int64)
        state = torch.from_numpy(data["state"][indices])
        mask = torch.from_numpy(data["node_feature_mask"])
        edge_index = torch.from_numpy(data["edge_index"])
        edges = torch.from_numpy(data["edge_features"][indices])
        action = torch.from_numpy(data["action"][indices])
        task = torch.from_numpy(data["task_index"][indices])
    with torch.no_grad():
        first = model(state, mask, edge_index, edges, action, task)
        replay = model(state, mask, edge_index, edges, action, task)
        perturbed_action = action.clone()
        perturbed_action[:, 0] += 0.125
        intervention = model(state, mask, edge_index, edges, perturbed_action, task)
    checks["outputs_exact"] = set(first) == {"next_state_mean", "delta_mean", "log_variance", "contact_logits", "validity_logits", "node_feature_mask"}
    checks["shapes_exact"] = first["next_state_mean"].shape == (3, 4, 31) and first["contact_logits"].shape == (3, 12) and first["validity_logits"].shape == (3, 4)
    checks["finite_outputs"] = all(torch.isfinite(value).all().item() for key, value in first.items() if key != "node_feature_mask")
    checks["deterministic_replay"] = all(torch.equal(first[key], replay[key]) for key in first)
    checks["invalid_residual_zero"] = bool((first["delta_mean"][:, 1:, 13:] == 0).all())
    per_node_effect = (first["next_state_mean"] - intervention["next_state_mean"]).abs().sum(dim=-1)
    checks["action_intervention_reaches_all_nodes"] = bool((per_node_effect > 0).all())
    model.train()
    prediction = model(state, mask, edge_index, edges, action, task)
    loss = (
        ((prediction["next_state_mean"] - state) ** 2 * prediction["node_feature_mask"]).mean()
        + prediction["log_variance"].square().mean() * 0.001
        + prediction["contact_logits"].square().mean() * 0.01
        + prediction["validity_logits"].square().mean() * 0.01
    )
    loss.backward()
    gradients = [parameter.grad for parameter in model.parameters() if parameter.requires_grad]
    checks["finite_backward"] = bool(torch.isfinite(loss) and gradients and all(gradient is not None and torch.isfinite(gradient).all() for gradient in gradients))
    checks["no_parameter_step"] = True
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "fresh_graph_model_architecture_preflight",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "parameter_inventory": parameter_inventory(model),
        "probe_batch_indices": [0, 1557, 2957],
        "optimizer_created": False,
        "optimizer_steps": 0,
        "protected_open_count": 0,
        "claim_boundary": "Architecture execution and gradients only; no optimizer, persistent initialization, trained model, protected access, capability claim, or deployment authority."
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["passed", "checks_passed", "checks_total", "parameter_inventory", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
