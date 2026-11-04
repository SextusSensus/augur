"""Round 177 implementation fixture and adversarial Gauntlet."""
import copy,json,math,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.causal_abstraction_calibration import calibrate,evaluate
from src.contracts import ContractValidationError
from src.empirical_causal_scales import SCHEMA,apply,estimate,validate_estimator
from src.sealed_evaluation import canonical
from src.trajectory_causal_derivation import materialize
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError,OSError):return True
def main():
 subprocess.run([sys.executable,str(ROOT/"experiments"/"materialize_round176_trajectory_derivation_fixture.py")],check=True,capture_output=True);src=ROOT/"examples"/"round176_trajectory_causal_derivation";out=ROOT/"examples"/"round177_empirical_scales"
 if out.exists():shutil.rmtree(out)
 out.mkdir(parents=True);groups=[];noise=[-.002,-.001,.001,.002]
 for i in range(24):groups.append({"group_id":f"repeat-{i:02d}","observations":[{"position_m":[.1*i+n,.05*i-n/2],"velocity_m_s":[.01*i+n*2,-n]} for n in noise]})
 repeats={"schema_version":SCHEMA,"split":"calibration","units":{"position":"m","velocity":"m/s"},"repeat_groups":groups};(out/"repeats.json").write_bytes(canonical(repeats));est=estimate(repeats);(out/"estimator.json").write_bytes(canonical(est))
 for split in ("calibration","heldout"):
  raw=json.loads((src/f"raw_{split}.json").read_text());adapted=apply(raw,est);rp=out/f"raw_{split}.json";dp=out/f"derived_{split}.json";ap=out/f"{split}_derivation.json";rp.write_bytes(canonical(adapted));materialize(rp,dp,ap,split)
 calibrate(out/"derived_calibration.json",out/"policy.json");report=evaluate(out/"derived_heldout.json",out/"policy.json",out/"report.json");g=[]
 g.append(("calibration_only_robust_scales",est["position_scale_m"]>0 and est["velocity_scale_m_s"]>0 and est["authority"]["heldout_reads"]==0))
 g.append(("deterministic_estimator",estimate(repeats)==est and validate_estimator(est)==est))
 rawc=json.loads((out/"raw_calibration.json").read_text());g.append(("same_action_medoid_references",all(set(t["reference_branch_by_action"])=={"safe_push","aggressive_push"} and all(any(b["branch_id"]==r and b["action_id"]==a for b in t["branches"]) for a,r in t["reference_branch_by_action"].items()) for t in rawc["tasks"])))
 g.append(("heldout_pipeline_preserves_decisions",all(report["acceptance"].values()) and report["summary"]["action_agreement"]==1 and report["summary"]["total_hazard_misses"]==0))
 changed=copy.deepcopy(repeats);changed["repeat_groups"][0]["observations"][0]["position_m"][0]+=.01;g.append(("single_outlier_robustness",estimate(changed)["position_scale_m"]==est["position_scale_m"]))
 attacks=[]
 for kind in ("unit","singleton","nan","zero","identity"):
  if kind=="identity":bad=copy.deepcopy(est);bad["position_scale_m"]*=2;attacks.append(reject(lambda b=bad:validate_estimator(b)));continue
  bad=copy.deepcopy(repeats)
  if kind=="unit":bad["units"]["position"]="cm"
  elif kind=="singleton":bad["repeat_groups"][0]["observations"]=bad["repeat_groups"][0]["observations"][:1]
  elif kind=="nan":bad["repeat_groups"][0]["observations"][0]["velocity_m_s"][0]=float("nan")
  else:
   for group in bad["repeat_groups"]:
    for o in group["observations"]:o["position_m"]=[0,0];o["velocity_m_s"]=[0,0]
  attacks.append(reject(lambda b=bad:estimate(b)))
 g.append(("malformed_repeat_and_estimator_refusal",all(attacks)))
 original=json.loads((src/"raw_calibration.json").read_text());scrambled=copy.deepcopy(original)
 for t in scrambled["tasks"]:
  for a in t["reference_branch_by_action"]:t["reference_branch_by_action"][a]=next(b["branch_id"] for b in reversed(t["branches"]) if b["action_id"]==a)
 rediscovered=apply(scrambled,est);g.append(("reference_names_do_not_control_discovery",[t["reference_branch_by_action"] for t in rediscovered["tasks"]]==[t["reference_branch_by_action"] for t in rawc["tasks"]]))
 g.append(("positive_compression_after_empirical_scales",report["summary"]["mean_compression_fraction"]>0))
 g.append(("nongranting_scope",not est["authority"]["simulation_eligible"] and not est["authority"]["hardware_approved"] and report["authority"]["command_executed"] is False))
 ev={"round":177,"title":"Empirical resolution and reference discovery","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"repeat_groups":24,"repeats_per_group":4,"position_scale_m":est["position_scale_m"],"velocity_scale_m_s":est["velocity_scale_m_s"],"heldout_compression_fraction":report["summary"]["mean_compression_fraction"],"heldout_action_agreement":report["summary"]["action_agreement"],"heldout_hazard_misses":report["summary"]["total_hazard_misses"],"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Calibration-only robust scale estimation, deterministic same-action trajectory-medoid discovery, and preserved held-out analytical decisions.","not_demonstrated":"Real sensor noise, learned reference discovery, raw perception, physical validity, or deployment authority."}}
 (ROOT/"data"/"round-177-empirical-resolution-reference-discovery.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
