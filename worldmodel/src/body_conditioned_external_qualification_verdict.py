"""Model-external evidence qualification verdict without deployment authority."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_external_checkpoint_lineage import inspect_checkpoint_qualification_package
from .body_conditioned_external_role_isolation import inspect_role_isolation_package
from .body_conditioned_external_heldout_dynamics import inspect_heldout_dynamics_package
from .body_conditioned_external_calibration_support import inspect_calibration_support_package
from .body_conditioned_external_paired_traces import inspect_paired_trace_package
from .body_conditioned_external_stop_braking import inspect_stop_braking_package
from .contracts import ContractValidationError
ALL=("training_lineage","external_role_evidence","heldout_dynamics","calibration_support","paired_hardware_traces","independent_stop_braking")
SIM=ALL[:4]
POLICY={"schema":"worldmodel.external-qualification-verdict-policy.v1","owner":"model-external-evidence-auditor","allowed_verdicts":["reject","request_more_evidence","qualify_simulation_only","recommend_hardware_review"],"precedence":["reject","request_more_evidence","qualify_simulation_only","recommend_hardware_review"],"simulation_only_requires":list(SIM),"hardware_review_requires":list(ALL),"deployment_authority_forbidden":True,"actuation_authority_forbidden":True,"self_asserted_promotion_forbidden":True}
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def reject(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def load(p:Path)->dict[str,Any]:
 try:v=json.loads(p.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("qualification verdict JSON is unreadable") from exc
 reject(not isinstance(v,dict),"qualification verdict JSON root differs");return v
def validate_policy(v:Mapping[str,Any])->dict[str,Any]:reject(v!=POLICY,"qualification verdict policy differs");return dict(v)
def decide_qualification(policy:Mapping[str,Any],evidence:Mapping[str,Mapping[str,Any]])->dict[str,Any]:
 validate_policy(policy);reject(set(evidence)!=set(ALL),"qualification evidence set differs")
 gates={"training_lineage":bool(evidence["training_lineage"].get("training_lineage_complete")),"external_role_evidence":bool(evidence["external_role_evidence"].get("external_role_evidence_complete")),"heldout_dynamics":bool(evidence["heldout_dynamics"].get("external_heldout_evidence_complete")),"calibration_support":bool(evidence["calibration_support"].get("external_calibration_evidence_complete") and evidence["calibration_support"].get("all_strata_pass")),"paired_hardware_traces":bool(evidence["paired_hardware_traces"].get("paired_hardware_evidence_complete") and evidence["paired_hardware_traces"].get("all_pairs_pass")),"independent_stop_braking":bool(evidence["independent_stop_braking"].get("independent_stop_braking_evidence_complete") and evidence["independent_stop_braking"].get("all_cases_pass"))}
 if all(gates.values()):verdict="recommend_hardware_review";scope="hardware-review-candidate"
 elif all(gates[k] for k in SIM):verdict="qualify_simulation_only";scope="simulation-only"
 else:verdict="request_more_evidence";scope="not-qualified"
 ids={"checkpoint_qualification_id":evidence["training_lineage"]["checkpoint_qualification_id"],"role_isolation_qualification_id":evidence["external_role_evidence"]["role_isolation_qualification_id"],"heldout_dynamics_qualification_id":evidence["heldout_dynamics"]["heldout_dynamics_qualification_id"],"calibration_support_qualification_id":evidence["calibration_support"]["calibration_support_qualification_id"],"paired_trace_qualification_id":evidence["paired_hardware_traces"]["paired_trace_qualification_id"],"stop_braking_qualification_id":evidence["independent_stop_braking"]["stop_braking_qualification_id"]}
 result={"schema":"worldmodel.external-qualification-verdict.v1","policy_owner":policy["owner"],"evidence_ids":ids,"evidence_gates":gates,"missing_or_failed_evidence":[k for k in ALL if not gates[k]],"verdict":verdict,"qualified_scope":scope,"hardware_review_is_not_deployment_approval":True,"model_self_promotion_accepted":False,"deployment_approved":False,"actuation_authorized":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False,"next_required_gate":"no_code_company_workflow"};result["qualification_verdict_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def inspect_evidence(args:Mapping[str,tuple[Any,...]])->dict[str,Mapping[str,Any]]:
 reject(set(args)!=set(ALL),"qualification argument set differs");return {"training_lineage":inspect_checkpoint_qualification_package(*args["training_lineage"])["checkpoint_qualification"],"external_role_evidence":inspect_role_isolation_package(*args["external_role_evidence"])["role_isolation"],"heldout_dynamics":inspect_heldout_dynamics_package(*args["heldout_dynamics"])["heldout_dynamics"],"calibration_support":inspect_calibration_support_package(*args["calibration_support"])["calibration_support"],"paired_hardware_traces":inspect_paired_trace_package(*args["paired_hardware_traces"])["paired_traces"],"independent_stop_braking":inspect_stop_braking_package(*args["independent_stop_braking"])["stop_braking"]}
def build_qualification_verdict_package(policy_path:Path,args:Mapping[str,tuple[Any,...]],output:Path)->dict[str,Any]:
 value=decide_qualification(load(policy_path),inspect_evidence(args))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"qualification_verdict.json").write_bytes(canonical(value));status={k:value[k] for k in ("verdict","qualified_scope","deployment_approved","actuation_authorized","hardware_dispatch_performed","physical_execution_authorized")};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.external-qualification-verdict-manifest.v1","qualification_verdict_id":value["qualification_verdict_id"],"files":{n:sha(temp/n) for n in ("qualification_verdict.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_qualification_verdict_package(output,policy_path,args)
def inspect_qualification_verdict_package(package:Path,policy_path:Path,args:Mapping[str,tuple[Any,...]])->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"qualification_verdict.json");status=load(package/"status.json");names={"qualification_verdict.json","status.json"};reject(manifest.get("schema")!="worldmodel.external-qualification-verdict-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/n)!=manifest["files"][n] for n in names),"qualification verdict package receipt differs");expected=decide_qualification(load(policy_path),inspect_evidence(args));expected_status={k:expected[k] for k in ("verdict","qualified_scope","deployment_approved","actuation_authorized","hardware_dispatch_performed","physical_execution_authorized")};reject(value!=expected or status!=expected_status or manifest.get("qualification_verdict_id")!=expected["qualification_verdict_id"],"qualification verdict package content differs");return {"manifest":manifest,"qualification_verdict":value,"status":status}
__all__=["ALL","POLICY","build_qualification_verdict_package","decide_qualification","inspect_evidence","inspect_qualification_verdict_package","validate_policy"]
