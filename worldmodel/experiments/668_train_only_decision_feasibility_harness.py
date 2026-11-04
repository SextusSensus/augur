from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE1=ROOT/"data/round-668-feasible-robust-decision-campaign-evidence.json";RESULT=ROOT/"data/round-668-train-only-decision-feasibility.json";ARTIFACT=ROOT/"data/round-668-train-only-decision-feasibility.npz"
GATE1_ID="a844124d579509ee28376be2dbbf856edad50494655ee9f4bdd2a8a1d50cd43c";RECEIPT="b2a81edccadad9ca93077eb5a9106e2a67bc10728b57f4ab34b2bc979969f6fe";ARTIFACT_SHA="c2be6a935f6f33af96f0263c5f6e366c016c41bfb5f624b2771a2a48dfe260cc"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def main():
 gate1=json.loads(GATE1.read_text());result=json.loads(RESULT.read_text());before={str(p):sha(p) for p in (RESULT,ARTIFACT)};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate1_is_exact",gate1["evidence_identity"]==GATE1_ID and valid(gate1))
 check("result_receipt_is_exact",result["feasibility_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("feasibility_receipt_id");check("complete_result_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("artifact_is_exact",result["artifact"]["sha256"]==sha(ARTIFACT)==ARTIFACT_SHA)
 check("development_population_is_exact",result["role"]=="development_training_only" and result["scene_count"]==64)
 check("candidate_population_is_exact",result["candidate_count"]==16 and result["horizons"]==[20,40,80])
 check("twenty_step_horizon_is_correctly_rejected",result["metrics_by_horizon"]["20"]["oracle_success_rate"]==0 and result["metrics_by_horizon"]["20"]["mixed_success_failure_scene_fraction"]==0)
 check("forty_step_horizon_is_correctly_rejected",result["metrics_by_horizon"]["40"]["oracle_success_rate"]<.5 and result["metrics_by_horizon"]["40"]["mixed_success_failure_scene_fraction"]<.75)
 m=result["metrics_by_horizon"]["80"]
 check("eighty_step_oracle_success_qualifies",m["oracle_success_rate"]>=.5)
 check("eighty_step_candidate_diversity_qualifies",m["mixed_success_failure_scene_fraction"]>=.75)
 check("eighty_step_outcome_spread_qualifies",m["median_best_worst_goal_distance_gap_m"]>=.08)
 check("eighty_step_random_regret_qualifies",m["median_oracle_random_regret_m"]>=.03)
 check("only_eighty_step_horizon_qualifies",result["qualified_horizons"]==[80] and result["feasibility_passed"])
 with np.load(ARTIFACT,allow_pickle=False) as data:check("artifact_shapes_are_exact",data["candidate_action_sequences"].shape==(64,16,80,3) and data["goal_distance_by_horizon"].shape==(64,16,3))
 check("protected_data_and_authority_remain_absent",not any(result[name] for name in ("protected_roles_assigned","protected_targets_materialized","training_performed","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm668-g2-") as directory:
  root=Path(directory);artifact=root/ARTIFACT.name;output=root/RESULT.name;run=subprocess.run([sys.executable,str(ROOT/"analyze_train_only_decision_feasibility.py"),"--scenes","64","--seed-start","668000","--artifact",str(artifact),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=420);check("full_feasibility_replay_is_byte_identical_and_source_immutable",run.returncode==0 and artifact.read_bytes()==ARTIFACT.read_bytes() and output.read_bytes()==RESULT.read_bytes() and before=={str(p):sha(p) for p in (RESULT,ARTIFACT)})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round668.train-only-decision-feasibility-evidence.v1","round":668,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate1_evidence_identity":GATE1_ID,"feasibility_receipt_id":RECEIPT,"qualified_horizon_steps":80,"development_scene_count":64,"candidate_count":16,"simulator_trajectory_count":1024,"protected_roles_assigned":False,"protected_targets_materialized":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-train-only-decision-feasibility-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
