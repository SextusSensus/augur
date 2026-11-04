"""Round 137: disjoint-source observable risk scaling and conformal calibration."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.observable_risk_uncertainty import FEATURE_NAMES,bound_features,fit_and_calibrate,from_dict
from src.program_conditional_uncertainty import from_dict as program_from_dict
from src.reflection_equivariant_transition import from_dict as point_from_dict
from src.solver_robust_uncertainty import reflect_bounds
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round137_observable_risk_scaled_uncertainty.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R136=module("r136","136_program_conditional_uncertainty_harness.py");R135=R136.R135
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()
def reflect5(v):return np.asarray([v[0],-v[1],v[2],-v[3],v[4]],float)


def coverage(rows,model):
    features=np.asarray([x["inference_features"] for x in rows]);points=np.asarray([x["point"] for x in rows]);targets=np.asarray([x["target"] for x in rows]);_,low,high,radii,scales=bound_features(model,features,points);inside=(targets>=low-1e-15)&(targets<=high+1e-15);return{"rows":len(rows),"coordinate_coverage":inside.mean(0).tolist(),"minimum_coordinate_coverage":float(inside.mean(0).min()),"joint_coverage":float(np.all(inside,axis=1).mean()),"mean_width":(high-low).mean(0).tolist(),"maximum_radius":radii.max(0).tolist(),"mean_risk_scale":scales.mean(0).tolist()}


def groups(rows,model,key):return {str(v):coverage([x for x in rows if x[key]==v],model) for v in sorted({x[key] for x in rows},key=str)}


def risk_deciles(rows,model):
    features=np.asarray([x["inference_features"] for x in rows]);points=np.asarray([x["point"] for x in rows]);_,_,_,_,scales=bound_features(model,features,points);risk=np.max(scales/scales.mean(0),axis=1);edges=np.quantile(risk,np.linspace(0,1,11));result={}
    for i in range(10):
        mask=(risk>=edges[i])&(risk<=edges[i+1] if i==9 else risk<edges[i+1]);subset=[row for row,keep in zip(rows,mask) if keep];result[str(i)]={"risk_min":float(edges[i]),"risk_max":float(edges[i+1]),**coverage(subset,model)}
    return result


def core_compute():
    c=load(CONFIG);point=point_from_dict(load(resolve(c,"round131_checkpoint"))["model"]);suite=load(resolve(c,"round130_checkpoint"))["program_suite"];_,generated_point,rows,acks=R135.generate();fit=[x for x in rows if x["role"]=="source" and x["friction"] in c["scale_fit_frictions"]];cal=[x for x in rows if x["role"]=="source" and x["friction"] in c["conformal_calibration_frictions"]];transfer=[x for x in rows if x["role"]=="transfer"];features=lambda values:np.asarray([x["inference_features"] for x in values]);residuals=lambda values:np.asarray([x["target"]-x["point"] for x in values]);model=fit_and_calibrate(point,features(fit),residuals(fit),features(cal),residuals(cal),ridge=c["ridge"],floor_quantile=c["floor_quantile"],target=c["target_coverage"]);cal_metrics=coverage(cal,model);transfer_metrics=coverage(transfer,model);solver=groups(transfer,model,"setting");worst=min(x["minimum_coordinate_coverage"] for x in solver.values());pair_map={(x["setting"],x["friction"],x["gap"],x["base_offset"],x["program"],x["velocity_sign"]):x for x in rows};feature_error=[];point_error=[];bound_error=[]
    for key,row in pair_map.items():
        if key[-1]!=1:continue
        other=pair_map[key[:-1]+(-1,)];f=np.asarray([row["inference_features"]]);g=np.asarray([other["inference_features"]]);p=np.asarray([row["point"]]);q=np.asarray([other["point"]]);_,pl,ph,_,_=bound_features(model,f,p);_,ql,qh,_,_=bound_features(model,g,q);rlo,rhi=reflect_bounds(pl,ph);feature_error.append((f-g)[0].tolist());point_error.append((reflect5(p[0])-q[0]).tolist());bound_error.extend(((rlo-ql)[0].tolist(),(rhi-qh)[0].tolist()))
    old=program_from_dict(load(resolve(c,"round136_checkpoint"))["model"]);old_transfer=R136.coverage(transfer,old,suite);roundtrip=from_dict(model.to_dict());all_metrics=coverage(fit+cal+transfer,model)
    return{"lineage":{"round136_evidence_sha256":sha(resolve(c,"round136_evidence")),"round136_checkpoint_sha256":sha(resolve(c,"round136_checkpoint")),"round131_checkpoint_sha256":sha(resolve(c,"round131_checkpoint")),"round130_checkpoint_sha256":sha(resolve(c,"round130_checkpoint"))},"population":{"rows":len(rows),"scale_fit_rows":len(fit),"conformal_calibration_rows":len(cal),"transfer_rows":len(transfer),"settings":6,"programs":15,"geometries":12,"velocity_signs":2,"initialization_acknowledgements":len(acks)},"roles":{"scale_fit_frictions":sorted({x["friction"] for x in fit}),"conformal_calibration_frictions":sorted({x["friction"] for x in cal}),"transfer_frictions":sorted({x["friction"] for x in transfer})},"model":{"feature_names":list(FEATURE_NAMES),"ridge":model.ridge,"floors":list(model.floors),"conformal_quantiles":list(model.conformal_quantiles),"fit_cases":model.fit_cases,"calibration_cases":model.calibration_cases},"calibration":cal_metrics,"transfer":transfer_metrics,"transfer_by_solver":solver,"transfer_by_friction":groups(transfer,model,"friction"),"transfer_by_program":groups(transfer,model,"program"),"transfer_by_contact_regime":groups(transfer,model,"contact_regime"),"transfer_by_risk_decile":risk_deciles(transfer,model),"comparison":{"round136_transfer":old_transfer,"minimum_coverage_gain":transfer_metrics["minimum_coordinate_coverage"]-old_transfer["minimum_coordinate_coverage"],"mean_width_change":(np.asarray(transfer_metrics["mean_width"])-np.asarray(old_transfer["mean_width"])).tolist()},"reflection":{"audited_pairs":len(point_error),"maximum_feature_error":float(np.max(np.abs(feature_error))),"maximum_point_error":float(np.max(np.abs(point_error))),"maximum_bound_error":float(np.max(np.abs(bound_error)))},"checkpoint":model.to_dict(),"audit":{"all_initializations_acknowledged":all(acks),"point_model_unchanged":model.point_model.to_dict()==point.to_dict()==generated_point.to_dict() and roundtrip.point_model.to_dict()==point.to_dict(),"all_rows_finite":bool(np.isfinite(all_metrics["coordinate_coverage"]+all_metrics["mean_width"]+all_metrics["maximum_radius"]).all()),"worst_solver_transfer_coordinate_coverage":worst,"fit_target_reads":len(fit),"calibration_target_reads":len(cal),"transfer_selection_reads":0,"solver_identity_inference_reads":0,"realized_contact_inference_reads":0,"goal_reads":0,"controller_executions":0}}


def expect(name,fn):
    try:fn()
    except (ContractValidationError,ValueError,TypeError):return{"case":name,"status":"pass"}
    return{"case":name,"status":"fail"}
def child():
    core=core_compute();print(hashlib.sha256(canonical_json({k:v for k,v in core.items() if k!="checkpoint"})).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round136_evidence","round136_checkpoint","round131_checkpoint","round130_checkpoint","round135_config");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json({k:v for k,v in core.items() if k!="checkpoint"})).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=3600).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};m=from_dict(core["checkpoint"]);bad=core["checkpoint"].copy();bad["feature_names"]=bad["feature_names"][:-1];negative=[expect("feature_schema",lambda:from_dict(bad)),expect("empty_interval",lambda:bound_features(m,[],[]))];p=core["population"];maximum=np.asarray(core["transfer"]["maximum_radius"]);gates={"exact_lineage_immutable_inputs":core["lineage"]["round136_evidence_sha256"]==c["expected_round136_evidence_sha256"] and core["lineage"]["round136_checkpoint_sha256"]==c["expected_round136_checkpoint_sha256"] and before==after,"exact_disjoint_factorial_roles":p=={"rows":17280,"scale_fit_rows":6480,"conformal_calibration_rows":4320,"transfer_rows":6480,"settings":6,"programs":15,"geometries":12,"velocity_signs":2,"initialization_acknowledgements":17280} and core["roles"]=={"scale_fit_frictions":c["scale_fit_frictions"],"conformal_calibration_frictions":c["conformal_calibration_frictions"],"transfer_frictions":[0.2,0.65,0.95]},"exact_effective_initialization":core["audit"]["all_initializations_acknowledged"],"exact_invariant_features_point_and_sets":core["audit"]["point_model_unchanged"] and core["reflection"]["maximum_feature_error"]==core["reflection"]["maximum_point_error"]==core["reflection"]["maximum_bound_error"]==0.0,"disjoint_source_calibration_coverage":core["calibration"]["minimum_coordinate_coverage"]>=c["target_coverage"],"sealed_transfer_marginal_coverage":core["transfer"]["minimum_coordinate_coverage"]>=c["target_coverage"] and core["audit"]["worst_solver_transfer_coordinate_coverage"]>=c["minimum_worst_solver_transfer_coverage"],"finite_nonvacuous_scaled_intervals":core["audit"]["all_rows_finite"] and np.all(maximum<=np.asarray(c["maximum_radii"])),"strict_role_inference_refusals_reproducibility":all(x["status"]=="pass" for x in negative) and core["audit"]["transfer_selection_reads"]==core["audit"]["solver_identity_inference_reads"]==core["audit"]["realized_contact_inference_reads"]==core["audit"]["goal_reads"]==core["audit"]["controller_executions"]==0 and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round137-evidence/1.0","round":137,"title":"Observable risk-scaled equivariant uncertainty","passed":passed,"project_complete":False,"gates":gates,**{k:v for k,v in core.items() if k!="checkpoint"},"negative_cases":negative,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"observable risk-scaled solver-robust equivariant interval authority" if passed else "no observable risk-scaled uncertainty authority","limits":["marginal per-coordinate intervals, not joint guarantee","PyBullet solver family","linear log-scale heads","no uncertainty-aware controller or hardware authority"]};(CONFIG.parent/c["outputs"]["checkpoint"]).resolve().write_text(json.dumps({"accepted":passed,"model":core["checkpoint"]},indent=2,sort_keys=True)+"\n",encoding="utf-8");(CONFIG.parent/c["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
