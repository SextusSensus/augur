#!/usr/bin/env python3
"""Generate four declarative, differently named external-provider onboarding fixtures."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/"packages/round-634-canonical-observations/requests.jsonl";OUTPUT=ROOT/"examples/round634_company_integration"
NAMES=("robot_packet","perception_snapshot","simulator_tick","virtual_scene_state")
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(value:bytes)->str:return hashlib.sha256(value).hexdigest()
def materialize(output:Path=OUTPUT)->dict[str,Any]:
 requests=[json.loads(line) for line in SOURCE.read_text().splitlines()];providers=[]
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory)
  for index,(name,request) in enumerate(zip(NAMES,requests),1):
   raw=request["raw"];slug=f"provider-{index}-{raw['identity']['provider_class']}";payload={"schema":"external.company.structured-state.v1",name:raw};config={"schema":"worldmodel.company-structured-integration-config.v1","company_id":f"round634-company-{index}","provider_class":raw["identity"]["provider_class"],"structured_observation_field":name,"expected_identity":{key:raw["identity"][key] for key in ("provider_id","robot_id","embodiment_id","environment_id","session_id","epoch","capability_manifest_sha256")},"source_contract":{"frame_id":raw["identity"]["frame_id"],"units":raw["units"]},"canonicalization":{"transform":request["transform"],"clock":request["clock"],"target_frame_id":request["target_frame_id"]},"action_interface":{"semantics":"typed-model-action-proposal","external_channels":["planar_x","planar_y"],"model_channel_indices":[0,1],"units":"m/s^2","minimum":[-0.4,-0.4],"maximum":[0.4,0.4],"dispatch_enabled":False},"raw_modalities":[]}
   payload_name=slug+".payload.json";config_name=slug+".config.json";(temp/payload_name).write_bytes(canonical(payload));(temp/config_name).write_bytes(canonical(config));providers.append({"provider_id":raw["identity"]["provider_id"],"provider_class":raw["identity"]["provider_class"],"embodiment_id":raw["identity"]["embodiment_id"],"payload":payload_name,"config":config_name,"payload_sha256":sha((temp/payload_name).read_bytes()),"config_sha256":sha((temp/config_name).read_bytes())})
  manifest={"schema":"worldmodel.company-integration-manifest.v1","providers":providers,"graph_adapter_config":"../round634_graph_adapter/adapter.json","inference_config":"../round634_reasoning_inference/inference.json","raw_modalities":[],"training_requested":False,"execution_authorized":False};(temp/"manifest.json").write_bytes(canonical(manifest))
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return manifest
if __name__=="__main__":print(sha(canonical(materialize())))
