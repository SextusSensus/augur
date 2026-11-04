from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.nonlocal_tetrahedral_chain_contract import canonical
from src.unified_nonlocal_self_contact_provider import UnifiedNonlocalSelfContactError, compile_unified_nonlocal_self_contact


def main() -> int:
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    request_path = ROOT / "examples/round647_nonlocal_self_contact/unified-self-contact-transition-request.json"
    evidence_root = ROOT / "data"
    request = json.loads(request_path.read_text(encoding="utf-8"))

    def rejected(path: Path = request_path, root: Path = evidence_root) -> bool:
        try:
            compile_unified_nonlocal_self_contact(path, root)
        except (UnifiedNonlocalSelfContactError, OSError, ValueError):
            return True
        return False

    receipt = compile_unified_nonlocal_self_contact(request_path, evidence_root)
    check("gate8_evidence_lineage_bound", receipt["evidence_identities"][-1] == "2c7ca38773b16705b1bd3723bfd3b00231fbb8ffd23abc86594150add92b7e86")
    check("builtin_provider_contract_bound", receipt["provider"] == {"provider_id":"builtin.round647.nonlocal_self_contact","interface":"worldmodel.nonvisual-physical-transition-provider.v1","mode":"analytical_repository_fixture"} and bool(receipt["provider_receipt"]["provider_receipt_id"]))
    check("single_structured_transition_operation", receipt["operation"] == "predict_nonlocal_self_contact_transition" and receipt["time_step_s"] == 1e-4)
    check("all_eight_gate_evidence_identities_bound", len(receipt["evidence_identities"]) == 8 and len(set(receipt["evidence_identities"])) == 8)
    check("unified_output_contract_emitted", receipt["schema"] == "worldmodel.unified-nonvisual-self-contact-transition.v1" and receipt["status"] == "unified_nonlocal_self_contact_transition_verified")
    state = receipt["next_state"]
    check("structured_next_state_and_time_emitted", state["time"] == {"tick":1,"seconds":1e-4} and set(state["position_m"]) == set(receipt["node_ids"]) == set(state["velocity_m_s"]))
    collision = receipt["collision_certificate"]
    check("earliest_collision_certificate_propagated", collision["pair"]["pair_id"] == "n0-terminal-face" and collision["no_earlier_contact_certificate"] and collision["time_of_impact_bracket_width_s"] < 3e-14)
    contact = receipt["contact_certificate"]
    check("coupled_contact_certificate_propagated", contact["regime"] == "sliding" and contact["frictional_work_j"] < 0 and contact["mechanical_energy_change_j"] < 0 and contact["minimum_next_element_volume_m3"] > .02 and abs(contact["next_contact_gap_m"]) < 1e-14)
    convergence = receipt["convergence_certificate"]
    check("convergence_conservation_certificate_propagated", convergence["refinement_run_count"] == 4 and convergence["minimum_observed_velocity_convergence_order"] >= .999 and convergence["all_complementarity_verified"] and convergence["all_energy_dissipation_verified"] and convergence["all_momentum_conservation_verified"])
    uncertainty = receipt["uncertainty_certificate"]
    check("uncertainty_extrema_certificate_propagated", uncertainty["event_time_interval_s"][0] < collision["time_of_impact_s"] < uncertainty["event_time_interval_s"][1] and uncertainty["friction_coefficients"] == [.18,.22] and uncertainty["all_uncertainty_extrema_verified"])
    check("structured_nonvisual_modalities_only", all(receipt[key] == 0 for key in ("image_inputs_processed","image_outputs_generated","video_inputs_processed","video_outputs_generated")))
    check("zero_code_callbacks_and_network", receipt["user_code_files_executed"] == receipt["callbacks_executed"] == receipt["network_requests_performed"] == 0)
    check("nonexecuting_authority_preserved", receipt["repository_fixture_only"] and receipt["simulation_step_computed"] and not receipt["physical_dynamics_executed"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["deployment_approved"] and not receipt["physical_execution_authorized"])
    check("deterministic_provider_receipt", compile_unified_nonlocal_self_contact(request_path, evidence_root)["unified_self_contact_transition_receipt_id"] == receipt["unified_self_contact_transition_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm647-g9-") as temporary:
        root = Path(temporary)
        output = root / "deep/output.json"
        done = subprocess.run([sys.executable, str(ROOT / "run_unified_nonlocal_self_contact.py"), "--request", str(request_path), "--evidence-root", str(evidence_root), "--output", str(output)], cwd=root, capture_output=True, text=True)
        check("single_cli_relocation_verified", done.returncode == 0 and json.loads(output.read_text(encoding="utf-8"))["unified_self_contact_transition_receipt_id"] == receipt["unified_self_contact_transition_receipt_id"])

        request_root = root / "request"
        request_root.mkdir()
        for filename in request["inputs"].values():
            shutil.copyfile(request_path.parent / filename, request_root / filename)

        def write(value: dict[str, object]) -> Path:
            path = request_root / "request.json"
            path.write_bytes(canonical(value))
            return path

        traversal = copy.deepcopy(request)
        traversal["inputs"]["mesh"] = "../nonlocal-tetrahedral-chain.json"
        provider = copy.deepcopy(request)
        provider["provider"]["provider_id"] = "untrusted.provider"
        user_code = copy.deepcopy(request)
        user_code["user_code_files"] = ["custom.py"]
        authority = copy.deepcopy(request)
        authority["authority"]["physical_execution_authorized"] = True
        evidence_copy = root / "evidence"
        evidence_copy.mkdir()
        for item in request["required_evidence"]:
            shutil.copyfile(evidence_root / item["file"], evidence_copy / item["file"])
        gate8_path = evidence_copy / request["required_evidence"][-1]["file"]
        gate8 = json.loads(gate8_path.read_text(encoding="utf-8"))
        gate8["evidence_identity"] = "0" * 64
        gate8_path.write_bytes(canonical(gate8))
        check("traversal_provider_user_code_authority_and_evidence_attacks_rejected", rejected(write(traversal)) and rejected(write(provider)) and rejected(write(user_code)) and rejected(write(authority)) and rejected(write(request), evidence_copy))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema":"worldmodel.round647.unified-nonlocal-self-contact-provider-evidence.v1",
        "round":647,"gate":9,"status":"pass" if passed == 16 else "fail",
        "checks":checks,"checks_passed":passed,"checks_total":16,
        "unified_self_contact_transition_receipt_id":receipt["unified_self_contact_transition_receipt_id"],
        "provider_receipt_id":receipt["provider_receipt"]["provider_receipt_id"],
        "gate8_evidence_identity":receipt["evidence_identities"][-1],
        "evidence_files_verified":8,"node_count":len(receipt["node_ids"]),
        "user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,
        "visual_inputs_processed":0,"visual_outputs_generated":0,
        "repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,
        "training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-647-unified-nonlocal-self-contact-provider-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
