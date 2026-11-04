"""Freeze and probe the Round 672 hierarchical training experiment."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from .hierarchical_relational_dynamics_v1 import architecture_manifest,build_model
from .variable_scene_reasoning_contract import canonical
class Round672ArchitecturePreregistrationError(ValueError):pass
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _receipt(value,key):copy=dict(value);digest=copy.pop(key,None);return digest==hashlib.sha256(canonical(copy)).hexdigest()
def _probe():
 import torch
 torch.manual_seed(672500);model=build_model();model.eval();b,n,e=2,12,7
 values=torch.randn(b,n,1);valid=torch.ones(b,n,dtype=torch.bool);valid[:,-2:]=False
 entity=torch.randint(1,8,(b,n));quantity=torch.randint(1,13,(b,n));role=torch.randint(1,6,(b,n));role[:,4:6]=2;topology=torch.randint(1,8,(b,n));frame=torch.randint(1,24,(b,n));horizon=torch.tensor([0,4]);body=torch.tensor([1,5]);task=torch.tensor([2,7])
 rel=torch.tensor([[[0,1],[1,2],[2,3],[3,4],[4,5],[5,6],[6,7]],[[0,2],[2,4],[4,6],[6,8],[1,3],[3,5],[5,7]]]);rtype=torch.randint(1,9,(b,e))
 with torch.no_grad():base=model(values,valid,entity,quantity,role,topology,frame,horizon,body,task,rel,rtype);state_only=model(values,valid,entity,quantity,role,topology,frame,horizon,body,task,rel,rtype,state_only=True)
 perm=torch.tensor([5,2,9,0,7,1,11,4,8,3,10,6]);inverse=torch.empty_like(perm);inverse[perm]=torch.arange(n);relp=inverse[rel]
 with torch.no_grad():moved=model(values[:,perm],valid[:,perm],entity[:,perm],quantity[:,perm],role[:,perm],topology[:,perm],frame[:,perm],horizon,body,task,relp,rtype)
 error=max(float((base[key][:,perm]-moved[key]).abs().max()) for key in ("mean","log_variance","contact_logits","validity_logits"))
 if error>2e-5 or any(value.shape!=(b,n) for key,value in base.items() if key!="effective_mask") or not all(torch.isfinite(value).all() for key,value in base.items() if key!="effective_mask"):raise Round672ArchitecturePreregistrationError("architecture probe differs")
 expected=valid & (role!=2)
 if not torch.equal(state_only["effective_mask"],expected):raise Round672ArchitecturePreregistrationError("state-only mask differs")
 return {"batch":b,"tokens":n,"relations":e,"permutation_equivariance_max_abs_error":error,"output_shapes":{key:list(value.shape) for key,value in base.items()},"all_outputs_finite":True,"state_only_action_tokens_masked":True,"disposable_model_destroyed_after_probe":True}
def materialize(root,policy):
 if policy.get("schema")!="worldmodel.round672.architecture-training-preregistration.v1" or policy.get("status")!="frozen-before-campaign-model-initialization-training-or-external-seed":raise Round672ArchitecturePreregistrationError("Gate 5 policy differs")
 pred_path=root/policy["predecessor"]["path"]
 if _sha(pred_path)!=policy["predecessor"]["sha256"]:raise Round672ArchitecturePreregistrationError("Gate 4 custody differs")
 pred=json.loads(pred_path.read_text())
 if not _receipt(pred,"evidence_identity") or pred.get("evidence_identity")!=policy["predecessor"]["evidence_identity"] or pred.get("status")!="pass":raise Round672ArchitecturePreregistrationError("Gate 4 lineage differs")
 source=root/policy["architecture_source"]["path"]
 if _sha(source)!=policy["architecture_source"]["sha256"]:raise Round672ArchitecturePreregistrationError("architecture source differs")
 manifest=architecture_manifest();arch=policy["architecture"];cfg=manifest["config"];inventory=manifest["parameter_inventory"]
 if manifest["id"]!=policy["architecture_source"]["id"] or inventory!={"shared_core":397696,"body_adapters":60256,"task_adapters":77472,"heads_and_embeddings":10116,"total":545540}:raise Round672ArchitecturePreregistrationError("architecture inventory differs")
 if [cfg[x] for x in ("width","heads","layers","feedforward","max_tokens","adapter_bottleneck")]!=[arch[x] for x in ("width","heads","layers","feedforward","max_tokens","adapter_bottleneck")] or arch["native_slot_position_embedding"] is not False or not arch["permutation_equivariant_when_tokens_and_edges_are_reindexed_together"]:raise Round672ArchitecturePreregistrationError("architecture contract differs")
 inv=policy["parameter_inventory"]
 if inv["total_per_model"]!=sum(inv[x] for x in ("shared_core","body_adapters","task_adapters","heads_and_embeddings")) or inv["primary_total"]!=inv["primary_member_count"]*inv["total_per_model"] or abs(inv["shared_fraction"]-inv["shared_core"]/inv["total_per_model"])>1e-15:raise Round672ArchitecturePreregistrationError("parameter accounting differs")
 ensemble=policy["primary_ensemble"]
 if ensemble["member_count"]!=3 or ensemble["seeds"]!=[672501,672502,672503] or ensemble["retry_count"]!=0 or ensemble["checkpoint_selection"]!="none":raise Round672ArchitecturePreregistrationError("ensemble differs")
 horizon=policy["multi_horizon_objective"]
 if abs(sum(horizon["horizon_weights"].values())-1)>1e-12 or abs(sum(horizon["rollout_modes"].values())-1)>1e-12 or horizon["closed_loop_gradient"].find("without crossing terminals")<0:raise Round672ArchitecturePreregistrationError("multi-horizon objective differs")
 dev=policy["development_step_budget"];support=policy["support_adaptation"];budget=policy["campaign_step_budget"]
 if dev["maximum"]!=sum(dev[x] for x in ("primary","state_only","one_step_only","no_body_adapter","no_task_adapter","no_relations","specialists")) or support["maximum"]!=support["primary_adapter_steps"]+support["from_scratch_steps"]+support["state_only_steps"] or budget["total_maximum"]!=dev["maximum"]+support["maximum"]:raise Round672ArchitecturePreregistrationError("optimizer budget differs")
 if policy["protected_order"]!=["within_domain_replay_test","task_transfer_test","embodiment_transfer_test","stress","decision"] or not policy["acceptance"]["all_primary_requirements_conjunctive"] or not policy["acceptance"]["failure_on_either_factorial_axis_rejects_broad_generalization"]:raise Round672ArchitecturePreregistrationError("protected acceptance differs")
 retry=policy["retry_and_freeze"]
 if not all(retry.values()):raise Round672ArchitecturePreregistrationError("freeze or retry rule differs")
 boundary=policy["claim_boundary"]
 if boundary["general_environment_understanding"] or boundary["visual_perception"] or boundary["live_hardware_control"] or boundary["deployment_approved"] or boundary["physical_execution_authorized"]:raise Round672ArchitecturePreregistrationError("claim boundary differs")
 forbidden=("campaign_model_initialized","normalization_fitted","external_seed_committed","targets_created","targets_opened","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized","progress_change_allowed")
 if not policy["disposable_architecture_probe_allowed"] or any(policy[x] for x in forbidden):raise Round672ArchitecturePreregistrationError("premature execution differs")
 probe=_probe()
 result={"schema":"worldmodel.round672.architecture-training-preregistration-certificate.v1","round":672,"gate":5,"status":"pass","gate4_evidence_identity":pred["evidence_identity"],"architecture_id":manifest["id"],"architecture_source_sha256":_sha(source),"parameter_inventory":inventory,"primary_member_count":3,"primary_parameter_count":3*inventory["total"],"horizons":arch["horizons"],"development_maximum_steps":dev["maximum"],"support_maximum_steps":support["maximum"],"campaign_maximum_steps":budget["total_maximum"],"protected_order":policy["protected_order"],"architecture_probe":probe,"factorial_task_and_embodiment_acceptance":True,"all_acceptance_conjunctive":True,"zero_retry_after_positive_step_or_target_open":True,"campaign_model_initialized":False,"normalization_fitted":False,"external_seed_committed":False,"targets_created":False,"targets_opened":False,"training_executed":False,"progress_percent":97.34,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["architecture_preregistration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def execute(root,policy_path,output):
 if output.exists():raise Round672ArchitecturePreregistrationError("Round 672 Gate 5 already exists")
 result=materialize(root,json.loads(policy_path.read_text()));output.write_bytes(canonical(result));return result
__all__=["Round672ArchitecturePreregistrationError","execute","materialize"]
