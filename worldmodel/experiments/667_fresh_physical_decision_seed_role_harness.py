from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_physical_decision_seed_roles import FreshPhysicalDecisionSeedRoleError,commit_fresh_physical_decision_seed_roles
from src.variable_scene_reasoning_contract import canonical
GATE1=ROOT/"data/round-667-fresh-physical-decision-campaign-evidence.json";CAMPAIGN=ROOT/"data/round-667-fresh-physical-decision-campaign.json";POLICY=ROOT/"specs/round667_gate2_seed_role_commitment_policy.json";OUTPUT=ROOT/"data/round-667-fresh-physical-decision-seed-role-commitment.json";POLICY_SHA="b9188d366b43862235dbbe53de5a944b51f19e60726d169e340e2adfe9954a34";RECEIPT="5fd0f5beb9f3539c733da6a73c79aacc9995435dc2c7f3914987f014944a231a"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build(policy=POLICY):return commit_fresh_physical_decision_seed_roles(GATE1,CAMPAIGN,policy)
def refused(fn):
 try:fn();return False
 except (FreshPhysicalDecisionSeedRoleError,ValueError,OSError,KeyError):return True
def main():
 inputs=(GATE1,CAMPAIGN,POLICY,OUTPUT);before={str(p):sha(p) for p in inputs};r=build();checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate1_campaign_evidence_is_exact",r["gate1_evidence_identity"]=="5eb31e8f26b6191680b1cef8a94f1d653211981f5b0a08746dab2dd4a7bbd38f")
 check("frozen_seed_role_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("seed_role_receipt_is_exact",r["seed_role_commitment_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("seed_role_commitment_receipt_id");check("complete_commitment_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("namespace_is_exactly_400_seeds",r["seed_namespace"]=={"first":667000,"last":667399,"count":400})
 check("namespace_identity_is_exact",r["seed_namespace_sha256"]=="0b0e599d4a1b4e2d68233f9a2f431f68340f1dbe9c428a74b0662278dc64159b")
 check("train_range_is_exact",r["roles"]["train"]["first"]==667000 and r["roles"]["train"]["last"]==667191 and not r["roles"]["train"]["protected"])
 check("calibration_range_is_exact",r["roles"]["calibration"]["first"]==667192 and r["roles"]["calibration"]["last"]==667239 and r["roles"]["calibration"]["protected"])
 check("prediction_heldout_range_is_exact",r["roles"]["prediction_heldout"]["first"]==667240 and r["roles"]["prediction_heldout"]["last"]==667303 and r["roles"]["prediction_heldout"]["protected"])
 check("decision_heldout_range_is_exact",r["roles"]["decision_heldout"]["first"]==667304 and r["roles"]["decision_heldout"]["last"]==667367 and r["roles"]["decision_heldout"]["protected"])
 check("stress_range_is_exact",r["roles"]["stress"]["first"]==667368 and r["roles"]["stress"]["last"]==667399 and r["roles"]["stress"]["protected"])
 check("all_role_id_hashes_are_unique",len({v["seed_ids_sha256"] for v in r["roles"].values()})==5)
 check("partition_is_unique_complete_and_immutable",r["all_seeds_unique"] and r["all_seeds_covered_exactly_once"] and r["role_changes_after_collection_forbidden"])
 check("no_simulator_calls_or_data_collection_occurred",not r["simulator_calls_performed"] and not r["data_collected"])
 check("targets_training_and_authority_remain_closed",not r["protected_targets_materialized"] and not r["protected_targets_opened"] and not r["training_executed"] and not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g2-") as temp:
  root=Path(temp);out=root/"roles.json";run=subprocess.run([sys.executable,str(ROOT/"commit_fresh_physical_decision_seed_roles.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mut=root/"policy.json";v=json.loads(POLICY.read_text());v["roles"]["train"]["last"]=667190;mut.write_bytes(canonical(v));check("cli_is_deterministic_inputs_immutable_and_partition_mutation_refused",run.returncode==0 and out.read_bytes()==OUTPUT.read_bytes() and before=={str(p):sha(p) for p in inputs} and refused(lambda:build(mut)))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.fresh-physical-decision-seed-role-evidence.v1","round":667,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"seed_role_commitment_receipt_id":RECEIPT,"simulator_calls_performed":False,"data_collected":False,"protected_targets_opened":False,"training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-fresh-physical-decision-seed-role-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
