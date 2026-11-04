from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_evidence_trust_policy import TrustPolicyError,canonical,compile_trust_policy
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 predecessor=ROOT/"data/round-643-packaging-regression-seal-evidence.json";policy=json.loads((ROOT/"examples/round644_external_trust/trust-policy.json").read_text(encoding="utf-8"));policy.update({"policy_id":"round644-external-trust-policy","policy_owner":"worldmodel-trust-policy-owner","issued_at_utc":"2026-08-19T16:00:00Z","expires_at_utc":"2027-08-19T16:00:00Z"});keys=[hashlib.sha256(b"round644-root-a").digest(),hashlib.sha256(b"round644-root-b").digest()];policy["candidate_trust_roots"]=[{"key_id":f"development-root-{index}","owner":owner,"public_key_base64":base64.b64encode(key).decode(),"fingerprint_sha256":hashlib.sha256(key).hexdigest(),"source":"repository_fixture","production_trusted":False} for index,(owner,key) in enumerate(zip(("external-root-owner-a","external-root-owner-b"),keys),1)]
 with tempfile.TemporaryDirectory(prefix="wm644-g1-") as temporary:
  root=Path(temporary);path=root/"policy.json";path.write_bytes(canonical(policy))
  def rejected(value):
   path.write_bytes(canonical(value))
   try:compile_trust_policy(predecessor,path)
   except (TrustPolicyError,OSError,ValueError):return True
   return False
  receipt=compile_trust_policy(predecessor,path)
  check("unanchored_policy_ready",receipt["status"]=="external_trust_policy_ready_unanchored")
  check("round643_seal_bound",receipt["round643_seal_identity"]==policy["round643_seal_identity"])
  check("four_roles_and_separation_frozen",len(receipt["required_roles"])==4 and len(receipt["separation_requirements"])==4)
  check("two_owner_quorum_frozen",receipt["quorum"]["external_root_signatures_required"]==2 and receipt["distinct_candidate_root_owners"]==2)
  check("revocation_fail_closed",receipt["revocation"]["required"] and receipt["revocation"]["fail_closed_when_unavailable"])
  check("fixtures_remain_untrusted",receipt["repository_fixture_only"] and not receipt["production_trust_activated"] and receipt["external_root_signatures_verified"]==0)
  check("zero_evidence_and_physical_authority",not receipt["authentic_external_evidence_accepted"] and not receipt["hardware_dispatch_performed"] and not receipt["physical_execution_authorized"])
  output=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_external_evidence_trust_policy.py"),"--round643-seal",str(predecessor),"--policy",str(path),"--output",str(output)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(output.read_text())["trust_policy_receipt_id"]==receipt["trust_policy_receipt_id"] and compile_trust_policy(predecessor,path)["trust_policy_receipt_id"]==receipt["trust_policy_receipt_id"])
  changed=copy.deepcopy(policy);changed["round643_seal_identity"]="0"*64;check("seal_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(policy);changed["quorum"]["external_root_signatures_required"]=1;check("quorum_reduction_rejected",rejected(changed))
  changed=copy.deepcopy(policy);changed["revocation"]["required"]=False;check("revocation_disable_rejected",rejected(changed))
  changed=copy.deepcopy(policy);changed["trust_boundary"]["repository_self_anchor_permitted"]=True;check("self_anchor_rejected",rejected(changed))
  changed=copy.deepcopy(policy);changed["candidate_trust_roots"][1]["owner"]="external-root-owner-a";check("root_owner_collapse_rejected",rejected(changed))
  changed=copy.deepcopy(policy);changed["candidate_trust_roots"][0]["fingerprint_sha256"]="0"*64;check("fingerprint_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(policy);changed["candidate_trust_roots"][0]["production_trusted"]=True;check("fixture_promotion_rejected",rejected(changed))
  changed=copy.deepcopy(policy);changed["authority"]["physical_execution_authorized"]=True;check("physical_authority_escalation_rejected",rejected(changed))
  passed=sum(item["passed"] for item in checks);evidence={"schema":"worldmodel.round644.external-evidence-trust-policy-evidence.v1","round":644,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"trust_policy_receipt_id":receipt["trust_policy_receipt_id"],"round643_seal_identity":receipt["round643_seal_identity"],"candidate_root_count":receipt["candidate_root_count"],"external_root_signatures_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"authentic_external_evidence_accepted":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-644-external-evidence-trust-policy-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
