#!/usr/bin/env python3
"""Gate-4 bounded motion, covariance growth, confidence decay, and refusal audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from materialize_round634_occlusion_states import POLICY,inspect,materialize
from src.body_conditioned_occlusion_state import propagate_occlusion_state
from src.contracts import ContractValidationError
P=ROOT/"packages/round-634-occlusion-state"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError):return True
 return False
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path);args=ap.parse_args();current=inspect(P);prior=current["prior.json"];occluded=current["occluded.json"];controls={}
 attacks={"horizon_exceeded":lambda a,b,p:b["identity"].update(timestamp_ns=a["identity"]["timestamp_ns"]+p["maximum_horizon_ns"]+1),"stale_time":lambda a,b,p:b["identity"].update(timestamp_ns=a["identity"]["timestamp_ns"]),"cross_session":lambda a,b,p:b["identity"].update(session_id="other"),"negative_process_noise":lambda a,b,p:p.update(position_process_variance_m2_s=-1),"drift_policy_nonfinite":lambda a,b,p:p.update(confidence_decay_per_s=float("nan")),"missing_prior_pose":lambda a,b,p:next(e for e in a["observations"]["entities"] if e["entity_id"]=="object-1").update(pose=None)}
 for name,mut in attacks.items():a=copy.deepcopy(prior);b=copy.deepcopy(occluded);p=copy.deepcopy(POLICY);mut(a,b,p);controls[name+"_refused"]=refused(lambda a=a,b=b,p=p:propagate_occlusion_state(a,b,p))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round634-occlusion-") as td:
  t=Path(td);a=materialize(t/"a");b=materialize(t/"b");deterministic=all((t/"a"/x.name).read_bytes()==(t/"b"/x.name).read_bytes()==(P/x.name).read_bytes() for x in (t/"a").iterdir());damaged=t/"damaged";shutil.copytree(P,damaged);(damaged/"occlusion-state.json").write_text("{}\n");controls["package_tamper_refused"]=refused(lambda:inspect(damaged))
 state=current["occlusion-state.json"];old=next(e for e in prior["observations"]["entities"] if e["entity_id"]=="object-1");new=next(e for e in state["state_envelope"]["observations"]["entities"] if e["entity_id"]=="object-1");h=state["hypotheses"][0];dt=state["elapsed_ns"]/1e9;expected=np.asarray(old["pose"]["position_m"])+np.asarray(old["twist"]["linear_m_s"])*dt
 checks={"occluded_becomes_explicit_estimate":new["lifecycle"]=="estimated" and state["state_envelope"]["snapshot"]["contains_estimates"],"constant_velocity_center_exact":np.allclose(new["pose"]["position_m"],expected,rtol=0,atol=1e-15),"three_motion_hypotheses":{x["id"] for x in h["models"]}=={"static","constant-velocity","bounded-acceleration-set"},"bounded_acceleration_contains_center":np.all(np.asarray(h["models"][2]["lower_position_m"])<=expected) and np.all(expected<=np.asarray(h["models"][2]["upper_position_m"])),"position_covariance_grows":all(a>b for a,b in zip(new["uncertainty"]["position_variance_m2"],old["uncertainty"]["position_variance_m2"])),"velocity_covariance_grows":all(a>b for a,b in zip(new["uncertainty"]["linear_velocity_variance_m2_s2"],old["uncertainty"]["linear_velocity_variance_m2_s2"])),"confidence_decays":0<new["uncertainty"]["confidence"]<old["uncertainty"]["confidence"],"estimate_not_presented_as_observation":not h["presented_as_observation"] and not state["status"]["observations_fabricated"],"prior_physical_properties_preserved":new["physical"]==old["physical"],"horizon_bounded":state["elapsed_ns"]<=POLICY["maximum_horizon_ns"],"all_horizon_identity_policy_attacks_refused":all(controls.values()),"byte_deterministic_package":deterministic,"raw_modalities_absent":state["status"]["raw_modalities_processed"]==[],"no_model_inference_or_training":not state["status"]["model_inference_executed"] and not state["status"]["training_executed"],"no_physical_authority":not state["status"]["physical_execution_authorized"]}
 checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round634.uncertainty-occlusion-state-evidence.v1","status":"pass","seal_gate":4,"seal_gate_closed":True,"state_id":state["state_id"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"raw_modalities_processed":[],"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
