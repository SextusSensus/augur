from __future__ import annotations

import hashlib
import json
from pathlib import Path

from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
CAMPAIGN_EVIDENCE = ROOT / "data/round-673-complete-training-campaign-evidence.json"
OUTPUT = ROOT / "data/round-674-evaluation-custody.json"
EXPECTED_CAMPAIGN_ID = "fb93e0eef11f00f836ab149c969ec62cb722627a251d5c059c4f6f526d6abc0b"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(path: str) -> dict[str, str]:
    return {"path": path, "sha256": sha256(ROOT / path)}


def main() -> int:
    campaign = json.loads(CAMPAIGN_EVIDENCE.read_text())
    if campaign.get("status") != "pass" or campaign.get("evidence_identity") != EXPECTED_CAMPAIGN_ID:
        raise ValueError("Round 673 campaign evidence differs")
    authorization = json.loads((ROOT / "data/round-673-development-training-authorization.json").read_text())
    terminal_models: dict[str, object] = {}
    for run_id, run_spec in authorization["runs"].items():
        step = int(run_spec["steps"])
        prefix = f"data/round673-development-training/{run_id}/checkpoints/{step:06d}"
        checkpoint = json.loads((ROOT / prefix / "checkpoint.json").read_text())
        terminal_models[run_id] = {
            "seed": run_spec["seed"],
            "variant": run_spec["variant"],
            "source_index": run_spec.get("source_index"),
            "optimizer_step": step,
            "checkpoint_id": checkpoint["checkpoint_id"],
            "parameter_digest": checkpoint["parameter_digest"],
            "checkpoint": reference(f"{prefix}/checkpoint.json"),
            "manifest": reference(f"{prefix}/manifest.json"),
            "model": reference(f"{prefix}/model.safetensors"),
            "run_result": reference(f"data/round673-development-training/{run_id}/result.json"),
            "training_evidence": reference(f"data/round-673-{run_id}-training-evidence.json"),
        }
    custody = {
        "schema": "worldmodel.round674.evaluation-custody.v1",
        "round": 674,
        "gate": 1,
        "status": "frozen-before-evaluator-implementation-or-target-access",
        "campaign_evidence": {**reference("data/round-673-complete-training-campaign-evidence.json"), "evidence_identity": EXPECTED_CAMPAIGN_ID},
        "training_authorization": reference("data/round-673-development-training-authorization.json"),
        "architecture": reference("src/hierarchical_relational_dynamics_v1.py"),
        "functional_rollout": reference("src/round673_functional_rollout.py"),
        "representation": reference("specs/round672_gate3_hierarchical_representation_contract.json"),
        "role_contract": reference("specs/round672_gate4_multiaxis_roles_structural_witness.json"),
        "preregistration": reference("specs/round672_gate5_architecture_training_preregistration.json"),
        "rollout_semantics": reference("specs/round672_gate6_rollout_training_semantics.json"),
        "evaluation_plan": reference("docs/rounds/674_learned_capability_evaluation_plan.md"),
        "terminal_models": terminal_models,
        "run_count": len(terminal_models),
        "primary_members": ["primary-member-1", "primary-member-2", "primary-member-3"],
        "ablations": ["state-only", "one-step-only", "no-body-adapter", "no-task-adapter", "no-relations"],
        "specialists": ["specialist-aloha", "specialist-droid", "specialist-panda"],
        "protected_order": ["within_domain_replay_test", "task_transfer_test", "embodiment_transfer_test", "stress", "decision"],
        "development_calibration_open_count": 0,
        "protected_open_counts": {role: 0 for role in ("within_domain_replay_test", "task_transfer_test", "embodiment_transfer_test", "stress", "decision")},
        "checkpoint_selection_allowed": False,
        "weight_modification_allowed": False,
        "acceptance_rule_modification_allowed": False,
        "partial_metric_promotion_allowed": False,
        "training_executed": False,
        "targets_opened": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "progress_change_allowed": False,
    }
    custody["custody_id"] = hashlib.sha256(canonical(custody)).hexdigest()
    OUTPUT.write_bytes(canonical(custody))
    print(json.dumps(custody, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
