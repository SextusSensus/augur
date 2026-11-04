from __future__ import annotations

import hashlib
import json
from pathlib import Path

from src.round679_core_state import classify


ROOT = Path(__file__).resolve().parent
PROGRESS = ROOT / "data/round679-progress.json"
SCOPE = ROOT / "specs/round679_simulation_decision_core.json"
MACHINE = ROOT / "specs/round679_core_state_machine.json"
OUT = ROOT / "build-round679-core-simulation/core-operator-state.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_id(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main() -> None:
    progress = json.loads(PROGRESS.read_text(encoding="utf-8"))
    preflight = progress.get("g4_implementation_preflight", {})
    state = {
        "schema": "worldmodel.round679.core-state-input.v1",
        "round": 679,
        "scope_contract_frozen": True,
        "round676_decision_evidence_accepted": progress.get("existing_decision_evidence", {}).get("round676_verdict") == "accepted_12_of_12",
        "closed_loop_runner_preflight_passed": preflight.get("audit_checks_passed") == preflight.get("audit_checks_total") and preflight.get("audit_checks_total", 0) >= 15,
        "decision_quality_preflight_positive": preflight.get("capability_preflight_verdict") == "positive",
        "fresh_closed_loop_episode_count": int(progress.get("fresh_closed_loop_episode_count", 0)),
        "fresh_closed_loop_decision_count": int(progress.get("fresh_closed_loop_decision_count", 0)),
        "g4_acceptance_verified": bool(progress.get("g4_acceptance_verified", False)),
        "four_way_comparison_verified": bool(progress.get("g5_four_way_comparison_verified", False)),
        "reproducible_demo_verified": bool(progress.get("g6_reproducible_demo_verified", False)),
        "hardware_evidence_present": bool(progress.get("hardware_evidence_present", False)),
    }
    commands = {
        "iterate_decision_objective_on_development_roles": "diagnose and repair goal-conditioned scoring on development roles; do not open the fresh 90-episode campaign",
        "run_fresh_closed_loop_campaign": "python run_round679_closed_loop_decision.py --episodes-per-task 30 --steps <frozen-horizon> --output build-round679-core-simulation/fresh-closed-loop.json",
        "verify_g4_acceptance": "python verify_round679_g4_acceptance.py",
        "run_and_verify_four_way_comparison": "follow the frozen Round 678 equal-information comparison using the accepted G4 campaign shell",
        "package_and_verify_demo": "build and audit the one-command trace visualizer and portable model interface",
    }
    classification = classify(state, commands)
    report = {
        "schema": "worldmodel.round679.core-operator-state.v1",
        "round": 679,
        "progress_ledger_sha256": sha256(PROGRESS),
        "scope_contract_sha256": sha256(SCOPE),
        "state_machine_sha256": sha256(MACHINE),
        "state": state,
        **classification,
        "core_progress_percent": progress["core_progress_percent"],
        "claim_boundary": "Read-only evidence routing; no training, protected opening, hardware, or deployment authority.",
    }
    report["report_id"] = canonical_id(report)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
