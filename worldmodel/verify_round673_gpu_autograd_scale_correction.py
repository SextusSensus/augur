from __future__ import annotations
import copy,hashlib,json,tempfile
from pathlib import Path
from experiments.round673_gpu_autograd_scale_correction_harness import Round673CorrectionError,audit
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent;POLICY=ROOT/"specs/round673_gate1_gpu_autograd_and_scale_correction.json";CERT=ROOT/"data/round-673-gpu-autograd-scale-correction.json";OUT=ROOT/"data/round-673-gpu-autograd-scale-correction-evidence.json"
def main():
 c=json.loads(CERT.read_text());unsigned=dict(c);receipt=unsigned.pop("correction_receipt_id");p=json.loads(POLICY.read_text());replay=audit(ROOT,POLICY);checks=[{"name":"certificate_receipt","passed":receipt==hashlib.sha256(canonical(unsigned)).hexdigest(),"detail":receipt},{"name":"all_correction_checks","passed":c["checks_passed"]==c["checks_total"]==13,"detail":"13/13"},{"name":"old_failure_reproduced","passed":c["old_failure_reproduced"],"detail":True},{"name":"deterministic_replay","passed":replay["correction_receipt_id"]==receipt,"detail":replay["correction_receipt_id"]},{"name":"corrected_source_bound","passed":c["corrected_source_sha256"]==p["corrected_source"]["sha256"],"detail":c["corrected_source_sha256"]},{"name":"zero_steps","passed":c["optimizer_steps_completed"]==0 and not c["training_executed"],"detail":0},{"name":"authority_closed","passed":not c["hardware_dispatch_performed"] and not c["deployment_approved"] and not c["physical_execution_authorized"],"detail":"closed"}];mutation=copy.deepcopy(p);mutation["corrected_source"]["sha256"]="0"*64
 with tempfile.TemporaryDirectory(prefix="round673-correction-mutation-") as td:
  path=Path(td)/"policy.json";path.write_bytes(canonical(mutation))
  try:audit(ROOT,path);rejected=False
  except Round673CorrectionError:rejected=True
 checks.append({"name":"corrected_source_substitution_rejected","passed":rejected,"detail":"hash mutation"});passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round673.gpu-autograd-scale-correction-evidence.v1","round":673,"gate":1,"status":"pass" if passed==len(checks) else "fail","policy_path":"specs/round673_gate1_gpu_autograd_and_scale_correction.json","policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"certificate_path":"data/round-673-gpu-autograd-scale-correction.json","certificate_sha256":hashlib.sha256(CERT.read_bytes()).hexdigest(),"certificate_receipt_id":receipt,"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_steps_completed":0,"training_executed":False,"progress_change_allowed":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();OUT.write_bytes(canonical(e));print(json.dumps(e,indent=2));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
