"""Round 174 adversarial Gauntlet for causal abstraction and physics."""
import copy,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.multi_horizon_causal_abstraction import _identity,analyze,run,validate
from src.sealed_evaluation import canonical
EX=ROOT/"examples"/"round174_multi_horizon_causal_abstraction"
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def reid(x):x["branch_set_id"]=_identity(x,"branch_set_id");return x
def reject(fn):
    try:fn();return False
    except (ContractValidationError,ValueError,TypeError,KeyError):return True
def class_of(report,name):return next(c for c in report["abstraction"]["equivalence_classes"] if name in c["members"])
def main():
    subprocess.run([sys.executable,str(ROOT/"experiments"/"materialize_round174_causal_abstraction_fixture.py")],check=True,capture_output=True)
    source=load(EX/"branch_set.json");report=load(EX/"report.json");g=[]
    g.append(("dimensioned_contract_and_identity",validate(source)==source and source["units"]=={"mass":"kg","position":"m","velocity":"m/s","time":"s","impulse":"N*s"}))
    obligations=report["proof_obligations"];g.append(("equivalence_relation_axioms",obligations=={"reflexive":True,"symmetric":True,"transitive":True}))
    merged=class_of(report,"baseline")["members"];g.append(("reconvergent_microbranches_merge",merged==["baseline","micro_reconvergent_a","micro_reconvergent_b"]))
    persistent=class_of(report,"persistent_progress");g.append(("persistent_goal_relevant_branch_retained",persistent["members"]==["persistent_progress"] and report["abstraction"]["branch_summaries"]["persistent_progress"]["metrics"]["causal_persistence"]>1))
    hazard=class_of(report,"rare_irreversible_hazard");hazard_metric=report["abstraction"]["branch_summaries"]["rare_irreversible_hazard"]["metrics"]["maximum_expected_constraint_cost"]
    g.append(("rare_high_impact_branch_retained",hazard["members"]==["rare_irreversible_hazard"] and hazard_metric>=source["thresholds"]["risk_retention_threshold"]))
    attacks=[]
    for kind in ("momentum","position","unit","mass","probability","identity","nan"):
        bad=copy.deepcopy(source)
        if kind=="momentum":bad["branches"][0]["rollout"][0]["net_impulse_n_s"][0]=1
        elif kind=="position":bad["branches"][0]["rollout"][0]["position_m"][0]=1
        elif kind=="unit":bad["units"]["impulse"]="N"
        elif kind=="mass":bad["initial_state"]["mass_kg"]=-1
        elif kind=="probability":bad["branches"][0]["probability"]+=.1
        elif kind=="identity":bad["goal"]["target_position_m"][0]=.5
        else:bad["branches"][0]["rollout"][0]["velocity_m_s"][0]=float("nan")
        if kind!="identity":reid(bad)
        attacks.append(reject(lambda b=bad:analyze(b)))
    g.append(("physics_dimension_and_integrity_attacks_refused",all(attacks)))
    fine=copy.deepcopy(source);fine["thresholds"]["position_resolution_m"]=.0001;fine["thresholds"]["velocity_resolution_m_s"]=.001;reid(fine);fine_report=analyze(fine)
    g.append(("resolution_ablation_increases_distinctions",len(fine_report["abstraction"]["equivalence_classes"])>len(report["abstraction"]["equivalence_classes"])))
    pruned=copy.deepcopy(source);rare=next(x for x in pruned["branches"] if x["branch_id"]=="rare_irreversible_hazard");rare["irreversible"]=False;pruned["thresholds"]["risk_retention_threshold"]=1.0;reid(pruned);pruned_report=analyze(pruned)
    g.append(("risk_ablation_exposes_unsafe_merge",class_of(pruned_report,"rare_irreversible_hazard")["class_id"]==class_of(pruned_report,"baseline")["class_id"]))
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/"report.json";rep=run(EX/"branch_set.json",out);stable=out.read_bytes()==(EX/"report.json").read_bytes();overwrite=reject(lambda:run(EX/"branch_set.json",out))
    auth=report["authority"];g.append(("deterministic_nongranting_analysis",stable and overwrite and auth=={"analytical_fixture_only":True,"thresholds_empirically_validated":False,"training_started":False,"command_executed":False,"simulation_eligible":False,"hardware_approved":False}))
    evidence={"round":174,"title":"Multi-horizon causal abstraction","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"branches":len(source["branches"]),"operational_equivalence_classes":len(report["abstraction"]["equivalence_classes"]),"merged_reconvergent_branches":len(merged),"rare_expected_constraint_cost":hazard_metric,"physics_attacks_rejected":sum(attacks),"physics_attacks_total":len(attacks),"training_calls":0,"command_executions":0,"project_complete":False},"claims":{"demonstrated":"A dimensioned, deterministic abstraction map satisfying equivalence axioms; reconvergent merging; persistent and rare-risk retention; and fail-closed Newtonian consistency checks.","not_demonstrated":"Empirically correct thresholds, learned abstractions, stochastic physical validity, broad task optimality, simulation authority, or hardware safety."}}
    (ROOT/"data"/"round-174-multi-horizon-causal-abstraction.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
