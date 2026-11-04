from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.multibody_continuous_event_order import MultibodyContinuousEventError, compile_multibody_continuous_event_order
from src.nonlocal_tetrahedral_chain_contract import canonical


def main() -> int:
    checks: list[dict[str, object]] = []
    def check(name: str, value: object) -> None: checks.append({"name":name,"passed":bool(value)})

    paths = {
        "gate2":ROOT/"data/round-649-multibody-contact-candidate-witness-evidence.json",
        "gate1":ROOT/"data/round-649-multibody-contact-graph-scene-contract-evidence.json",
        "predecessor":ROOT/"data/round-648-packaging-regression-seal-evidence.json",
        "mesh":ROOT/"examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json",
        "scene":ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json",
        "candidate_query":ROOT/"examples/round649_multibody_contact_graph/contact-candidate-query.json",
        "event_query":ROOT/"examples/round649_multibody_contact_graph/continuous-event-order-query.json",
    }
    query = json.loads(paths["event_query"].read_text(encoding="utf-8"))

    def compile_value(query_value=query, gate2_value=paths["gate2"], scene_value=paths["scene"]):
        with tempfile.TemporaryDirectory(prefix="wm649-g3-value-") as temporary:
            query_path=Path(temporary)/"query.json";query_path.write_bytes(canonical(query_value))
            return compile_multibody_continuous_event_order(gate2_value,paths["gate1"],paths["predecessor"],paths["mesh"],scene_value,paths["candidate_query"],query_path)
    def rejected(query_value=query, gate2_value=paths["gate2"], scene_value=paths["scene"]):
        try: compile_value(query_value,gate2_value,scene_value)
        except (MultibodyContinuousEventError,OSError,ValueError): return True
        return False

    receipt=compile_multibody_continuous_event_order(paths["gate2"],paths["gate1"],paths["predecessor"],paths["mesh"],paths["scene"],paths["candidate_query"],paths["event_query"])
    certs=receipt["event_certificates"];interbody=certs["interbody:sphere--chain-face"];environment=certs["environment:sphere--moving-ceiling"];tie=receipt["tie_control"]
    check("gate2_identity_and_receipt_bound",receipt["gate_2_evidence_identity"]=="b4c4256d89d0e574d1a73dfef22b4d031cafcaf115d417f1bef871d925f7133d" and receipt["candidate_witness_receipt_id"]=="a848c88776949a0ffcd986b2a0034993954acdab871c47c6e949c72725d08f1f")
    check("continuous_event_contract_verified",receipt["schema"]=="worldmodel.multibody-continuous-event-order-certificate.v1" and receipt["status"]=="continuous_event_order_and_tie_policy_verified")
    check("interbody_event_time_exact",abs(interbody["event_time_s"]-.008)<1e-15)
    check("environment_event_inside_horizon",0<environment["event_time_s"]<.01)
    check("both_brackets_sign_change",interbody["gap_before_m"]>=0>=interbody["gap_after_m"] and environment["gap_before_m"]>=0>=environment["gap_after_m"])
    check("both_brackets_within_frozen_width",max(interbody["bracket_width_s"],environment["bracket_width_s"])<=2e-12*(1+1e-12))
    check("no_earlier_roots_certified",interbody["no_earlier_root"] and environment["no_earlier_root"])
    check("contact_features_persist",interbody["feature_persistent"] and environment["feature_persistent"])
    check("strict_environment_first_order",receipt["resolved_event_order"]==["environment:sphere--moving-ceiling","interbody:sphere--chain-face"] and receipt["strict_event_time_separation_s"]>=.002)
    check("tie_control_exact_time",tie["absolute_time_delta_s"]<=1e-15 and abs(tie["target_event_time_s"]-.008)<1e-15)
    check("reversed_tie_input_resolved_lexicographically",tie["reversed_input_order"]==["interbody:sphere--chain-face","environment:sphere--moving-ceiling"] and tie["resolved_order"]==receipt["resolved_event_order"])
    check("event_only_nonexecuting_boundary",not any(receipt[name] for name in ("collision_response_computed","simulation_step_computed","physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
    check("deterministic_receipt",compile_multibody_continuous_event_order(paths["gate2"],paths["gate1"],paths["predecessor"],paths["mesh"],paths["scene"],paths["candidate_query"],paths["event_query"])["continuous_event_order_receipt_id"]==receipt["continuous_event_order_receipt_id"])
    with tempfile.TemporaryDirectory(prefix="wm649-g3-") as temporary:
        root=Path(temporary);output=root/"deep/output.json"
        command=[sys.executable,str(ROOT/"build_multibody_continuous_event_order.py")]
        for name,path in paths.items(): command.extend(["--"+name.replace("_","-"),str(path)])
        command.extend(["--output",str(output)])
        run=subprocess.run(command,cwd=root,capture_output=True,text=True)
        check("cli_relocation_verified",run.returncode==0 and json.loads(output.read_text(encoding="utf-8"))["continuous_event_order_receipt_id"]==receipt["continuous_event_order_receipt_id"])
        order=copy.deepcopy(query);order["expected_event_order"].reverse()
        margin=copy.deepcopy(query);margin["minimum_strict_event_separation_s"]=.009
        authority=copy.deepcopy(query);authority["authority"]["physical_execution_authorized"]=True
        check("order_margin_and_authority_attacks_rejected",rejected(order) and rejected(margin) and rejected(authority))
        gate2_json=json.loads(paths["gate2"].read_text(encoding="utf-8"));gate2_json["evidence_identity"]="0"*64;bad_gate2=root/"gate2.json";bad_gate2.write_bytes(canonical(gate2_json))
        bad_scene_json=json.loads(paths["scene"].read_text(encoding="utf-8"));bad_scene_json["environment"]["end_offset_m"]=-1.0;bad_scene=root/"scene.json";bad_scene.write_bytes(canonical(bad_scene_json))
        tolerance=copy.deepcopy(query);tolerance["event_time_tie_tolerance_s"]=-1e-12
        check("lineage_crossing_and_tolerance_attacks_rejected",rejected(gate2_value=bad_gate2) and rejected(scene_value=bad_scene) and rejected(tolerance))
    passed=sum(bool(item["passed"]) for item in checks)
    evidence={"schema":"worldmodel.round649.multibody-continuous-event-order-evidence.v1","round":649,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"continuous_event_order_receipt_id":receipt["continuous_event_order_receipt_id"],"gate_2_evidence_identity":receipt["gate_2_evidence_identity"],"environment_event_time_s":environment["event_time_s"],"interbody_event_time_s":interbody["event_time_s"],"strict_event_time_separation_s":receipt["strict_event_time_separation_s"],"maximum_event_bracket_width_s":max(interbody["bracket_width_s"],environment["bracket_width_s"]),"tie_control_absolute_time_delta_s":tie["absolute_time_delta_s"],"repository_fixture_only":True,"collision_response_computed":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-649-multibody-continuous-event-order-evidence.json").write_bytes(canonical(evidence))
    if passed!=16: raise AssertionError(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())
