from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE4=ROOT/"data/round-669-train-only-value-cross-validation-evidence.json";POLICY=ROOT/"specs/round669_gate5_protected_role_policy.json";COMMITMENT=ROOT/"data/round-669-protected-role-commitment.json";GATE4_ID="46b6619a0bb48dfad288132ed9bc6536effb8183b4cc6ede60ba1e63ff92a8d8";RECEIPT="a060cbd677f3a919666166c0ffa85327a18a6fa2608188ab875a7aa679397a94"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def valid(v):u=dict(v);i=u.pop("evidence_identity",None);return i==hashlib.sha256(canonical(u)).hexdigest()
def main():
 gate4=json.loads(GATE4.read_text());policy=json.loads(POLICY.read_text());result=json.loads(COMMITMENT.read_text());body=dict(result);receipt=body.pop("protected_role_commitment_id");roles=result["roles"];checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate4_qualification_is_exact",gate4["evidence_identity"]==GATE4_ID and valid(gate4) and gate4["train_only_qualified"])
 check("policy_is_bound_before_simulator_calls",result["policy_sha256"]==sha(POLICY) and not result["simulator_calls_performed"])
 check("commitment_is_content_addressed",receipt==RECEIPT==hashlib.sha256(canonical(body)).hexdigest())
 check("exactly_four_roles_are_frozen",set(roles)=={"context_calibration","nominal_decision_heldout","latent_shift_decision_heldout","stress"})
 check("exactly_328_seeds_are_assigned",result["seed_count"]==328 and sum(row["count"] for row in roles.values())==328)
 check("calibration_range_is_exact",roles["context_calibration"]["seed_first"]==669700 and roles["context_calibration"]["seed_last"]==669771 and roles["context_calibration"]["count"]==72)
 check("nominal_range_is_exact",roles["nominal_decision_heldout"]["seed_first"]==669772 and roles["nominal_decision_heldout"]["seed_last"]==669867 and roles["nominal_decision_heldout"]["count"]==96)
 check("latent_shift_range_is_exact",roles["latent_shift_decision_heldout"]["seed_first"]==669868 and roles["latent_shift_decision_heldout"]["seed_last"]==669963 and roles["latent_shift_decision_heldout"]["count"]==96)
 check("stress_range_is_exact",roles["stress"]["seed_first"]==669964 and roles["stress"]["seed_last"]==670027 and roles["stress"]["count"]==64)
 ranges=[set(range(v["seed_first"],v["seed_last"]+1)) for v in roles.values()];check("roles_are_pairwise_disjoint",all(not ranges[i]&ranges[j] for i in range(4) for j in range(i+1,4)))
 check("development_train_namespace_is_excluded",all(not any(669100<=seed<=669491 for seed in values) for values in ranges))
 check("nominal_latent_shift_and_stress_are_distinct",len({roles[name]["physical_distribution"] for name in roles})==4)
 check("all_role_seed_hashes_are_distinct",len({row["seed_sha256"] for row in roles.values()})==4)
 check("all_protected_targets_and_outcomes_are_absent",not any(result[name] for name in ("protected_targets_materialized","protected_outcomes_materialized","calibration_targets_opened","nominal_decision_outcomes_opened","latent_shift_decision_outcomes_opened","stress_outcomes_opened")))
 check("training_and_all_authority_are_absent",not any(result[name] for name in ("training_performed","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 before={str(p):sha(p) for p in (GATE4,POLICY,COMMITMENT)}
 with tempfile.TemporaryDirectory(prefix="wm669-g5-") as d:
  out=Path(d)/COMMITMENT.name;run=subprocess.run([sys.executable,str(ROOT/"commit_round669_protected_roles.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=30);check("full_recommitment_is_byte_identical_and_inputs_immutable",run.returncode==0 and out.read_bytes()==COMMITMENT.read_bytes() and before=={str(p):sha(p) for p in (GATE4,POLICY,COMMITMENT)})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round669.protected-role-commitment-evidence.v1","round":669,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"protected_role_commitment_id":RECEIPT,"seed_count":328,"protected_roles_assigned":True,"protected_targets_materialized":False,"protected_outcomes_materialized":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-669-protected-role-commitment-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
