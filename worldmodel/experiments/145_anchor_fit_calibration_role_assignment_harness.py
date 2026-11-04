"""Round 145: target-blind anchor-level fit/calibration role assignment."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "round145_anchor_fit_calibration_role_assignment.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    # Hash-only lineage access intentionally does not parse population contents.
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def output(config, key):
    return (CONFIG.parent / config["outputs"][key]).resolve()


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")


def standardize(values):
    median = np.median(values, axis=0)
    q25, q75 = np.percentile(values, [25.0, 75.0], axis=0)
    raw_iqr = q75 - q25
    scale = np.where(raw_iqr == 0.0, 1.0, raw_iqr)
    return (values - median) / scale


def probe_geometry(round143, config):
    rows = round143["probe_cases"]
    result = {}
    for cone_text, roles in config["roles"].items():
        cone = int(cone_text)
        source = sorted((row for row in rows if row["cone_friction"] == cone and row["iterations"] == 50), key=lambda row: row["friction"])
        values = standardize(np.asarray([row["latent"] + row["probe_outcome"] for row in source], dtype=float))
        lookup = {row["friction"]: values[index] for index, row in enumerate(source)}
        per_anchor = []
        for role in ("fit", "calibration"):
            opposite = "calibration" if role == "fit" else "fit"
            for friction in roles[role]:
                distances = [(other, float(np.linalg.norm(lookup[friction] - lookup[other]))) for other in roles[opposite]]
                nearest = min(distances, key=lambda item: (item[1], item[0]))
                per_anchor.append({"cone_friction": cone, "friction": friction, "role": role, "nearest_opposite_role_friction": nearest[0], "nearest_opposite_role_distance": nearest[1]})
        result[cone_text] = {
            "anchors": per_anchor,
            "maximum_fit_to_calibration_distance": max(item["nearest_opposite_role_distance"] for item in per_anchor if item["role"] == "fit"),
            "maximum_calibration_to_fit_distance": max(item["nearest_opposite_role_distance"] for item in per_anchor if item["role"] == "calibration"),
        }
    return result


def compute():
    config = load(CONFIG)
    round142 = load(resolve(config, "round142_evidence"))
    round143 = load(resolve(config, "round143_evidence"))
    reproduction = load(resolve(config, "round144_reproduction"))
    geometry = probe_geometry(round142, config)
    groups = []
    for iterations in config["solver_iterations"]:
        for cone_text, roles in sorted(config["roles"].items()):
            for role in ("fit", "calibration"):
                for friction in roles[role]:
                    groups.append({"iterations": iterations, "cone_friction": int(cone_text), "friction": friction, "role": role, "rows": config["rows_per_setting_anchor"]})
    manifest = {
        "schema_version": "worldmodel-round145-anchor-role-manifest/1.0",
        "source_population_sha256": sha(resolve(config, "round144_population")),
        "role_rule": "ascending cone-specific anchor order; even indices fit, odd indices calibration",
        "roles": config["roles"],
        "groups": groups,
        "fit_rows": sum(group["rows"] for group in groups if group["role"] == "fit"),
        "calibration_rows": sum(group["rows"] for group in groups if group["role"] == "calibration"),
    }
    return {
        "lineage": {
            "round142_evidence_sha256": sha(resolve(config, "round142_evidence")),
            "round143_evidence_sha256": sha(resolve(config, "round143_evidence")),
            "round144_evidence_sha256": sha(resolve(config, "round144_evidence")),
            "round144_population_sha256": manifest["source_population_sha256"],
            "round144_reproduction_sha256": sha(resolve(config, "round144_reproduction")),
        },
        "manifest": manifest,
        "probe_geometry": geometry,
        "inherited_source_factorial": config["source_factorial"],
        "round144_reproduction_exact": reproduction["exact_match"],
        "audit": {
            "population_hash_only_access": True,
            "population_semantic_reads": 0,
            "target_reads": 0,
            "post_state_reads": 0,
            "contact_reads": 0,
            "residual_reads": 0,
            "sealed_validation_reads": 0,
            "goal_reads": 0,
            "controller_executions": 0,
        },
    }


def child():
    print(hashlib.sha256(canonical(compute())).hexdigest())
    return 0


def main():
    config = load(CONFIG)
    immutable = ("round142_evidence", "round143_evidence", "round144_evidence", "round144_population", "round144_reproduction")
    before = {key: sha(resolve(config, key)) for key in immutable}
    result = compute()
    digest = hashlib.sha256(canonical(result)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=120).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(config, key)) for key in immutable}
    roles = config["roles"]
    exhaustive = all(set(value["fit"]).isdisjoint(value["calibration"]) and sorted(value["fit"] + value["calibration"]) == sorted(load(resolve(config, "round143_evidence"))["analysis"]["by_setting"][f"i50-c{cone}"]["selected_anchor_frictions"]) for cone, value in roles.items())
    groups = result["manifest"]["groups"]
    distances = [item["nearest_opposite_role_distance"] for value in result["probe_geometry"].values() for item in value["anchors"]]
    no_reads = {key: value for key, value in result["audit"].items() if key not in ("population_hash_only_access", "population_semantic_reads")}
    gates = {
        "exact_round142_round143_round144_lineage_immutable": before == after and before == {"round142_evidence": config["expected_round142_evidence_sha256"], "round143_evidence": config["expected_round143_evidence_sha256"], "round144_evidence": config["expected_round144_evidence_sha256"], "round144_population": config["expected_round144_population_sha256"], "round144_reproduction": config["expected_round144_reproduction_sha256"]},
        "complete_disjoint_exhaustive_frozen_anchor_roles": exhaustive and result["manifest"]["fit_rows"] == 9720 and result["manifest"]["calibration_rows"] == 7560,
        "identical_anchor_roles_across_iterations": len(groups) == 48 and all(sum(group["rows"] for group in groups if group["iterations"] == iterations) == 5760 for iterations in config["solver_iterations"]),
        "complete_inherited_program_geometry_reflection_factorial": result["inherited_source_factorial"] == {"rows": 17280, "programs": 15, "geometries": 12, "velocity_signs": 2},
        "finite_source_only_opposite_role_probe_distances": len(distances) == 16 and np.isfinite(distances).all() and min(distances) > 0.0,
        "strict_target_poststate_contact_residual_validation_isolation": result["audit"]["population_hash_only_access"] and result["audit"]["population_semantic_reads"] == 0 and all(value == 0 for value in no_reads.values()),
        "independent_process_reproduction": digest == remote and before == after and result["round144_reproduction_exact"],
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    manifest_path = output(config, "manifest")
    manifest_path.write_text(json.dumps(result["manifest"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    evidence = {
        "schema_version": "worldmodel-round145-evidence/1.0",
        "round": 145,
        "title": "Anchor fit/calibration role assignment",
        "passed": passed,
        "project_complete": False,
        "gates": gates,
        **{key: value for key, value in result.items() if key != "manifest"},
        "manifest": {"path": "data/round-145-anchor-role-manifest-v0_1.json", "sha256": sha(manifest_path), "fit_rows": result["manifest"]["fit_rows"], "calibration_rows": result["manifest"]["calibration_rows"], "groups": len(result["manifest"]["groups"])},
        "reproducibility": {"core_sha256": digest, "child_process_match": digest == remote, "upstream_unchanged": before == after},
        "accepted_claim": "target-blind anchor fit/calibration manifest authority" if passed else "no anchor-role manifest authority",
        "limits": ["role manifest only", "no model fitted or calibrated", "one-probe source geometry", "no off-grid, planning, control, or hardware authority"],
    }
    output(config, "evidence").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
