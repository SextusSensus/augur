"""Round 175 adversarial Gauntlet for leakage-safe threshold calibration."""
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.causal_abstraction_calibration import _id,_summary,calibrate,evaluate,validate_data,validate_policy
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
EX=ROOT/"examples"/"round175_heldout_causal_calibration"
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def reject(fn):
 try:fn();return False
 except (ContractValidationError,OSError,ValueError,TypeError,KeyError):return True
def main():
 subprocess.run([sys.executable,str(ROOT/"experiments"/"materialize_round175_causal_calibration_fixture.py")],check=True,capture_output=True)
 cal=load(EX/"calibration_tasks.json");test=load(EX/"heldout_tasks.json");policy=load(EX/"policy.json");report=load(EX/"heldout_report.json");g=[]
 g.append(("separate_calibration_and_heldout_artifacts",validate_data(cal,"calibration")==cal and validate_data(test,"heldout")==test and policy["calibration_dataset_sha256"]==hashlib.sha256((EX/"calibration_tasks.json").read_bytes()).hexdigest() and "heldout" not in json.dumps(policy["calibration_summary"])))
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/"policy.json";calibrate(EX/"calibration_tasks.json",p);reproduced=p.read_bytes()==(EX/"policy.json").read_bytes()
 g.append(("deterministic_constrained_selection",reproduced and policy["thresholds"]=={"position_resolution_m":.04,"velocity_resolution_m_s":.05,"persistence_resolution":1.0,"risk_retention_threshold":.1}))
 cs=policy["calibration_summary"];g.append(("calibration_constraints_satisfied",cs["mean_compression_fraction"]==.75 and cs["maximum_regret"]<=.01 and cs["total_hazard_misses"]==0 and cs["action_agreement"]==1))
 hs=report["summary"];oracle_actions={x["oracle_action"] for x in hs["tasks"]};g.append(("heldout_action_regime_diversity",oracle_actions=={"safe_push","aggressive_push"}))
 g.append(("heldout_compression_regret_and_safety",all(report["acceptance"].values()) and hs["mean_compression_fraction"]==.75 and hs["action_agreement"]==1 and hs["total_hazard_misses"]==0))
 unsafe=dict(policy["thresholds"]);unsafe["risk_retention_threshold"]=.5;us=_summary(test,unsafe)
 g.append(("risk_ablation_falsifies_safety",us["total_hazard_misses"]==10 and us["action_agreement"]<1 and us["maximum_regret"]>.01))
 mutated=copy.deepcopy(test);mutated["tasks"].reverse()
 with tempfile.TemporaryDirectory() as td:
  mp=Path(td)/"heldout.json";rp=Path(td)/"report.json";mp.write_bytes(canonical(mutated));r=evaluate(mp,EX/"policy.json",rp)
 g.append(("heldout_changes_cannot_change_policy",r["policy_id"]==policy["policy_id"] and r["heldout_dataset_sha256"]!=report["heldout_dataset_sha256"]))
 attacks=[]
 for kind in ("probability","nan","split","policy_hash","authority"):
  if kind in ("policy_hash","authority"):
   bad=copy.deepcopy(policy)
   if kind=="policy_hash":bad["thresholds"]["position_resolution_m"]=.5
   else:bad["authority"]["hardware_approved"]=True;bad["policy_id"]=_id(bad,"policy_id")
   attacks.append(reject(lambda b=bad:validate_policy(b)))
  else:
   bad=copy.deepcopy(test)
   if kind=="probability":bad["tasks"][0]["branches"][0]["probability"]+=.1
   elif kind=="nan":bad["tasks"][0]["branches"][0]["risk"]=float("nan")
   else:bad["split"]="calibration"
   attacks.append(reject(lambda b=bad:validate_data(b,"heldout")))
 g.append(("malformed_and_authority_attacks_refused",all(attacks)))
 g.append(("nongranting_analytical_scope",policy["authority"]["analytical_tasks_only"] and not policy["authority"]["simulation_eligible"] and not policy["authority"]["hardware_approved"] and report["authority"]["command_executed"] is False))
 evidence={"round":175,"title":"Held-out causal abstraction calibration","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"calibration_tasks":12,"heldout_tasks":10,"branches_per_task":12,"selected_thresholds":policy["thresholds"],"heldout_mean_compression_fraction":hs["mean_compression_fraction"],"heldout_maximum_regret":hs["maximum_regret"],"heldout_action_agreement":hs["action_agreement"],"heldout_hazard_misses":hs["total_hazard_misses"],"unsafe_ablation_hazard_misses":us["total_hazard_misses"],"training_calls":0,"command_executions":0,"project_complete":False},"claims":{"demonstrated":"Leakage-safe analytical threshold selection and frozen held-out evaluation with 75% branch compression, action preservation, and zero hazard merges across two oracle-action regimes.","not_demonstrated":"Learned representations, real trajectory calibration, physical stochastic validity, broad optimality, simulation eligibility, or hardware safety."}}
 (ROOT/"data"/"round-175-heldout-causal-abstraction-calibration.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
