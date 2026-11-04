"""Round 180 fixture and adversarial uncertainty-propagation Gauntlet."""
import copy,json,math,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
from src.uncertain_causal_persistence import analyze
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 subprocess.run([sys.executable,str(ROOT/"experiments"/"177_empirical_resolution_reference_discovery_harness.py")],check=True,capture_output=True);ex=ROOT/"examples"/"round177_empirical_scales";derived=json.loads((ex/"derived_heldout.json").read_text());est=json.loads((ex/"estimator.json").read_text());policy=json.loads((ex/"policy.json").read_text());u={"position_uncertainty_m":.0001,"velocity_uncertainty_m_s":.0002};report=analyze(derived,est,policy,u);g=[]
 expected=2*u["position_uncertainty_m"]/est["position_scale_m"]+2*u["velocity_uncertainty_m_s"]/est["velocity_scale_m_s"];g.append(("dimensionless_triangle_bound_exact",abs(report["persistence_error_bound"]-expected)<1e-15))
 g.append(("all_intervals_contain_estimate",all(x["persistence_interval"][0]<=x["persistence_estimate"]<=x["persistence_interval"][1] for x in report["branches"])))
 g.append(("boundary_crossings_retained",report["summary"]["bin_boundary_crossings"]>0 and all(x["disposition"]=="retain_distinct" for x in report["branches"] if not x["bin_stable"])))
 g.append(("hazards_always_retained",report["summary"]["risk_retained"]==10 and all(x["disposition"]=="retain_distinct" for x in report["branches"] if x["risk_or_irreversibility_retained"])))
 g.append(("stable_safe_branches_merge_eligible",report["summary"]["merge_eligible"]>0 and all(x["bin_stable"] and not x["risk_or_irreversibility_retained"] for x in report["branches"] if x["disposition"]=="merge_eligible")))
 wider=analyze(derived,est,policy,{"position_uncertainty_m":.0003,"velocity_uncertainty_m_s":.0006});g.append(("larger_uncertainty_never_increases_merge_eligibility",wider["summary"]["merge_eligible"]<=report["summary"]["merge_eligible"]))
 midpoint_unsafe=sum(1 for x in report["branches"] if x["lower_bin"]!=x["upper_bin"]);g.append(("midpoint_only_rule_exposed",midpoint_unsafe==report["summary"]["bin_boundary_crossings"] and midpoint_unsafe>0))
 attacks=[]
 for bad in ({"position_uncertainty_m":0,"velocity_uncertainty_m_s":.1},{"position_uncertainty_m":float("nan"),"velocity_uncertainty_m_s":.1},{"position_uncertainty_m":.1}):attacks.append(reject(lambda b=bad:analyze(derived,est,policy,b)))
 g.append(("invalid_uncertainty_refused",all(attacks)))
 g.append(("deterministic_nongranting_scope",analyze(derived,est,policy,u)==report and not report["authority"]["physical_uncertainty_validated"] and not report["authority"]["hardware_approved"]))
 ev={"round":180,"title":"Uncertainty-aware causal persistence","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{**report["summary"],"gates_passed":sum(v for _,v in g),"gates_total":len(g),"persistence_error_bound":report["persistence_error_bound"],"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Dimensionless calibration-uncertainty propagation, interval-safe persistence bins, conservative boundary retention, risk retention, and monotonic response to wider uncertainty.","not_demonstrated":"Empirically valid error bounds, correlated sensor-error modeling, learned uncertainty, physical validity, or deployment authority."}}
 (ROOT/"data"/"round-180-uncertainty-aware-causal-persistence.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
