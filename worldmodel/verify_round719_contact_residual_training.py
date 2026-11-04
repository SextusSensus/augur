from __future__ import annotations
import hashlib, json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import canonical_id, sha256
from src.round719_contact_residual_ranker import ContactResidualSetRanker


def main() -> None:
    root = Path(__file__).resolve().parent
    build = root / "build-round719-contact-residual-training"
    result = json.loads((build / "training-result.json").read_text())
    source_dir = root / "data/round686-regret-sensitive-features"
    manifest = json.loads((source_dir / "manifest.json").read_text())
    verification = json.loads((source_dir / "verification.json").read_text())
    with np.load(source_dir / "features.npz", allow_pickle=False) as data:
        peg = data["task_index"] == 2
        inventory = (int(peg.sum()), set(data["role"][peg].tolist()), data["raw_features"][peg].shape)
    stored_id = result.pop("result_id")
    checks = {
        "schema_status": result.get("schema") == "worldmodel.round719.contact-residual-training-result.v1" and result.get("status") == "terminal_training_complete_round719_development_unopened",
        "identity": stored_id == canonical_id(result),
        "source_manifest": result.get("source_manifest_id") == manifest.get("manifest_id") and result.get("source_verification_evidence_id") == verification.get("evidence_id"),
        "source_verified": verification.get("status") == "passed" and verification.get("checks_passed") == verification.get("checks_total") == 14,
        "source_tensor": sha256(source_dir / "features.npz") == manifest.get("tensor_sha256"),
        "peg_inventory": inventory == (480, {"train"}, (480, 8, 477)),
        "feature_boundary": result.get("feature_width") == 227 and result.get("predicted_successor_features_used") is False,
        "preregistration": result.get("preregistration_sha256") == sha256(root / "specs/round719_contact_residual_ranker_preregistration.json"),
        "run_inventory": result.get("member_count") == 3 and result.get("total_optimizer_steps") == 12000 and [r["seed"] for r in result["runs"]] == [71901, 71902, 71903],
        "fixed_terminals": all(r["optimizer_steps"] == r["terminal_metrics"]["step"] == 4000 for r in result["runs"]),
        "checkpoint_hashes": all(sha256(root / r["checkpoint_path"]) == r["checkpoint_sha256"] for r in result["runs"]),
        "finite_metrics": all(np.isfinite(list(r["terminal_metrics"].values())).all() for r in result["runs"]),
        "independent_parameters": len({r["parameter_hash"] for r in result["runs"]}) == 3,
        "firewalls": result.get("rejected_development_data_access_count") == result.get("round684_access_count") == result.get("hardware_dispatch_count") == 0,
    }
    strict_load = True
    try:
        for row in result["runs"]:
            checkpoint = torch.load(root / row["checkpoint_path"], map_location="cpu", weights_only=False)
            model = ContactResidualSetRanker(); model.load_state_dict(checkpoint["model_state_dict"], strict=True)
            if checkpoint["feature_mean"].shape != (227,) or checkpoint["feature_scale"].shape != (227,): strict_load = False
    except Exception:
        strict_load = False
    checks["strict_model_load"] = strict_load
    checks = {k: bool(v) for k, v in checks.items()}
    evidence = {"schema":"worldmodel.round719.contact-residual-training-verification.v1","round":719,"status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"training_result_id":stored_id,"round719_development_authorized":all(checks.values()),"round684_seeds_opened":False}
    evidence["evidence_id"] = canonical_id(evidence)
    (build / "training-verification.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__": main()
