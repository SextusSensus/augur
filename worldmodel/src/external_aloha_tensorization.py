from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE3_EVIDENCE = "68d9dcece9448389bfb844872307edbed1f9084b1f53ebd91b9ec2f107ad8043"
GATE3_RECEIPT = "33fe2863a85c9bb8b0db68b71c39d938edbc1b6bf4e09a18c973616a376ea703"
POLICY_SHA256 = "b0a25ebc41d2b1694a00f8dcec3878694de3b726c9feda2e7214906d7e40753a"


class ExternalAlohaTensorizationError(ValueError): pass


def _load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as error:raise ExternalAlohaTensorizationError("tensorization JSON input differs") from error
    if not isinstance(value,dict):raise ExternalAlohaTensorizationError("tensorization JSON root differs")
    return value


def _verify(value:dict[str,Any],key:str,expected:str,schema:str,label:str)->None:
    unsigned=dict(value);stored=unsigned.pop(key,None)
    if value.get("schema")!=schema or stored!=expected or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise ExternalAlohaTensorizationError(label+" differs")


def _save_npy(path:Path,array)->dict[str,Any]:
    import numpy as np
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("wb") as stream:np.save(stream,array,allow_pickle=False)
    return {"file":path.name,"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"shape":list(array.shape),"dtype":str(array.dtype)}


def _test_input_commitment(rows:list[tuple[int,int,list[float],list[float]]])->str:
    digest=hashlib.sha256()
    for episode,frame,state,action in rows:
        digest.update(struct.pack("<II",episode,frame));digest.update(struct.pack("<28f",*(state+action)))
    return digest.hexdigest()


def tensorize_external_aloha_transitions(gate3_evidence_path:Path,split_certificate_path:Path,policy_path:Path,cache_root:Path,bundle_root:Path)->dict[str,Any]:
    gate3=_load(gate3_evidence_path);_verify(gate3,"evidence_identity",GATE3_EVIDENCE,"worldmodel.round659.external-aloha-episode-split-evidence.v1","Gate 3 evidence")
    split=_load(split_certificate_path);_verify(split,"episode_split_commitment_receipt_id",GATE3_RECEIPT,"worldmodel.round659.episode-split-commitment-certificate.v1","split certificate")
    if gate3.get("episode_split_commitment_receipt_id")!=split["episode_split_commitment_receipt_id"]:raise ExternalAlohaTensorizationError("split lineage differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest()!=POLICY_SHA256:raise ExternalAlohaTensorizationError("frozen tensorization policy bytes differ")
    policy=_load(policy_path)
    if policy.get("schema")!="worldmodel.round659.causal-transition-tensorization-policy.v1" or policy.get("gate3_evidence_identity")!=gate3["evidence_identity"] or policy.get("episode_split_commitment_receipt_id")!=split["episode_split_commitment_receipt_id"]:raise ExternalAlohaTensorizationError("tensorization policy differs")
    data_path=cache_root/"data/chunk-000/file-000.parquet"
    if hashlib.sha256(data_path.read_bytes()).hexdigest()!=policy.get("data_content_sha256"):raise ExternalAlohaTensorizationError("tensorization source content differs")
    try:
        import numpy as np
        import pyarrow.parquet as pq
    except ImportError as error:raise ExternalAlohaTensorizationError("numpy and pyarrow are required") from error
    forbidden=set(policy["forbidden_outputs"])
    if bundle_root.exists() and any(path.name in forbidden for path in bundle_root.iterdir() if path.is_file()):raise ExternalAlohaTensorizationError("forbidden test output already exists")
    table=pq.read_table(data_path,columns=["observation.state","action"]);states=table["observation.state"].to_pylist();actions=table["action"].to_pylist()
    artifacts={};role_rows={};test_commitment_rows=[]
    expected_counts={"train":13965,"calibration":2793,"test":3192}
    for role in ("train","calibration","test"):
        inputs=[];targets=[];metadata=[]
        for episode in split["role_certificates"][role]["episode_ids"]:
            base=episode*400
            for frame in range(399):
                state=[float(x) for x in states[base+frame]];action=[float(x) for x in actions[base+frame]]
                next_state=[float(x) for x in states[base+frame+1]]
                inputs.append(state+action+[a-s for a,s in zip(action,state)]);metadata.append([episode,frame])
                if role!="test":targets.append([n-s for n,s in zip(next_state,state)])
                else:test_commitment_rows.append((episode,frame,state,action))
        x=np.asarray(inputs,dtype="<f4");m=np.asarray(metadata,dtype="<i4")
        if x.shape!=(expected_counts[role],42) or m.shape!=(expected_counts[role],2):raise ExternalAlohaTensorizationError("role tensor shape differs")
        rows=[_save_npy(bundle_root/f"{role}-input.npy",x),_save_npy(bundle_root/f"{role}-metadata.npy",m)]
        if role!="test":
            y=np.asarray(targets,dtype="<f4")
            if y.shape!=(expected_counts[role],14):raise ExternalAlohaTensorizationError("target tensor shape differs")
            rows.append(_save_npy(bundle_root/f"{role}-target.npy",y))
        artifacts[role]=rows;role_rows[role]=len(inputs)
    if _test_input_commitment(test_commitment_rows)!=split["test_input_commitment_sha256"]:raise ExternalAlohaTensorizationError("test input commitment differs")
    all_files=[row for rows in artifacts.values() for row in rows];total_bytes=sum(row["bytes"] for row in all_files)
    if total_bytes>policy["resource_bounds"]["maximum_bundle_bytes"]:raise ExternalAlohaTensorizationError("tensor bundle resource bound exceeded")
    result={"schema":"worldmodel.round659.causal-transition-tensorization-certificate.v1","status":"causal_role_tensors_materialized_without_test_targets","gate3_evidence_identity":gate3["evidence_identity"],"episode_split_commitment_receipt_id":split["episode_split_commitment_receipt_id"],"data_content_sha256":policy["data_content_sha256"],"role_row_counts":role_rows,"input_dimension":42,"target_dimension":14,"metadata_dimension":2,"input_features":policy["input"]["features"],"target_meaning":policy["target"]["meaning"],"artifact_certificates":artifacts,"artifact_count":len(all_files),"bundle_bytes":total_bytes,"test_input_commitment_sha256":split["test_input_commitment_sha256"],"test_target_commitment_sha256":split["test_target_commitment_sha256"],"test_target_artifact_emitted":False,"test_targets_opened":False,"test_metrics_computed":False,"normalization_executed":False,"training_executed":False,"visual_features_used":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False}
    result["causal_tensorization_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result


__all__=["ExternalAlohaTensorizationError","tensorize_external_aloha_transitions"]
