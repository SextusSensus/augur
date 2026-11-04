from __future__ import annotations
import hashlib,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.protected_decision_evaluation import execute
from src.variable_scene_reasoning_contract import canonical
EXPECTED="5a46ea9ea93cc50dd0a8522dd447d30d3f928ef7231d4cc78536475bbccf6ea6"
def main():
    sealed=json.loads((ROOT/"data/round-669-protected-decision-evaluation.json").read_text());checks=[]
    def check(name,value):checks.append({"name":name,"passed":bool(value)})
    with tempfile.TemporaryDirectory(prefix="round669-evaluation-replay-") as directory:
        output=Path(directory)/"evaluation.json"
        replay=execute(ROOT/"data/round-669-protected-decision-evaluation-authorization-evidence.json",ROOT/"specs/round669_gate6_final_ensemble_calibration_and_protected_evaluation_preregistration.json",ROOT/"data/round-669-calibrated-planning-gate.json",ROOT/"data/round-669-protected-decision-oracle.json",ROOT/"data/round-669-protected-decision-inputs.npz",ROOT/"data/round-669-protected-preoutcome-predictions-and-choices.npz",ROOT/"data/round-669-protected-decision-outcomes.npz",output)
        check("evaluation_receipt_is_exact",sealed["protected_decision_evaluation_receipt_id"]==EXPECTED)
        check("replay_result_is_exact",canonical(replay)==canonical(sealed))
        check("replay_file_is_exact",output.read_bytes()==canonical(sealed))
    check("status_is_accepted",sealed["status"]=="accepted")
    check("all_criteria_pass",sealed["criteria_passed"]==sealed["criteria_total"]==12 and all(sealed["acceptance_criteria"].values()))
    check("learned_claim_is_authorized",sealed["learned_claim_authorized"] is True)
    check("claim_is_task_bounded","pinned Panda push task" in sealed["authorized_claim"])
    check("nominal_hybrid_beats_analytic",sealed["role_results"]["nominal_decision_heldout"]["hybrid"]["success_rate"]>sealed["role_results"]["nominal_decision_heldout"]["analytic"]["success_rate"])
    check("latent_hybrid_beats_analytic",sealed["role_results"]["latent_shift_decision_heldout"]["hybrid"]["success_rate"]>sealed["role_results"]["latent_shift_decision_heldout"]["analytic"]["success_rate"])
    check("stress_is_full_fallback",sealed["role_results"]["stress"]["planning_utilization"]["analytic_fallback_fraction"]==1.0)
    check("all_hybrid_constraints_are_zero",all(sealed["role_results"][r]["hybrid"]["constraint_violation_rate"]==0.0 for r in sealed["role_results"]))
    check("six_selectors_exist",all(len(sealed["role_results"][r])==7 for r in sealed["role_results"]))
    check("oracle_regret_is_zero",all(sealed["role_results"][r]["oracle"]["mean_regret_metres"]==0.0 for r in sealed["role_results"]))
    check("authorization_is_bound",sealed["authorization_evidence_identity"]=="baaf4a178e1d00eefa5369c37ba99253313db684122e0608d53a01fd9ebe884c")
    check("oracle_receipt_is_bound",sealed["protected_decision_oracle_receipt_id"]=="f663ca5d329ab8feeb1178c82a70f8e7677decefc6c37c439949d66b2e23dbe4")
    check("no_hardware_authority",not sealed["hardware_dispatch_performed"] and not sealed["deployment_approved"] and not sealed["physical_execution_authorized"])
    passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round669.protected-decision-evaluation-evidence.v1","round":669,"gate":11,"stage":"evaluation_replay","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"protected_decision_evaluation_receipt_id":sealed["protected_decision_evaluation_receipt_id"],"learned_claim_authorized":sealed["learned_claim_authorized"],"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-669-protected-decision-evaluation-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
