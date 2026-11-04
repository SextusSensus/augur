from __future__ import annotations
import copy, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from src.external_compute_execution_envelope import ComputeEnvelopeError, canonical, compile_compute_envelope

def reject(path:Path)->bool:
    try: compile_compute_envelope(path)
    except (ComputeEnvelopeError,OSError,ValueError): return True
    return False

def main()->int:
    checks=[]
    def check(name,value): checks.append({"name":name,"passed":bool(value)})
    with tempfile.TemporaryDirectory(prefix="wm643-g3-") as td:
        root=Path(td); lock=root/"software.lock"; lock.write_text("worldmodel=round642\npython=3.13\ntorch=sealed-runtime\n",encoding="utf-8")
        qualification={"schema":"worldmodel.external-dataset-semantic-qualification.v1","status":"qualified_for_external_execution_handoff_unverified","campaign_owner":"external-company","independent_evaluation_owner":"independent-lab","execution":{"maximum_optimizer_steps":100000,"microbatch_size":32,"gradient_accumulation_steps":4,"compute_device":"cpu"},"optimizer_steps":0,"authentic_external_evidence_accepted":False,"hardware_dispatch_performed":False}
        qualification["qualification_id"]=hashlib.sha256(canonical(qualification)).hexdigest(); qpath=root/"dataset-qualification.json"; qpath.write_bytes(canonical(qualification))
        envelope=json.loads((ROOT/"examples/round643_external_campaign/compute-envelope.json").read_text(encoding="utf-8")); envelope.update({"dataset_qualification_path":"dataset-qualification.json","dataset_qualification_sha256":hashlib.sha256(qpath.read_bytes()).hexdigest(),"executor_owner":"external-company","resource_provider":"external-owner-compute"})
        envelope["software_lock"].update({"path":"software.lock","sha256":hashlib.sha256(lock.read_bytes()).hexdigest()}); envelope["device"].update({"memory_bytes":2*1024**3,"availability_attested_by_owner":True}); envelope["limits"].update({"wall_time_seconds":100000,"storage_bytes":2*1024**3,"cpu_threads":8})
        path=root/"compute.json"; path.write_bytes(canonical(envelope)); record=compile_compute_envelope(path)
        check("resource_envelope_ready_unverified",record["resource_envelope_ready"] and record["status"]=="resource_envelope_ready_unverified")
        check("qualification_content_bound",record["dataset_qualification_id"]==qualification["qualification_id"] and record["dataset_qualification_sha256"]==envelope["dataset_qualification_sha256"])
        check("execution_limits_inherited",record["execution"]==qualification["execution"] and record["device"]["type"]=="cpu")
        check("deterministic_resource_estimates",record["minimum_memory_bytes"]>record["estimated_training_state_bytes"]>record["estimated_parameter_bytes"]>0 and record["minimum_storage_bytes"]>0)
        check("owner_and_evaluator_preserved",record["campaign_owner"]=="external-company" and record["independent_evaluation_owner"]=="independent-lab")
        check("determinism_and_software_bound",record["determinism"]["deterministic_algorithms"] and record["software_lock_sha256"]==envelope["software_lock"]["sha256"])
        check("zero_execution",not record["device_allocation_performed"] and record["optimizer_steps"]==record["checkpoint_writes"]==0)
        check("no_authentic_compute_or_physical_claim",not record["authentic_external_compute_verified"] and not record["hardware_dispatch_performed"] and not record["physical_execution_authorized"])
        check("deterministic_identity",compile_compute_envelope(path)["compute_envelope_id"]==record["compute_envelope_id"])
        output=root/"output.json"; completed=subprocess.run([sys.executable,str(ROOT/"build_external_compute_envelope.py"),"--envelope",str(path),"--output",str(output)],cwd=root,capture_output=True,text=True); check("cli_relocation",completed.returncode==0 and json.loads(output.read_text())["compute_envelope_id"]==record["compute_envelope_id"])
        for name,mutation,blocked in (
            ("gate2_lineage_substitution_rejected",lambda x:x.update({"gate2_evidence_identity":"0"*64}),False),
            ("qualification_hash_substitution_rejected",lambda x:x.update({"dataset_qualification_sha256":"0"*64}),False),
            ("software_lock_substitution_rejected",lambda x:x["software_lock"].update({"sha256":"0"*64}),False),
            ("executor_substitution_rejected",lambda x:x.update({"executor_owner":"different-owner"}),False),
            ("device_mismatch_rejected",lambda x:x["device"].update({"type":"cuda"}),False),
            ("authority_escalation_rejected",lambda x:x["authority"].update({"hardware_dispatch_permitted":True}),False),
        ):
            attacked=copy.deepcopy(envelope); mutation(attacked); path.write_bytes(canonical(attacked)); check(name,reject(path))
        passed=sum(item["passed"] for item in checks); evidence={"schema":"worldmodel.round643.external-compute-execution-envelope-evidence.v1","round":643,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"compute_envelope_id":record["compute_envelope_id"],"dataset_qualification_id":record["dataset_qualification_id"],"device_allocation_performed":False,"repository_training_executed":False,"authentic_external_compute_verified":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False}; evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest(); (ROOT/"data/round-643-external-compute-execution-envelope-evidence.json").write_bytes(canonical(evidence))
        if passed!=16: raise AssertionError(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
