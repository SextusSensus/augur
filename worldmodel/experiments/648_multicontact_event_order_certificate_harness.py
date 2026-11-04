from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.multicontact_event_order_certificate import MulticontactEventOrderError, compile_multicontact_event_order
from src.nonlocal_tetrahedral_chain_contract import canonical


def main() -> int:
    checks: list[dict[str,object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name":name,"passed":bool(value)})

    data = ROOT / "data"
    base = ROOT / "examples/round648_coupled_multicontact"
    gate1 = data / "round-648-coupled-multicontact-scenario-contract-evidence.json"
    predecessor = data / "round-647-packaging-regression-seal-evidence.json"
    mesh = ROOT / "examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json"
    scenario = base / "two-contact-scenario.json"
    query_path = base / "event-order-certificate-query.json"
    query = json.loads(query_path.read_text(encoding="utf-8"))

    def compile_value(value=query, evidence=gate1):
        with tempfile.TemporaryDirectory(prefix="wm648-g2-value-") as temporary:
            path = Path(temporary) / "query.json"
            path.write_bytes(canonical(value))
            return compile_multicontact_event_order(evidence,predecessor,mesh,scenario,path)

    def rejected(value=query,evidence=gate1) -> bool:
        try:
            compile_value(value,evidence)
        except (MulticontactEventOrderError,OSError,ValueError):
            return True
        return False

    receipt = compile_multicontact_event_order(gate1,predecessor,mesh,scenario,query_path)
    events = {event["contact_id"]:event for event in receipt["events"]}
    environment_id = "environment:n3--moving-plane"
    self_id = "self:n0--n4-n5-n6"
    tie = receipt["tie_probe"]
    check("gate1_lineage_and_scenario_replay_bound", receipt["gate1_evidence_identity"] == "051557b114229b50339de806063d720ab2e141a0c03c32295f361b0c88f00c62")
    check("event_order_certificate_contract_verified", receipt["schema"] == "worldmodel.multicontact-event-order-certificate.v1" and receipt["status"] == "earliest_events_order_and_tie_verified")
    check("both_contact_events_computed", set(events) == {environment_id,self_id})
    check("environment_event_time_certified", abs(events[environment_id]["time_s"]-1/120) < 1e-15)
    check("self_contact_event_time_certified", abs(events[self_id]["time_s"]-.0090272059936781) < 1e-15)
    check("strict_event_order_certified", receipt["certified_event_order"] == [environment_id,self_id])
    check("strict_order_separation_exceeds_margin", receipt["strict_event_time_separation_s"] > .0005)
    check("sign_changing_brackets_within_bound", receipt["maximum_event_bracket_width_s"] < 3e-14 and all(event["lower_gap_m"] > 0 > event["upper_gap_m"] for event in events.values()))
    check("no_earlier_event_certificates_verified", receipt["all_no_earlier_event_certificates_verified"] and all(event["no_earlier_event_certificate"] for event in events.values()))
    check("counterfactual_exact_tie_constructed", tie["absolute_time_delta_s"] == 0 and tie["event_times_s"][environment_id] == tie["event_times_s"][self_id])
    check("tie_probe_reverses_input_order", tie["input_order"] == [self_id,environment_id])
    check("lexicographic_tie_resolution_verified", tie["resolved_order"] == [environment_id,self_id] and tie["policy"] == "contact_id_lexicographic_within_time_tolerance")
    check("event_only_nonexecuting_boundary", receipt["event_times_computed"] and not receipt["collision_response_computed"] and not receipt["simulation_step_computed"] and not receipt["physical_dynamics_executed"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["deployment_approved"] and not receipt["physical_execution_authorized"])
    check("deterministic_receipt", compile_multicontact_event_order(gate1,predecessor,mesh,scenario,query_path)["event_order_receipt_id"] == receipt["event_order_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm648-g2-") as temporary:
        root = Path(temporary)
        output = root / "deep/output.json"
        run = subprocess.run([sys.executable,str(ROOT / "build_multicontact_event_order_certificate.py"),"--gate1",str(gate1),"--predecessor",str(predecessor),"--mesh",str(mesh),"--scenario",str(scenario),"--query",str(query_path),"--output",str(output)],cwd=root,capture_output=True,text=True)
        check("cli_relocation_verified", run.returncode == 0 and json.loads(output.read_text(encoding="utf-8"))["event_order_receipt_id"] == receipt["event_order_receipt_id"])
        attacks = []
        for key,value in (("maximum_bracket_width_s",1e-6),("minimum_strict_order_separation_s",0.),("event_time_tie_tolerance_s",1e-6),("required_event_order",[self_id,environment_id]),("tie_probe_input_order",[environment_id,self_id]),("tie_policy","input_order")):
            attacked = copy.deepcopy(query)
            attacked[key] = value
            attacks.append(attacked)
        authority = copy.deepcopy(query)
        authority["authority"]["physical_execution_authorized"] = True
        attacks.append(authority)
        gate1_value = json.loads(gate1.read_text(encoding="utf-8"))
        gate1_value["evidence_identity"] = "0"*64
        attacked_gate1 = root / "gate1.json"
        attacked_gate1.write_bytes(canonical(gate1_value))
        check("threshold_margin_tolerance_order_tie_authority_and_lineage_attacks_rejected", all(rejected(value) for value in attacks) and rejected(evidence=attacked_gate1))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema":"worldmodel.round648.multicontact-event-order-certificate-evidence.v1","round":648,"gate":2,"status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,
        "event_order_receipt_id":receipt["event_order_receipt_id"],"gate1_evidence_identity":receipt["gate1_evidence_identity"],"certified_event_order":receipt["certified_event_order"],"environment_event_time_s":events[environment_id]["time_s"],"self_contact_event_time_s":events[self_id]["time_s"],"strict_event_time_separation_s":receipt["strict_event_time_separation_s"],"maximum_event_bracket_width_s":receipt["maximum_event_bracket_width_s"],"tie_probe_absolute_time_delta_s":tie["absolute_time_delta_s"],"tie_probe_resolved_order":tie["resolved_order"],
        "repository_fixture_only":True,"event_times_computed":True,"collision_response_computed":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (data / "round-648-multicontact-event-order-certificate-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
