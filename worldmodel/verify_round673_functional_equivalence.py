from __future__ import annotations
import copy,hashlib,json,tempfile
from pathlib import Path
from experiments.round673_functional_equivalence_harness import Round673EquivalenceError,audit
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent;POLICY=ROOT/"specs/round673_gate3_functional_equivalence.json";CERT=ROOT/"data/round-673-functional-equivalence.json";OUT=ROOT/"data/round-673-functional-equivalence-evidence.json"
def main():
 c=json.loads(CERT.read_text());u=dict(c);receipt=u.pop("equivalence_receipt_id");p=json.loads(POLICY.read_text());replay=audit(ROOT,POLICY);checks=[{"name":"certificate_receipt","passed":receipt==hashlib.sha256(canonical(u)).hexdigest(),"detail":receipt},{"name":"all_equivalence_checks","passed":c["checks_passed"]==c["checks_total"]==11,"detail":"11/11"},{"name":"composer_records","passed":len(c["composer_cell_records"])==30,"detail":30},{"name":"exact_composer_equivalence","passed":c["maximum_composer_loss_absolute_difference"]==0.0,"detail":0.0},{"name":"exact_proposal_equivalence","passed":c["maximum_proposal_absolute_difference"]==0.0,"detail":0.0},{"name":"deterministic_replay","passed":replay["equivalence_receipt_id"]==receipt,"detail":replay["equivalence_receipt_id"]},{"name":"new_source_bound","passed":c["new_source_sha256"]==p["new_source"]["sha256"],"detail":c["new_source_sha256"]},{"name":"zero_steps","passed":c["optimizer_steps_completed"]==0 and not c["training_executed"],"detail":0}];mutation=copy.deepcopy(p);mutation["new_source"]["sha256"]="0"*64
 with tempfile.TemporaryDirectory(prefix="round673-equivalence-mutation-") as td:
  path=Path(td)/"policy.json";path.write_bytes(canonical(mutation))
  try:audit(ROOT,path);rejected=False
  except Round673EquivalenceError:rejected=True
 checks.append({"name":"new_source_substitution_rejected","passed":rejected,"detail":"hash mutation"});passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round673.functional-equivalence-evidence.v1","round":673,"gate":3,"status":"pass" if passed==len(checks) else "fail","policy_path":"specs/round673_gate3_functional_equivalence.json","policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"certificate_path":"data/round-673-functional-equivalence.json","certificate_sha256":hashlib.sha256(CERT.read_bytes()).hexdigest(),"certificate_receipt_id":receipt,"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_steps_completed":0,"training_executed":False,"progress_change_allowed":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();OUT.write_bytes(canonical(e));print(json.dumps(e,indent=2));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
