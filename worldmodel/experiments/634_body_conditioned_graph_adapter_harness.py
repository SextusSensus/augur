#!/usr/bin/env python3
"""Gate-6 persistent-state to graph tensor, proposal, uncertainty, and lineage audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_environment_graph_adapter import adapt_environment_memory_to_graph,build_graph_adapter_package,inspect_graph_adapter_package
from src.body_conditioned_environment_memory import initialize_environment_memory
from src.body_conditioned_observation_ingress import create_structured_observation_envelope
from src.contracts import ContractValidationError
M=ROOT/"packages/round-634-environment-memory/final-state.json";C=ROOT/"examples/round634_graph_adapter/adapter.json";P=ROOT/"packages/round-634-body-conditioned-environment-graph"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError):return True
 return False
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path);args=ap.parse_args();current=inspect_graph_adapter_package(P,M,C);memory=json.loads(M.read_text());config=json.loads(C.read_text());value=adapt_environment_memory_to_graph(memory,config);controls={}
 attacks={"missing_geometry":lambda c:c["geometry_registry"].pop("object-1"),"invalid_geometry_provenance":lambda c:c["geometry_registry"]["object-1"].update(provenance_sha256="0"),"body_capacity":lambda c:c["capacity"].update(bodies=1),"missing_joint_registry":lambda c:c["joint_registry"].clear(),"missing_contact_registry":lambda c:c["contact_registry"].clear(),"invalid_forecast_duration":lambda c:c.update(forecast_duration_s=0),"unsupported_body_type":lambda c:c["body_types"].pop("object"),"invalid_goal_tolerance":lambda c:c.update(goal_tolerance=[-1,0,0])}
 for name,mut in attacks.items():c=copy.deepcopy(config);mut(c);controls[name+"_refused"]=refused(lambda c=c:adapt_environment_memory_to_graph(memory,c))
 bad=copy.deepcopy(memory);bad["state_envelope"]["observations"]["entities"][0]["pose"]=None;controls["missing_physical_state_refused"]=refused(lambda:adapt_environment_memory_to_graph(bad,config))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round634-graph-") as td:
  t=Path(td);a=build_graph_adapter_package(M,C,t/"a");b=build_graph_adapter_package(M,C,t/"b");deterministic=all((t/"a"/x.name).read_bytes()==(t/"b"/x.name).read_bytes()==(P/x.name).read_bytes() for x in (t/"a").iterdir());damaged=t/"damaged";shutil.copytree(P,damaged);(damaged/"graph-inputs.safetensors").write_bytes(b"bad");controls["tensor_tamper_refused"]=refused(lambda:inspect_graph_adapter_package(damaged,M,C))
 perm={k:copy.deepcopy(v) for k,v in memory["state_envelope"].items() if k!="envelope_id"};perm["observations"]["entities"].reverse();permuted=adapt_environment_memory_to_graph(initialize_environment_memory(create_structured_observation_envelope(perm)),config);array_names=value["tensors"].arrays();permutation_equal=all(np.array_equal(array_names[k],permuted["tensors"].arrays()[k]) for k in array_names)
 tensors=value["tensors"];valid=np.flatnonzero(tensors.body_mask);dt=config["forecast_duration_s"]
 checks={"two_physical_bodies_mapped":len(value["body_ids"])==2 and int(tensors.body_mask.sum())==2,"stable_sorted_body_identity":value["body_ids"]==sorted(value["body_ids"]),"one_pair_relation_exact":int(tensors.relation_mask.sum())==1 and np.allclose(tensors.relation[0,:3],tensors.body[1,:3]-tensors.body[0,:3],atol=1e-7),"joint_contact_goal_mapped":int(tensors.joint_mask.sum())==1 and int(tensors.contact_mask.sum())==1 and int(tensors.goal_mask.sum())==3,"contact_force_integrates_to_impulse":np.isclose(np.linalg.norm(tensors.contact[0,10:13]),9.81*dt,atol=1e-7),"neutral_action_has_no_enabled_channels":not tensors.action_mask.any() and not tensors.action.any() and np.isclose(tensors.duration_s[0],dt),"analytic_free_motion_position_exact":all(np.allclose(value["analytic_next_body"][i,:3],tensors.body[i,:3]+tensors.body[i,7:10]*dt,atol=1e-7) for i in valid),"analytic_quaternions_unit":all(abs(np.linalg.norm(value["analytic_next_body"][i,3:7])-1)<1e-6 for i in valid),"uncertainty_shape_and_confidence_bound":value["body_uncertainty"].shape==(16,13) and all(0<=value["body_uncertainty"][i,12]<=1 for i in valid),"observed_head_has_no_estimated_mask":not value["body_estimated_mask"].any(),"static_registry_provenance_bound":set(value["lineage"]["geometry_provenance"])==set(value["body_ids"]) and len(value["lineage"]["joint_provenance"])==len(value["lineage"]["contact_provenance"])==1,"memory_and_envelope_lineage_exact":value["lineage"]["memory_state_id"]==memory["state_id"] and value["lineage"]["environment_envelope_id"]==memory["head_envelope_id"],"entity_order_permutation_invariant_arrays":permutation_equal,"all_missing_registry_capacity_state_attacks_refused":all(controls.values()),"byte_deterministic_safetensors_package":deterministic,"round631_tensor_contract_exact":current["manifest"]["canonical_tensor_sha256"]==tensors.canonical_sha256,"raw_modalities_absent":current["metadata"]["status"]["raw_modalities_processed"]==[],"no_model_inference":not current["metadata"]["status"]["model_inference_executed"],"no_training":not current["metadata"]["status"]["training_executed"],"no_physical_authority":not current["metadata"]["status"]["physical_execution_authorized"]}
 checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round634.body-conditioned-graph-adapter-evidence.v1","status":"pass","seal_gate":6,"seal_gate_closed":True,"canonical_tensor_sha256":tensors.canonical_sha256,"memory_state_id":memory["state_id"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"raw_modalities_processed":[],"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
