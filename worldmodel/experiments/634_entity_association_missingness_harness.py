#!/usr/bin/env python3
"""Gate-3 evidence association, missingness, ambiguity, and capacity audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from materialize_round634_entity_associations import inspect,materialize
from src.body_conditioned_entity_association import associate_entities
from src.contracts import ContractValidationError
P=ROOT/"packages/round-634-entity-associations"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError):return True
 return False
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path);args=ap.parse_args();current=inspect(P);associated=current["requests"][0];missing=current["requests"][1];controls={}
 attacks={"ambiguous_prior":lambda x:x["associations"].append({**copy.deepcopy(x["associations"][0]),"current_entity_id":"detection-object"}),"ambiguous_current":lambda x:x["associations"].append({**copy.deepcopy(x["associations"][1]),"prior_entity_id":"robot-base"}),"type_mismatch":lambda x:x["associations"][1].update(type_match=False),"distance_gate":lambda x:x["associations"][1].update(distance_m=1.0),"unknown_evidence":lambda x:x["associations"][1].update(evidence_type="appearance-only"),"missing_declaration_absent":lambda x:x.update(missingness=[]),"association_missing_overlap":lambda x:x["missingness"].append({"prior_entity_id":"robot-base","state":"occluded","reason":"bad","evidence_receipt":"0"*64}),"unknown_missing_state":lambda x:x["missingness"][0].update(state="gone"),"cross_session":lambda x:x["current"]["identity"].update(session_id="other"),"stale_sequence":lambda x:x["current"]["identity"].update(sequence=x["prior"]["identity"]["sequence"]),"entity_capacity":lambda x:x["capacity"].update(entities=1)}
 for name,mut in attacks.items():base=copy.deepcopy(missing if "missing" in name or name in {"cross_session","stale_sequence","entity_capacity"} else associated);mut(base);controls[name+"_refused"]=refused(lambda b=base:associate_entities(b))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round634-association-") as td:
  t=Path(td);a=materialize(t/"a");b=materialize(t/"b");deterministic=all((t/"a"/x.name).read_bytes()==(t/"b"/x.name).read_bytes()==(P/x.name).read_bytes() for x in (t/"a").iterdir());damaged=t/"damaged";shutil.copytree(P,damaged);(damaged/"associated-envelopes.jsonl").write_text("{}\n");controls["package_tamper_refused"]=refused(lambda:inspect(damaged))
 results=current["results"];states=[next(e for e in x["observations"]["entities"] if e["entity_id"]=="object-1")["lifecycle"] for x in results]
 checks={"stable_identity_recovered":all(any(e["entity_id"]=="object-1" for e in x["observations"]["entities"]) for x in results),"association_renames_all_references":results[0]["observations"]["joints"][0]["child_entity_id"]==results[0]["observations"]["contacts"][0]["entity_b"]==results[0]["observations"]["goals"][0]["entity_id"]=="object-1","observed_occluded_unknown_deleted_distinct":states==["observed","occluded","unknown","deleted"],"missing_states_have_no_invented_pose":all(next(e for e in x["observations"]["entities"] if e["entity_id"]=="object-1")["pose"] is None for x in results[1:]),"missing_states_zero_confidence":all(next(e for e in x["observations"]["entities"] if e["entity_id"]=="object-1")["uncertainty"]["confidence"]==0 for x in results[1:]),"occlusion_status_exact":results[1]["snapshot"]["contains_occlusions"] and all(not x["snapshot"]["contains_occlusions"] for x in (results[0],results[2],results[3])),"identity_time_advances":all(x["identity"]["sequence"]>r["prior"]["identity"]["sequence"] and x["identity"]["timestamp_ns"]>r["prior"]["identity"]["timestamp_ns"] for x,r in zip(results,current["requests"])),"capacity_declared":all(r["capacity"]=={"entities":16,"joints":32,"contacts":32,"goals":16} for r in current["requests"]),"all_ambiguity_missingness_identity_capacity_attacks_refused":all(controls.values()),"byte_deterministic_package":deterministic,"raw_modalities_absent":all(not x["snapshot"]["raw_modalities_included"] for x in results),"no_model_inference":all(not x["authority"]["model_inference_executed"] for x in results),"no_training":all(not x["authority"]["training_executed"] for x in results),"no_physical_authority":all(not x["authority"]["execution_authorized"] for x in results),"four_scenarios":len(results)==4}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round634.entity-association-missingness-evidence.v1","status":"pass","seal_gate":3,"seal_gate_closed":True,"result_ids":current["manifest"]["result_ids"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"raw_modalities_processed":[],"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
