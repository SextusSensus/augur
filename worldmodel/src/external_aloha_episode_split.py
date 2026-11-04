from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE2_EVIDENCE = "72c468ed6cbcf3e8bed3a4af21a27647a982b434f245d6b28d30435cf8cb946f"
POLICY_SHA256 = "f0f950468db2a1091f0c3db9c240de528938df182e3af71489e761c9e9967b49"


class ExternalAlohaEpisodeSplitError(ValueError): pass


def _load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as error: raise ExternalAlohaEpisodeSplitError("split JSON input differs") from error
    if not isinstance(value,dict): raise ExternalAlohaEpisodeSplitError("split JSON root differs")
    return value


def _verified_gate2(path: Path) -> dict[str,Any]:
    value=_load(path); unsigned=dict(value); stored=unsigned.pop("evidence_identity",None)
    if not (value.get("schema")=="worldmodel.round659.external-aloha-trajectory-audit-evidence.v1" and value.get("status")=="pass" and value.get("gate")==2 and value.get("checks_passed")==16 and stored==GATE2_EVIDENCE==hashlib.sha256(canonical(unsigned)).hexdigest()): raise ExternalAlohaEpisodeSplitError("Gate 2 evidence differs")
    return value


def _digest_rows(rows:list[tuple[int,int,list[float],list[float]]], include_target:bool)->str:
    digest=hashlib.sha256()
    for episode,frame,state_or_input,action_or_target in rows:
        digest.update(struct.pack("<II",episode,frame))
        values=state_or_input+action_or_target
        digest.update(struct.pack("<"+"f"*len(values),*values))
    return digest.hexdigest()


def materialize_external_aloha_episode_split(gate2_path:Path,policy_path:Path,cache_root:Path)->dict[str,Any]:
    gate2=_verified_gate2(gate2_path)
    if hashlib.sha256(policy_path.read_bytes()).hexdigest()!=POLICY_SHA256: raise ExternalAlohaEpisodeSplitError("frozen split policy bytes differ")
    policy=_load(policy_path)
    if policy.get("schema")!="worldmodel.round659.episode-split-commitment-policy.v1" or policy.get("status")!="frozen-before-split-materialization" or policy.get("gate2_evidence_identity")!=gate2["evidence_identity"]: raise ExternalAlohaEpisodeSplitError("split policy differs")
    try: import pyarrow.parquet as pq
    except ImportError as error: raise ExternalAlohaEpisodeSplitError("pyarrow 21.0.0 is required") from error
    data_path=cache_root/"data/chunk-000/file-000.parquet"
    if hashlib.sha256(data_path.read_bytes()).hexdigest()!=policy.get("data_content_sha256"): raise ExternalAlohaEpisodeSplitError("split source content identity differs")
    table=pq.read_table(data_path,columns=["observation.state","action","episode_index","frame_index"])
    if table.num_rows!=20000: raise ExternalAlohaEpisodeSplitError("split source row count differs")
    states=table["observation.state"].to_pylist(); actions=table["action"].to_pylist(); episodes=table["episode_index"].to_pylist(); frames=table["frame_index"].to_pylist()
    revision=policy["dataset_revision"]
    ranked=sorted(range(50),key=lambda episode:hashlib.sha256(f"{revision}:episode:{episode}".encode()).hexdigest())
    counts=policy["assignment"]["role_counts"]
    roles={"train":sorted(ranked[:counts["train"]]),"calibration":sorted(ranked[counts["train"]:counts["train"]+counts["calibration"]]),"test":sorted(ranked[-counts["test"]:])}
    if set(roles["train"])&set(roles["calibration"]) or set(roles["train"])&set(roles["test"]) or set(roles["calibration"])&set(roles["test"]) or set().union(*map(set,roles.values()))!=set(range(50)): raise ExternalAlohaEpisodeSplitError("episode role isolation differs")
    role_certificates={}; test_inputs=[]; test_targets=[]
    for role,ids in roles.items():
        transition_count=len(ids)*399
        assignment_digest=hashlib.sha256(canonical({"role":role,"episode_ids":ids})).hexdigest()
        role_certificates[role]={"episode_ids":ids,"episode_count":len(ids),"transition_count":transition_count,"assignment_sha256":assignment_digest}
    for episode in roles["test"]:
        base=episode*400
        for frame in range(399):
            row=base+frame
            if episodes[row]!=episode or frames[row]!=frame: raise ExternalAlohaEpisodeSplitError("test row ordering differs")
            state=[float(x) for x in states[row]]; action=[float(x) for x in actions[row]]; target=[float(x) for x in states[row+1]]
            if not all(math.isfinite(x) for x in state+action+target): raise ExternalAlohaEpisodeSplitError("test commitment contains nonfinite value")
            test_inputs.append((episode,frame,state,action)); test_targets.append((episode,frame,target,[]))
    result={"schema":"worldmodel.round659.episode-split-commitment-certificate.v1","status":"episode_disjoint_roles_and_blind_targets_committed","gate2_evidence_identity":gate2["evidence_identity"],"aloha_trajectory_audit_receipt_id":gate2["aloha_trajectory_audit_receipt_id"],"assignment_algorithm":"sha256-rank-v1","dataset_revision":revision,"role_certificates":role_certificates,"train_episode_count":35,"calibration_episode_count":7,"test_episode_count":8,"train_transition_count":13965,"calibration_transition_count":2793,"test_transition_count":3192,"all_episode_count":50,"all_transition_count":19950,"episode_disjoint":True,"test_input_commitment_sha256":_digest_rows(test_inputs,False),"test_target_commitment_sha256":_digest_rows(test_targets,True),"commitment_encoding":"little-endian-float32-v1","test_targets_released":False,"test_metrics_computed":False,"public_data_blinding_is_procedural_not_secret":True,"independent_evaluator_custody_claimed":False,"training_executed":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False}
    result["episode_split_commitment_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest(); return result


__all__=["ExternalAlohaEpisodeSplitError","materialize_external_aloha_episode_split"]
