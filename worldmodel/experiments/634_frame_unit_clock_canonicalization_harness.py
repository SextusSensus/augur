#!/usr/bin/env python3
"""Gate-2 rigid-frame, SI-unit, clock, quaternion, and covariance audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from materialize_round634_canonical_observations import inspect,materialize
from materialize_round634_observation_envelopes import inspect as inspect_source
from src.body_conditioned_observation_canonicalization import canonicalize_provider_observation
from src.contracts import ContractValidationError
P=ROOT/"packages/round-634-canonical-observations";SOURCE=ROOT/"packages/round-634-structured-observation-envelopes"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError):return True
 return False
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path);args=ap.parse_args();current=inspect(P);base=current["requests"][0];controls={}
 attacks={"unsupported_length_unit":lambda x:x["raw"]["units"].update(length="inch"),"unit_field_missing":lambda x:x["raw"]["units"].pop("mass"),"identity_frame_mismatch":lambda x:x["raw"]["identity"].update(frame_id="other"),"transform_target_mismatch":lambda x:x["transform"].update(target_frame_id="map"),"nonunit_frame_quaternion":lambda x:x["transform"].update(rotation_xyzw=[0,0,0,2]),"clock_unit_mismatch":lambda x:x["clock"].update(source_time_unit="ms"),"clock_drift_over_bound":lambda x:x["clock"].update(drift_ppm=101.0),"fractional_nanosecond":lambda x:x["clock"].update(offset_ns=0.5),"future_source_after_correction":lambda x:x["raw"]["sources"][0].update(timestamp_ns=x["raw"]["identity"]["timestamp_ns"]+1),"nonfinite_translation":lambda x:x["transform"].update(translation_m=[float("nan"),0,0])}
 for name,mutate in attacks.items():bad=copy.deepcopy(base);mutate(bad);controls[name+"_refused"]=refused(lambda b=bad:canonicalize_provider_observation(b))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round634-canonical-") as td:
  t=Path(td);a=materialize(t/"a");b=materialize(t/"b");deterministic=all((t/"a"/x.name).read_bytes()==(t/"b"/x.name).read_bytes()==(P/x.name).read_bytes() for x in (t/"a").iterdir());damaged=t/"damaged";shutil.copytree(P,damaged);(damaged/"canonical-envelopes.jsonl").write_text("{}\n");controls["package_tamper_refused"]=refused(lambda:inspect(damaged))
 source=inspect_source(SOURCE)["envelopes"];out=current["outputs"]
 def close(path):
  return all(np.allclose(np.asarray(a["observations"]["entities"][i][path[0]][path[1]]),np.asarray(b["observations"]["entities"][i][path[0]][path[1]]),rtol=0,atol=1e-12) for a,b in zip(source,out) for i in range(len(a["observations"]["entities"])))
 checks={"four_nontrivial_requests":len(out)==4,"all_outputs_world_frame":all(x["identity"]["frame_id"]=="world" and all(s["frame_id"]=="world" for s in x["sources"]) for x in out),"all_outputs_canonical_si":all(x["units"]["length"]=="m" and x["units"]["angle"]=="rad" for x in out),"positions_reconstruct":close(("pose","position_m")),"orientations_reconstruct":close(("pose","orientation_xyzw")),"linear_velocities_reconstruct":close(("twist","linear_m_s")),"angular_velocities_reconstruct":close(("twist","angular_rad_s")),"physical_parameters_reconstruct":all(np.allclose([e["physical"]["mass_kg"] for e in a["observations"]["entities"]],[e["physical"]["mass_kg"] for e in b["observations"]["entities"]],atol=1e-12) for a,b in zip(source,out)),"clock_offset_reconstructs_exact_ns":all(a["identity"]["timestamp_ns"]==b["identity"]["timestamp_ns"] for a,b in zip(source,out)),"contact_points_normals_forces_reconstruct":all(np.allclose(a["observations"]["contacts"][0]["point_m"],b["observations"]["contacts"][0]["point_m"],atol=1e-12) and np.allclose(a["observations"]["contacts"][0]["normal_unit"],b["observations"]["contacts"][0]["normal_unit"],atol=1e-12) and abs(a["observations"]["contacts"][0]["normal_force_n"]-b["observations"]["contacts"][0]["normal_force_n"])<1e-12 for a,b in zip(source,out)),"goal_targets_reconstruct":all(np.allclose(a["observations"]["goals"][0]["target"],b["observations"]["goals"][0]["target"],atol=1e-12) for a,b in zip(source,out)),"covariances_finite_nonnegative":all(all(v>=0 and np.isfinite(v) for e in x["observations"]["entities"] for k,vv in e["uncertainty"].items() if isinstance(vv,list) for v in vv) for x in out),"source_receipts_preserved":all(a["sources"][0]["receipt"]==b["sources"][0]["receipt"] for a,b in zip(source,out)),"all_transform_unit_clock_attacks_refused":all(controls.values()),"byte_deterministic_package":deterministic,"no_training_inference_or_authority":all(not any(x["authority"][k] for k in ("training_executed","model_inference_executed","simulation_eligible","hardware_approved","execution_authorized")) for x in out)}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round634.frame-unit-clock-canonicalization-evidence.v1","status":"pass","seal_gate":2,"seal_gate_closed":True,"canonical_envelope_ids":current["manifest"]["canonical_envelope_ids"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"raw_modalities_processed":[],"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
