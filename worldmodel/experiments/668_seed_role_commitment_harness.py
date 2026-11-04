from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_seed_roles import FeasibleRobustDecisionSeedRoleError,commit
from src.variable_scene_reasoning_contract import canonical
GATE2=ROOT/"data/round-668-train-only-decision-feasibility-evidence.json";POLICY=ROOT/"specs/round668_gate3_seed_role_commitment.json";OUTPUT=ROOT/"data/round-668-seed-role-commitment.json";GATE2_ID="017457471738f77d2904a7bde9fc67ffd405625829df060a98af1cda0d3d4dc9"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def refused(fn):
 try:fn();return False
 except (FeasibleRobustDecisionSeedRoleError,ValueError,KeyError):return True
def main():
 result=commit(GATE2,POLICY);before={str(p):sha(p) for p in (GATE2,POLICY,OUTPUT)};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate2_lineage_is_exact",result["gate2_evidence_identity"]==GATE2_ID)
 body=dict(result);receipt=body.pop("seed_role_commitment_id");check("commitment_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("campaign_namespace_has_576_seeds",result["campaign_namespace"]=={"first":668100,"last":668675,"count":576})
 check("campaign_namespace_identity_is_exact",result["campaign_namespace_sha256"]=="1057ee11e4f77c22d7022a91b77858558c5f680d8cec87a40b7f896614bd9ae0")
 check("development_feasibility_seeds_are_excluded",result["development_seeds_excluded"] and result["development_feasibility_seeds"]=={"first":668000,"last":668063,"count":64,"excluded_from_campaign":True})
 expected={"train":(668100,668355,256,False),"calibration":(668356,668419,64,True),"prediction_heldout":(668420,668515,96,True),"decision_heldout":(668516,668611,96,True),"stress":(668612,668675,64,True)}
 for name,(first,last,count,protected) in expected.items():check(f"{name}_range_is_exact",(result["roles"][name]["first"],result["roles"][name]["last"],result["roles"][name]["count"],result["roles"][name]["protected"])==(first,last,count,protected))
 check("all_role_hashes_are_distinct",len({row["seed_ids_sha256"] for row in result["roles"].values()})==5)
 check("partition_is_unique_complete_and_immutable",result["all_campaign_seeds_unique"] and result["all_campaign_seeds_covered_once"] and result["role_changes_forbidden"])
 check("no_campaign_simulator_or_collection_occurred",not result["campaign_simulator_calls_performed"] and not result["campaign_data_collected"])
 check("protected_targets_remain_absent_and_closed",not result["protected_targets_materialized"] and not result["protected_targets_opened"])
 check("training_and_all_authority_remain_absent",not any(result[n] for n in ("training_performed","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 mutated=json.loads(POLICY.read_text());mutated["roles"]["train"]["last"]-=1
 with tempfile.TemporaryDirectory(prefix="wm668-g3-") as directory:
  root=Path(directory);bad=root/"bad.json";bad.write_bytes(canonical(mutated));out=root/OUTPUT.name;run=subprocess.run([sys.executable,str(ROOT/"commit_feasible_robust_decision_seed_roles.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);check("cli_is_byte_identical_inputs_immutable_and_mutation_refused",run.returncode==0 and out.read_bytes()==OUTPUT.read_bytes() and before=={str(p):sha(p) for p in (GATE2,POLICY,OUTPUT)} and refused(lambda:commit(GATE2,bad)))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round668.seed-role-commitment-evidence.v1","round":668,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"seed_role_commitment_id":receipt,"campaign_simulator_calls_performed":False,"campaign_data_collected":False,"protected_targets_materialized":False,"protected_targets_opened":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-seed-role-commitment-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
