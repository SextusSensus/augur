"""Multi-axis, exposure-honest role commitment for Round 671."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical

class MultitaskRoleCommitmentError(ValueError): pass

def _receipt(row:dict[str,Any],key:str)->bool:
    body=dict(row); stored=body.pop(key,None)
    return stored==hashlib.sha256(canonical(body)).hexdigest()

def _sha(value:Any)->str: return hashlib.sha256(canonical(value)).hexdigest()

def _source_receipt(document:dict[str,Any])->str:
    keys=[k for k in document if k.endswith("receipt_id")]
    if not keys: raise MultitaskRoleCommitmentError("source receipt is absent")
    return str(document[sorted(keys)[-1]])

def materialize(root:Path,gate3:dict[str,Any],policy:dict[str,Any])->dict[str,Any]:
    if not _receipt(gate3,"evidence_identity") or gate3.get("status")!="pass" or policy.get("gate3_evidence_identity")!=gate3.get("evidence_identity"):
        raise MultitaskRoleCommitmentError("Gate 3 lineage differs")
    if policy.get("schema")!="worldmodel.round671.multiaxis-role-commitment-policy.v1" or policy.get("status")!="frozen-before-round671-training-or-target-access":
        raise MultitaskRoleCommitmentError("policy identity differs")
    boundary=policy.get("claim_boundary",{})
    required={"fresh_within_round671_isolation":True,"historically_unseen":False,"cryptographically_blind":False,"procedurally_protected_public_data":True,"strong_generalization_claim_requires_fresh_external_evaluation":True,"commitments_bind_prior_artifacts_and_assignments_not_newly_read_raw_values":True}
    if any(boundary.get(k) is not v for k,v in required.items()): raise MultitaskRoleCommitmentError("claim boundary differs")
    roles={name:[] for name in policy["campaign_roles"]}; seen=set(); source_summaries=[]
    for source in policy["sources"]:
        path=(root/source["artifact"]).resolve()
        if root.resolve() not in path.parents: raise MultitaskRoleCommitmentError("source path escapes root")
        document=json.loads(path.read_text()); container=document.get(source["container"])
        if not isinstance(container,dict) or set(container)!=set(source["mappings"]): raise MultitaskRoleCommitmentError("source roles differ")
        receipt=_source_receipt(document); source_ids=[]; source_transitions=0
        for old_role,new_role in source["mappings"].items():
            row=container[old_role]; ids=row.get(source["episode_key"])
            if not isinstance(ids,list) or len(ids)!=len(set(ids)): raise MultitaskRoleCommitmentError("episode identity differs")
            count=row.get("episode_count",row.get("count"))
            transitions=row.get("transition_count",count*source.get("transitions_per_episode",0))
            if count!=len(ids) or not isinstance(transitions,int) or transitions<=0: raise MultitaskRoleCommitmentError("source count differs")
            for episode in ids:
                identity=(source["source_id"],episode)
                if identity in seen: raise MultitaskRoleCommitmentError("episode assigned more than once")
                seen.add(identity); source_ids.append(episode)
            base={"source_id":source["source_id"],"prior_role":old_role,"campaign_role":new_role,"episode_ids":ids,"episode_count":count,"transition_count":transitions,"source_receipt_id":receipt}
            input_prior=row.get("input_commitment_sha256")
            target_prior=row.get("target_commitment_sha256")
            base["input_lineage_commitment_sha256"]=_sha({"domain":"round671-input-lineage","base":base,"prior_content_commitment":input_prior})
            base["target_lineage_commitment_sha256"]=_sha({"domain":"round671-target-lineage","base":base,"prior_content_commitment":target_prior})
            base["prior_input_content_commitment_available"]=input_prior is not None
            base["prior_target_content_commitment_available"]=target_prior is not None
            base["historical_target_exposure"]=old_role not in ("train","target_train","adaptation_train")
            roles[new_role].append(base); source_transitions+=transitions
        if len(source_ids)!=len(set(source_ids)): raise MultitaskRoleCommitmentError("source coverage overlaps")
        raw_transitions=source.get("raw_transition_count",source_transitions)
        if raw_transitions<source_transitions: raise MultitaskRoleCommitmentError("raw transition count is smaller than eligible examples")
        source_summaries.append({"source_id":source["source_id"],"episode_count":len(source_ids),"raw_transition_count":raw_transitions,"eligible_supervised_example_count":source_transitions,"response_horizon_steps":source.get("response_horizon_steps",1),"artifact_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"source_receipt_id":receipt})
    summaries={}
    for name,parts in roles.items():
        summaries[name]={"episode_count":sum(x["episode_count"] for x in parts),"transition_count":sum(x["transition_count"] for x in parts),"part_count":len(parts),"input_lineage_commitment_sha256":_sha([x["input_lineage_commitment_sha256"] for x in parts]),"target_lineage_commitment_sha256":_sha([x["target_lineage_commitment_sha256"] for x in parts]),"historical_target_exposure":any(x["historical_target_exposure"] for x in parts)}
    expected=policy["expected"]
    if len(source_summaries)!=expected["source_count"] or len(seen)!=expected["episode_count"] or sum(x["raw_transition_count"] for x in source_summaries)!=expected["raw_transition_count"] or sum(x["eligible_supervised_example_count"] for x in source_summaries)!=expected["eligible_supervised_example_count"]: raise MultitaskRoleCommitmentError("population differs")
    if {k:v["episode_count"] for k,v in summaries.items()}!=expected["role_episode_counts"] or {k:v["transition_count"] for k,v in summaries.items()}!=expected["role_eligible_supervised_example_counts"]: raise MultitaskRoleCommitmentError("campaign role totals differ")
    if any(policy.get(k) for k in ("targets_opened","raw_values_read","training_allowed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")): raise MultitaskRoleCommitmentError("authority boundary differs")
    result={"schema":"worldmodel.round671.multiaxis-role-commitment-certificate.v1","round":671,"gate":4,"status":"pass","gate3_evidence_identity":gate3["evidence_identity"],"sources":source_summaries,"roles":roles,"role_summaries":summaries,"source_count":len(source_summaries),"episode_count":len(seen),"raw_transition_count":sum(x["raw_transition_count"] for x in source_summaries),"eligible_supervised_example_count":sum(x["eligible_supervised_example_count"] for x in source_summaries),"whole_task_holdout_source":boundary["whole_task_holdout_source"],"whole_embodiment_holdout_source":boundary["whole_embodiment_holdout_source"],"fresh_within_round671_isolation":True,"historically_unseen":False,"cryptographically_blind":False,"procedurally_protected_public_data":True,"strong_generalization_claim_requires_fresh_external_evaluation":True,"raw_values_read":False,"targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["multiaxis_role_commitment_receipt_id"]=_sha(result); return result

def execute(root:Path,gate3_path:Path,policy_path:Path,output_path:Path):
    result=materialize(root,json.loads(gate3_path.read_text()),json.loads(policy_path.read_text())); output_path.write_bytes(canonical(result)); return result

__all__=["MultitaskRoleCommitmentError","execute","materialize"]
