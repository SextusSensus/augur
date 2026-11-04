"""Round 198 reproducible physical novelty versus corruption Gauntlet."""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.physical_novelty import adjudicate_novelty, expand_support
from src.sealed_evaluation import canonical


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def known_rows():
    centers = ((0.75, 0.30, 0.80, 0.30), (1.50, 0.70, 1.50, 0.75))
    rows = []
    for session in range(4):
        for component, center in enumerate(centers):
            for index in range(30):
                angle = 2.0 * math.pi * (index + 0.17 * session) / 30
                token = f"session-{session}:component-{component}:{index}"
                rows.append({
                    "context_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                    "session_id": f"session-{session}",
                    "context": {
                        "mass_ratio": center[0] + 0.025 * math.cos(angle),
                        "friction_coefficient": center[1] + 0.020 * math.sin(angle),
                        "geometry_ratio": center[2] + 0.025 * math.sin(angle),
                        "actuator_load_ratio": center[3] + 0.020 * math.cos(angle),
                    },
                })
    return rows


def candidate_rows(centers=((2.40, 1.20, 2.30, 1.30), (2.40, 1.20, 2.30, 1.30)), invalid_physics=False):
    rows = []
    for session, center in enumerate(centers):
        artifact = hashlib.sha256(f"novel-session-artifact-{session}".encode()).hexdigest()
        for index in range(60):
            angle = 2.0 * math.pi * (index + 0.11 * session) / 60
            token = f"novel-session-{session}:{index}:{center}"
            rows.append({
                "context_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                "session_id": f"novel-session-{session}",
                "session_artifact_sha256": artifact,
                "context": {
                    "mass_ratio": center[0] + 0.020 * math.cos(angle),
                    "friction_coefficient": center[1] + 0.015 * math.sin(angle),
                    "geometry_ratio": center[2] + 0.020 * math.sin(angle),
                    "actuator_load_ratio": center[3] + 0.015 * math.cos(angle),
                },
                "momentum_residual_sigma": 2.0 if invalid_physics and session == 1 else 0.25,
                "integration_residual_sigma": 0.30,
                "energy_residual_sigma": 0.35,
                "causal_direction_retained": True,
                "candidate_selected_action": False,
                "command_executed": False,
            })
    return rows


def review(reference, known, candidate, reviewer):
    return adjudicate_novelty(
        reference, known, hashlib.sha256(canonical(known)).hexdigest(),
        candidate, hashlib.sha256(canonical(candidate)).hexdigest(), reviewer,
    )


def main():
    reference = json.loads((ROOT / "data" / "round-194-topology-stability-selection.json").read_text())
    known = known_rows()
    reviewer = {"entity_id": "team-novelty", "role": "independent_physical_novelty_reviewer"}
    novel_rows = candidate_rows()
    novel = review(reference, known, novel_rows, reviewer)
    known_candidate = candidate_rows(centers=((0.75, 0.30, 0.80, 0.30), (0.75, 0.30, 0.80, 0.30)))
    known_report = review(reference, known, known_candidate, reviewer)
    unreproduced = candidate_rows(centers=((2.40, 1.20, 2.30, 1.30), (3.40, 1.70, 3.30, 1.80)))
    unreproduced_report = review(reference, known, unreproduced, reviewer)
    invalid_report = review(reference, known, candidate_rows(invalid_physics=True), reviewer)

    gates = []
    gates.append(("two_independent_novelty_sessions", len(novel["sessions"]) == 2 and len(set(novel["session_artifact_sha256"].values())) == 2))
    gates.append(("reproducible_dense_novel_geometry", novel["internal_density_pass"] and novel["cross_session_reproducibility_pass"] and novel["separated_from_known_support"]))
    gates.append(("physical_contract_required", novel["physics_contract_pass"] and invalid_report["status"] == "corruption_or_unreproduced_anomaly" and not invalid_report["physics_contract_pass"]))
    gates.append(("legitimate_regime_becomes_review_candidate", novel["status"] == "novel_regime_candidate" and novel["requires_independent_review"]))
    gates.append(("known_support_not_mislabeled_novel", known_report["status"] == "known_support" and not known_report["separated_from_known_support"]))
    gates.append(("unreproduced_anomaly_not_novel", unreproduced_report["status"] == "corruption_or_unreproduced_anomaly" and not unreproduced_report["cross_session_reproducibility_pass"]))
    single = novel_rows[:60]
    same_artifact = copy.deepcopy(novel_rows)
    shared = same_artifact[0]["session_artifact_sha256"]
    for row in same_artifact:
        row["session_artifact_sha256"] = shared
    acting = copy.deepcopy(novel_rows)
    acting[0]["command_executed"] = True
    attacks = [
        reject(lambda: review(reference, known, single, reviewer)),
        reject(lambda: review(reference, known, same_artifact, reviewer)),
        reject(lambda: review(reference, known, acting, reviewer)),
        reject(lambda: adjudicate_novelty(reference, known, hashlib.sha256(b"wrong").hexdigest(), novel_rows, hashlib.sha256(canonical(novel_rows)).hexdigest(), reviewer)),
    ]
    gates.append(("single_session_provenance_execution_and_binding_refused", all(attacks)))
    gates.append(("content_deterministic_adjudication", novel == review(reference, known, novel_rows, reviewer)))
    gates.append(("novelty_does_not_auto_expand_support", not novel["support_expanded"] and reject(lambda: expand_support(novel))))
    gates.append(("novelty_grants_no_physical_authority", not novel["authority"]["runtime_active"] and not novel["authority"]["simulation_eligible"] and not novel["authority"]["hardware_approved"]))

    evidence = {
        "round": 198,
        "title": "Reproducible physical novelty",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "candidate_sessions": len(novel["sessions"]),
            "candidate_records": len(novel_rows),
            "legitimate_novelty_status": novel["status"],
            "known_regime_status": known_report["status"],
            "unreproduced_status": unreproduced_report["status"],
            "invalid_physics_status": invalid_report["status"],
            "support_expanded": False,
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Analytical separation of reproducible physics-consistent novelty, known support, and unreproduced or physics-invalid anomalies without automatic expansion.",
            "not_demonstrated": "Externally signed independence, exhaustive physics laws, correct real-world novelty, safe support integration, activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-198-known-source-contexts.json").write_bytes(canonical(known))
    (ROOT / "data" / "round-198-novelty-candidate-contexts.json").write_bytes(canonical(novel_rows))
    (ROOT / "data" / "round-198-physical-novelty-report.json").write_bytes(canonical(novel))
    (ROOT / "data" / "round-198-reproducible-physical-novelty.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
