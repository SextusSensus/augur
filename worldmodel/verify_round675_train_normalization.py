from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from fit_round675_train_normalization import canonical, commitment, statistics


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round675_train_normalization.json"
TENSOR_PATH = ROOT / "data" / "round675-development-train" / "structured-transitions.npz"
NORM_PATH = ROOT / "data" / "round675-development-train-normalization" / "normalization.npz"
MANIFEST_PATH = ROOT / "data" / "round675-development-train-normalization" / "normalization-manifest.json"
OUT_PATH = ROOT / "build-round675-source" / "round675-train-normalization-verification.json"


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        state, next_state = source["state"], source["next_state"]
        mask, edges, action = source["node_feature_mask"], source["edge_features"], source["action"]
    floor = float(spec["scale_floor"])
    sm, ss, sd = statistics(state, mask, floor)
    dm, ds, dd = statistics(next_state - state, mask, floor)
    em, es, ed = statistics(edges, None, floor)
    am, ass, ad = statistics(action, None, floor)
    q = spec["quaternion_component_indices"]
    sm[:, q], ss[:, q], sd[:, q] = 0.0, 1.0, False
    expected64 = {
        "state_mean_float64": sm, "state_scale_float64": ss,
        "delta_mean_float64": dm, "delta_scale_float64": ds,
        "edge_mean_float64": em, "edge_scale_float64": es,
        "action_mean_float64": am, "action_scale_float64": ass,
    }
    expected = {name.replace("_float64", ""): value.astype(np.float32) for name, value in expected64.items()}
    expected.update({"node_feature_mask": mask, "state_degenerate_mask": sd, "delta_degenerate_mask": dd, "edge_degenerate_mask": ed, "action_degenerate_mask": ad})
    with np.load(NORM_PATH, allow_pickle=False) as bundle:
        actual = {name: bundle[name] for name in bundle.files}
    checks = {
        "tensorization_bound": manifest["tensorization_id"] == spec["tensorization_id"],
        "fit_role_exact": manifest["fit_role"] == "development_train",
        "source_rows_exact": manifest["source_rows"] == 5907,
        "normalization_byte_commitment": hashlib.sha256(NORM_PATH.read_bytes()).hexdigest() == manifest["normalization_npz_sha256"],
        "array_names_exact": set(actual) == set(expected),
        "float64_precast_exact": all(commitment(value) == manifest["float64_precast_commitments"][name] for name, value in expected64.items()),
        "output_arrays_exact": all(np.array_equal(actual[name], value) and commitment(value) == manifest["output_arrays"][name]["commitment"] for name, value in expected.items()),
        "quaternion_input_identity": bool(np.all(actual["state_mean"][:, q] == 0) and np.all(actual["state_scale"][:, q] == 1)),
        "invalid_feature_identity": bool(np.all(actual["state_mean"][~mask] == 0) and np.all(actual["state_scale"][~mask] == 1) and np.all(actual["delta_mean"][~mask] == 0) and np.all(actual["delta_scale"][~mask] == 1)),
        "positive_finite_scales": all(np.isfinite(actual[name]).all() and np.all(actual[name] > 0) for name in ["state_scale", "delta_scale", "edge_scale", "action_scale"]),
        "degenerate_counts_exact": manifest["degenerate_counts"] == {"state": int(sd.sum()), "delta": int(dd.sum()), "edge": int(ed.sum()), "action": int(ad.sum())},
        "protected_closed": manifest["protected_open_count"] == 0,
        "training_not_started": manifest["training_started"] is False,
    }
    identity_payload = {k: v for k, v in manifest.items() if k != "normalization_id"}
    checks["normalization_identity"] = manifest["normalization_id"] == canonical(identity_payload)
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "development_train_normalization",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "normalization_id": manifest["normalization_id"],
        "claim_boundary": "Train-only normalization is frozen; no model initialization, optimizer, protected access, calibration, evaluation, or capability claim."
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["passed", "checks_passed", "checks_total", "normalization_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
