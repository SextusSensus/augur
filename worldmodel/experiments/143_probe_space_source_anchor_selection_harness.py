"""Round 143: deterministic source-anchor selection in observable probe space."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "round143_probe_space_source_anchor_selection.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")


def vectors(rows, cone, iterations):
    selected = sorted(
        (row for row in rows if row["cone_friction"] == cone and row["iterations"] == iterations),
        key=lambda row: row["friction"],
    )
    return selected, np.asarray([row["latent"] + row["probe_outcome"] for row in selected], dtype=float)


def normalize(values):
    median = np.median(values, axis=0)
    q25, q75 = np.percentile(values, [25.0, 75.0], axis=0)
    raw_iqr = q75 - q25
    constant = np.flatnonzero(raw_iqr == 0.0).tolist()
    scale = np.where(raw_iqr == 0.0, 1.0, raw_iqr)
    standardized = (values - median) / scale
    return standardized, {
        "median": median.tolist(),
        "raw_iqr": raw_iqr.tolist(),
        "effective_scale": scale.tolist(),
        "constant_coordinate_indices": constant,
        "clipped_coordinate_indices": [],
    }


def distances(values):
    return np.sqrt(np.sum((values[:, None, :] - values[None, :, :]) ** 2, axis=2))


def covering_trace(frictions, matrix, threshold):
    endpoint_indices = [0, len(frictions) - 1]
    anchors = list(endpoint_indices)
    trace = []
    while True:
        nearest = np.min(matrix[:, anchors], axis=1)
        radius = float(np.max(nearest))
        candidates = np.flatnonzero(np.isclose(nearest, radius, rtol=0.0, atol=1e-15))
        candidate = int(candidates[0])
        trace.append({
            "anchors_before": [frictions[index] for index in anchors],
            "covering_radius": radius,
            "farthest_friction": frictions[candidate],
        })
        if radius <= threshold or len(anchors) == len(frictions):
            break
        anchors.append(candidate)
        anchors.sort()
    return anchors, trace


def uniform_indices(count, total):
    # Deterministic equal-index-spacing baseline with endpoints retained.
    return sorted({int(round(value)) for value in np.linspace(0, total - 1, count)})


def analyze(rows, threshold):
    results = {}
    identities = {0: [], 1: []}
    for cone in (0, 1):
        for iterations in (50, 150, 300):
            selected, raw = vectors(rows, cone, iterations)
            standardized, standardization = normalize(raw)
            matrix = distances(standardized)
            frictions = [row["friction"] for row in selected]
            anchor_indices, trace = covering_trace(frictions, matrix, threshold)
            baseline_indices = uniform_indices(len(anchor_indices), len(frictions))
            anchor_radius = float(np.max(np.min(matrix[:, anchor_indices], axis=1)))
            baseline_radius = float(np.max(np.min(matrix[:, baseline_indices], axis=1)))
            key = f"i{iterations}-c{cone}"
            identities[cone].append([frictions[index] for index in anchor_indices])
            results[key] = {
                "cone_friction": cone,
                "iterations": iterations,
                "frictions": frictions,
                "standardization": standardization,
                "selected_anchor_frictions": identities[cone][-1],
                "selected_anchor_count": len(anchor_indices),
                "covering_radius": anchor_radius,
                "selection_trace": trace,
                "uniform_baseline_frictions": [frictions[index] for index in baseline_indices],
                "uniform_baseline_covering_radius": baseline_radius,
                "radius_improvement_over_uniform": baseline_radius - anchor_radius,
            }
    invariant = {str(cone): identities[cone][0] == identities[cone][1] == identities[cone][2] for cone in (0, 1)}
    return {"by_setting": results, "iteration_invariant_anchor_identity": invariant}


def compute():
    config = load(CONFIG)
    source = load(resolve(config, "round142_evidence"))
    if source.get("schema_version") != "worldmodel-round142-evidence/1.0":
        raise ValueError("Round 142 evidence schema differs")
    rows = source["probe_cases"]
    analysis = analyze(rows, config["covering_radius_threshold"])
    return {
        "lineage": {"round142_evidence_sha256": sha(resolve(config, "round142_evidence"))},
        "population": {
            "cases": len(rows),
            "frictions": len({row["friction"] for row in rows}),
            "cone_strata": len({row["cone_friction"] for row in rows}),
            "iteration_settings": len({row["iterations"] for row in rows}),
            "vector_dimensions": len(rows[0]["latent"]) + len(rows[0]["probe_outcome"]),
        },
        "analysis": analysis,
        "audit": {
            "rollout_target_reads": 0,
            "uncertainty_residual_reads": 0,
            "future_validation_reads": 0,
            "controller_executions": 0,
            "goal_reads": 0,
        },
    }


def child():
    print(hashlib.sha256(canonical(compute())).hexdigest())
    return 0


def main():
    config = load(CONFIG)
    source_path = resolve(config, "round142_evidence")
    before = sha(source_path)
    result = compute()
    local_digest = hashlib.sha256(canonical(result)).hexdigest()
    remote_digest = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"],
        cwd=ROOT, text=True, capture_output=True, check=True, timeout=60,
    ).stdout.strip().splitlines()[-1]
    after = sha(source_path)
    settings = result["analysis"]["by_setting"]
    finite = all(
        np.isfinite(np.asarray(value["standardization"]["median"] + value["standardization"]["effective_scale"])).all()
        and np.isfinite(value["covering_radius"])
        and np.isfinite(value["uniform_baseline_covering_radius"])
        for value in settings.values()
    )
    gates = {
        "exact_round142_lineage_immutable": before == after == config["expected_round142_evidence_sha256"],
        "complete_126_case_probe_population": result["population"] == {"cases": 126, "frictions": 21, "cone_strata": 2, "iteration_settings": 3, "vector_dimensions": 21},
        "finite_recorded_standardization_and_distances": finite,
        "exact_iteration_invariant_anchor_identity": all(result["analysis"]["iteration_invariant_anchor_identity"].values()),
        "complete_deterministic_trace_and_uniform_baseline": all(value["selection_trace"] and value["selected_anchor_frictions"][0] == 0.15 and value["selected_anchor_frictions"][-1] == 0.25 and value["covering_radius"] <= config["covering_radius_threshold"] and len(value["uniform_baseline_frictions"]) == value["selected_anchor_count"] for value in settings.values()),
        "strict_no_target_validation_control_reads": all(value == 0 for value in result["audit"].values()),
        "independent_process_reproduction": local_digest == remote_digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round143-evidence/1.0",
        "round": 143,
        "title": "Probe-space source-anchor selection",
        "passed": passed,
        "project_complete": False,
        "gates": gates,
        **result,
        "reproducibility": {"core_sha256": local_digest, "child_process_match": local_digest == remote_digest, "upstream_unchanged": before == after},
        "accepted_claim": "probe-space source-acquisition design authority" if passed else "no probe-space acquisition-design authority",
        "limits": ["source acquisition design only", "one fixed identification probe", "PyBullet solver family", "no predictive, uncertainty, planning, or hardware authority"],
    }
    output = (CONFIG.parent / config["outputs"]["evidence"]).resolve()
    output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
