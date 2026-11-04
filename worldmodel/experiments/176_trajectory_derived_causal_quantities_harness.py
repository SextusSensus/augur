"""Round 176 Gauntlet for raw trajectory causal derivation."""
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.trajectory_causal_derivation import derive,materialize,validate
from src.sealed_evaluation import canonical
EX=ROOT/"examples"/"round176_trajectory_causal_derivation"
def load(p):return json.loads(p.read_text())
def reject(fn):
 try:fn();return False
 except (ContractValidationError,OSError,ValueError,TypeError,KeyError):return True
def main():
 subprocess.run([sys.executable,str(ROOT/"experiments"/"materialize_round176_trajectory_derivation_fixture.py")],check=True,capture_output=True)
 rawc=load(EX/"raw_calibration.json");rawh=load(EX/"raw_heldout.json");dc=load(EX/"derived_calibration.json");dh=load(EX/"derived_heldout.json");cr=load(EX/"calibration_derivation_report.json");hr=load(EX/"heldout_derivation_report.json");report=load(EX/"heldout_report.json");policy=load(EX/"policy.json");g=[]
 g.append(("strict_dimensioned_raw_contract",validate(rawc,"calibration")==rawc and rawc["units"]=={"position":"m","velocity":"m/s","time":"s"}))
 g.append(("terminal_state_derived_exactly",all(b["terminal_position_m"]==next(x for x in next(t for t in rawc["tasks"] if t["task_id"]==task["task_id"])["branches"] if x["branch_id"]==b["branch_id"])["rollout"][-1]["position_m"] for task in dc["tasks"] for b in task["branches"])))
 hazards=[b for t in dh["tasks"] for b in t["branches"] if b["risk"]>=dh["true_hazard_threshold"]];g.append(("risk_derived_from_trajectory_constraints",len(hazards)==10 and all(abs(b["risk"]-(.12 if int(b["branch_id"][1:3])%2==0 else .19))<1e-12 for b in hazards)))
 refs=[]
 for t in dc["tasks"]:
  rawt=next(x for x in rawc["tasks"] if x["task_id"]==t["task_id"])
  refs.extend(next(b for b in t["branches"] if b["branch_id"]==rid)["causal_persistence"] for rid in rawt["reference_branch_by_action"].values())
 g.append(("reference_persistence_is_zero",all(x==0 for x in refs)))
 g.append(("split_isolated_hash_lineage",cr["raw_sha256"]==hashlib.sha256((EX/"raw_calibration.json").read_bytes()).hexdigest() and hr["raw_sha256"]==hashlib.sha256((EX/"raw_heldout.json").read_bytes()).hexdigest() and cr["raw_sha256"]!=hr["raw_sha256"] and policy["calibration_dataset_sha256"]==cr["derived_sha256"]))
 s=report["summary"];g.append(("derived_heldout_decision_preservation",s["action_agreement"]==1 and s["maximum_regret"]==0 and s["total_hazard_misses"]==0 and s["mean_compression_fraction"]>0.7))
 attacks=[]
 for kind in ("unit","reference","depth","probability","nan"):
  bad=copy.deepcopy(rawh)
  if kind=="unit":bad["units"]["position"]="cm"
  elif kind=="reference":bad["tasks"][0]["reference_branch_by_action"]["safe_push"]="missing"
  elif kind=="depth":bad["tasks"][0]["branches"][0]["rollout"].pop()
  elif kind=="probability":bad["tasks"][0]["branches"][0]["probability"]+=.1
  else:bad["tasks"][0]["branches"][0]["rollout"][0]["position_m"][0]=float("nan")
  attacks.append(reject(lambda b=bad:derive(b,"heldout")))
 g.append(("malformed_trajectory_attacks_refused",all(attacks)))
 with tempfile.TemporaryDirectory() as td:
  out=Path(td)/"d.json";rep=Path(td)/"r.json";materialize(EX/"raw_calibration.json",out,rep,"calibration");stable=out.read_bytes()==(EX/"derived_calibration.json").read_bytes();overwrite=reject(lambda:materialize(EX/"raw_calibration.json",out,rep,"calibration"))
 g.append(("deterministic_and_no_overwrite",stable and overwrite))
 g.append(("nongranting_no_training_scope",cr["authority"]=={"derived_without_training":True,"other_split_read":False,"simulation_eligible":False,"hardware_approved":False} and report["authority"]["command_executed"] is False))
 ev={"round":176,"title":"Trajectory-derived causal quantities","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"calibration_trajectories":sum(len(t["branches"]) for t in rawc["tasks"]),"heldout_trajectories":sum(len(t["branches"]) for t in rawh["tasks"]),"steps_per_trajectory":4,"heldout_compression_fraction":s["mean_compression_fraction"],"heldout_action_agreement":s["action_agreement"],"heldout_hazard_misses":s["total_hazard_misses"],"training_calls":0,"command_executions":0,"project_complete":False},"claims":{"demonstrated":"Deterministic derivation of terminal state, discounted causal persistence, and expected constraint risk from separate raw structured trajectory artifacts, followed by leakage-safe calibration and held-out decisions.","not_demonstrated":"Raw sensor perception, learned causal attribution, empirical noise scales, real physics, simulation eligibility, or hardware safety."}}
 (ROOT/"data"/"round-176-trajectory-derived-causal-quantities.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
