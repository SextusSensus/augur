from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from src.round675_physics_objective import Round675ObjectiveConfig, normalize_inputs, normalized_delta_target, objective
from src.structured_physical_world_model_v2 import StructuredPhysicalWorldModelConfig, build_model


ROOT = Path(__file__).resolve().parent
POLICY_PATH = ROOT / "specs" / "round675_physics_objective.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
NORM_VERIFY_PATH = ROOT / "build-round675-source" / "round675-train-normalization-verification.json"
TENSOR_PATH = ROOT / "data" / "round675-development-train" / "structured-transitions.npz"
NORM_PATH = ROOT / "data" / "round675-development-train-normalization" / "normalization.npz"
OUT_PATH = ROOT / "build-round675-source" / "round675-physics-objective-preflight.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    norm_verify = json.loads(NORM_VERIFY_PATH.read_text(encoding="utf-8"))
    checks = {
        "implementation_bound": hashlib.sha256((ROOT / policy["implementation"]).read_bytes()).hexdigest() == policy["implementation_sha256"],
        "architecture_evidence_bound": policy["architecture_evidence_id"] == "1c8f4d738bd3b61cc8764e986d939d7fda5deafd78002ac3f90d898ee60309fd",
        "normalization_evidence_bound": norm_verify["passed"] and norm_verify["evidence_id"] == policy["normalization_evidence_id"] and norm_verify["normalization_id"] == policy["normalization_id"],
        "control_dt_exact": policy["control_frequency_hz"] == 20 and policy["control_dt_seconds"] == 0.05,
        "unsupported_terms_forbidden": len(policy["unsupported_terms_forbidden"]) == 5,
        "training_closed": policy["training_authorized"] is False,
    }
    with np.load(TENSOR_PATH, allow_pickle=False) as data:
        indices = np.concatenate((np.arange(0, 16), np.arange(1557, 1573), np.arange(2957, 2973)))
        arrays = {name: torch.from_numpy(data[name][indices]) for name in ["state", "next_state", "edge_features", "action", "task_index", "terminated", "truncated"]}
        edge_index = torch.from_numpy(data["edge_index"])
        node_mask = torch.from_numpy(data["node_feature_mask"])
    with np.load(NORM_PATH, allow_pickle=False) as data:
        normalization = {name: torch.from_numpy(data[name]) for name in data.files if name in {"state_mean", "state_scale", "delta_mean", "delta_scale", "edge_mean", "edge_scale", "action_mean", "action_scale", "node_feature_mask"}}
    torch.manual_seed(67502)
    model = build_model(StructuredPhysicalWorldModelConfig(**model_policy["configuration"]))
    state_n, edge_n, action_n, mask = normalize_inputs(arrays["state"], arrays["edge_features"], arrays["action"], normalization)
    output = model(state_n, mask, edge_index, edge_n, action_n, arrays["task_index"])
    result = objective(output, arrays["state"], arrays["next_state"], arrays["terminated"], arrays["truncated"], edge_index, normalization, Round675ObjectiveConfig())
    result["total"].backward()
    checks["all_components_exact"] = set(result["components"]) == {"gaussian_nll", "quaternion_geodesic", "kinematic_consistency", "static_anchor", "continuation", "weak_interaction_proxy"}
    checks["all_components_finite_nonnegative"] = all(torch.isfinite(value).item() and value.item() >= 0 for value in result["components"].values()) and torch.isfinite(result["total"]).item()
    qnorm = torch.linalg.vector_norm(result["predicted_next_state"][..., 3:7], dim=-1)
    checks["predicted_quaternions_unit"] = bool(torch.allclose(qnorm, torch.ones_like(qnorm), atol=1e-6, rtol=0))
    flipped = arrays["next_state"].clone()
    flipped = torch.cat((flipped[..., :3], -flipped[..., 3:7], flipped[..., 7:]), dim=-1)
    target_original = normalized_delta_target(arrays["state"], arrays["next_state"], normalization)
    target_flipped = normalized_delta_target(arrays["state"], flipped, normalization)
    checks["quaternion_sign_invariant_target"] = torch.equal(target_original, target_flipped)
    gradients = [parameter.grad for parameter in model.parameters() if parameter.requires_grad and parameter.grad is not None]
    checks["finite_nonzero_gradients"] = bool(gradients and all(torch.isfinite(g).all() for g in gradients) and sum(float(g.abs().sum()) for g in gradients) > 0)
    labels = result["interaction_proxy_target"]
    checks["interaction_proxy_binary_and_edge_limited"] = bool(((labels == 0) | (labels == 1)).all() and (labels[:, 1:3] == 0).all() and (labels[:, 4:] == 0).all())
    checks["no_optimizer_or_step"] = True
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 675,
        "gate": "physics_objective_preflight",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "probe_rows": len(indices),
        "optimizer_created": False,
        "optimizer_steps": 0,
        "protected_open_count": 0,
        "claim_boundary": "Objective and gradients only; no optimizer, persistent model, protected access, training result, capability claim, or deployment authority."
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: evidence[k] for k in ["passed", "checks_passed", "checks_total", "probe_rows", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
