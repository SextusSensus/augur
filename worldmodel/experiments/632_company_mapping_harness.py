#!/usr/bin/env python3
"""Gate-2 configuration-only company mapping audit for Round 632."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_company_mapping import compile_company_mapping,inspect_company_mapping  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402
ARM=ROOT/"examples/round632_company_mapping/arm.json";MOBILE=ROOT/"examples/round632_company_mapping/mobile_manipulator.json"
def refused(call:Callable[[],Any])->bool:
 try:call()
 except ContractValidationError:return True
 return False
def mutate(source:dict[str,Any],path:Path,change)->Path:
 value=copy.deepcopy(source);change(value);path.write_text(json.dumps(value,sort_keys=True)+"\n",encoding="utf-8");return path
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();arm_source=json.loads(ARM.read_text());mobile_source=json.loads(MOBILE.read_text())
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-map-a-") as ar,tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-map-b-") as br:
  a,b=Path(ar),Path(br);arm=compile_company_mapping(ARM,a/"arm");arm_replay=compile_company_mapping(ARM,b/"arm");mobile=compile_company_mapping(MOBILE,a/"mobile");mobile_replay=compile_company_mapping(MOBILE,b/"mobile");persisted_arm=inspect_company_mapping(ROOT/"packages/round-632-arm-company-mapping");persisted_mobile=inspect_company_mapping(ROOT/"packages/round-632-mobile-company-mapping")
  deterministic=arm["mapping_id"]==arm_replay["mapping_id"]==persisted_arm["mapping_id"] and mobile["mapping_id"]==mobile_replay["mapping_id"]==persisted_mobile["mapping_id"] and all((a/k/p.name).read_bytes()==(b/k/p.name).read_bytes()==(ROOT/("packages/round-632-arm-company-mapping" if k=="arm" else "packages/round-632-mobile-company-mapping")/p.name).read_bytes() for k in ("arm","mobile") for p in (a/k).iterdir())
  tampered=a/"tampered";shutil.copytree(a/"arm",tampered);compiled=json.loads((tampered/"compiled_mapping.json").read_text());compiled["action_mask"][31]=True;(tampered/"compiled_mapping.json").write_text(json.dumps(compiled,sort_keys=True)+"\n");manifest=json.loads((tampered/"artifact_manifest.json").read_text());manifest["files"]["compiled_mapping.json"]=hashlib.sha256((tampered/"compiled_mapping.json").read_bytes()).hexdigest();(tampered/"artifact_manifest.json").write_text(json.dumps(manifest,sort_keys=True)+"\n");controls={"rehash_compiled_tamper_refused":refused(lambda:inspect_company_mapping(tampered))}
  cases={
   "capacity":lambda x:x["capacities"].update(action_channels=31),
   "unit":lambda x:x["units"].update(length="cm"),
   "type_collision":lambda x:x["taxonomies"]["body_types"].update(object=1),
   "contact_taxonomy":lambda x:x["taxonomies"]["contact_modes"].update(slip=3),
   "action_index_collision":lambda x:x["action_channels"][1].update(index=0),
   "action_semantic":lambda x:x["action_channels"][0].update(semantic="raw_motor_bytes"),
   "action_frame":lambda x:x["action_channels"][0].update(frame="unspecified"),
   "action_bound":lambda x:x["action_channels"][0].update(lower=100.0),
   "missing_capability":lambda x:x["action_channels"][0].update(required_capability=""),
   "all_actions_disabled":lambda x:[item.update(enabled=False) for item in x["action_channels"]],
   "goal_index_collision":lambda x:x["goal_channels"][1].update(index=0),
   "goal_tolerance":lambda x:x["goal_channels"][0].update(tolerance_min=-1.0),
   "authority":lambda x:x["authority"].update(training_executed=True),
   "capability_identity":lambda x:x.update(capability_manifest_sha256="bad"),
  }
  for name,change in cases.items():controls[name+"_refused"]=refused(lambda name=name,change=change:compile_company_mapping(mutate(arm_source,a/(name+".json"),change),a/(name+"-out")))
  existing=a/"existing";existing.mkdir();controls["existing_output_refused"]=refused(lambda:compile_company_mapping(ARM,existing));controls["path_escape_refused"]=refused(lambda:compile_company_mapping(ARM,ROOT.parent/"round632-mapping-escape"))
  cli=subprocess.run([sys.executable,str(ROOT/"compile_body_conditioned_mapping.py"),"--help"],capture_output=True,text=True)
  checks={"configuration_only_cli_available":cli.returncode==0 and "--config" in cli.stdout and "--output" in cli.stdout,"arm_mapping_valid":arm["embodiment_id"]=="arm","mobile_mapping_valid":mobile["embodiment_id"]=="mobile-manipulator","fixed_capacity_masks":len(arm["action_mask"])==len(mobile["action_mask"])==32 and len(arm["goal_mask"])==len(mobile["goal_mask"])==16,"materially_different_action_population":arm["enabled_action_channels"]==3 and mobile["enabled_action_channels"]==5 and arm["action_mask"]!=mobile["action_mask"],"materially_different_goal_population":arm["enabled_goal_channels"]==3 and mobile["enabled_goal_channels"]==4 and arm["goal_mask"]!=mobile["goal_mask"],"relocation_and_persistent_package_deterministic":deterministic,"distinct_mapping_identities":arm["mapping_id"]!=mobile["mapping_id"],"no_training_or_physical_authority":all(not x["status"]["training_executed"] and not x["status"]["physical_execution_authorized"] for x in (arm,mobile)),"all_collision_semantic_unit_authority_controls_refused":all(controls.values())}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round632.company-mapping-evidence.v1","status":"pass","seal_gate":2,"seal_gate_closed":True,"mapping_ids":{"arm":arm["mapping_id"],"mobile_manipulator":mobile["mapping_id"]},"enabled_channels":{"arm":{"action":3,"goal":3},"mobile_manipulator":{"action":5,"goal":4}},"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
 result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
