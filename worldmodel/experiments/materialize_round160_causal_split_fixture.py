"""Materialize continuous programs with explicit causal split-group identity."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from materialize_round156_independent_canonical_fixture import ROLES,canonical,digest_bytes
from materialize_round159_continuous_trajectory_fixture import TRAJECTORY_CONTRACT,materialize as materialize_base
ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round160_causal_split_trajectories"
SPLIT_CONTRACT={"group_field":"causal_group_id","group_isolation":"exclusive-role","initial_state_signature":"sha256-canonical-pre-state-mechanism","trajectory_digest":"sha256-identity-free-canonical-program","prohibited_cross_role":["causal_group_id","initial_state_signature","trajectory_digest"]}
def materialize(output:Path=DEFAULT_OUTPUT):
 output=output.resolve();base=materialize_base(output);manifest_path=base["record_derived_dataset_manifest"];manifest=json.loads(manifest_path.read_text());artifacts=[]
 for role in ROLES:
  path=output/f"{role}.jsonl";rows=[json.loads(line)for line in path.read_text().splitlines()]
  for row in rows:
   suffix=row["program_id"].split(":",1)[1];row["causal_group_id"]=f"origin:{role}:{suffix}"
  payload=b"".join(canonical(row)for row in rows);path.write_bytes(payload);artifacts.append({"role":role,"path":path.name,"sha256":digest_bytes(payload)})
 manifest["schema_version"]="worldmodel-recursive-dataset-manifest/1.4";manifest["record_schema"]="worldmodel-canonical-grouped-physical-transition/1.0";manifest["split_contract"]=SPLIT_CONTRACT;manifest["dataset"]["id"]="causal-split-continuous-analytical-mini";manifest["artifacts"]=artifacts;manifest_path.write_bytes(canonical(manifest))
 policy_path=base["envelope_policy_manifest"];policy=json.loads(policy_path.read_text());policy["lineage"]["record_derived_dataset_manifest"]=hashlib.sha256(manifest_path.read_bytes()).hexdigest();policy_path.write_bytes(canonical(policy))
 plan_path=base["resolved_recipe_plan"];plan=json.loads(plan_path.read_text());plan["project"]={"name":"round160-causal-split","owner":"fixture author","purpose":"Prove causal role isolation without training"};plan["recipe"]["mode"]="causal-group-isolated-readiness";without={key:value for key,value in plan.items()if key!="run_id"};plan["run_id"]=hashlib.sha256(canonical(without)).hexdigest()[:16];plan_path.write_bytes(canonical(plan))
 return{"resolved_recipe_plan":plan_path,"record_derived_dataset_manifest":manifest_path,"envelope_policy_manifest":policy_path,"embodiment_manifest":base["embodiment_manifest"]}
if __name__=="__main__":print(json.dumps({key:str(path)for key,path in materialize().items()},indent=2,sort_keys=True))
