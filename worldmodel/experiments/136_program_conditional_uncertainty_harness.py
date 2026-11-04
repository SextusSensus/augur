"""Round 136: reflection-orbit program-conditional conformal uncertainty."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.program_conditional_uncertainty import bound_action_programs,calibrate,from_dict
from src.reflection_equivariant_transition import from_dict as point_from_dict
from src.solver_robust_uncertainty import bound_points,from_dict as global_from_dict,reflect_bounds
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round136_program_conditional_uncertainty.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R135=module("r135","135_solver_robust_uncertainty_harness.py")
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()
def reflect5(v):return np.asarray([v[0],-v[1],v[2],-v[3],v[4]],float)


def executed(c130,row):
    name=row["program"] if row["velocity_sign"]>0 else c130["reflection_map"][row["program"]];return c130["sequences"][name],name


def coverage(rows,model,suite):
    actions=[executed(suite,x)[0] for x in rows];points=np.asarray([x["point"] for x in rows]);targets=np.asarray([x["target"] for x in rows]);_,low,high=bound_action_programs(model,actions,points);inside=(targets>=low-1e-15)&(targets<=high+1e-15);return{"rows":len(rows),"coordinate_coverage":inside.mean(0).tolist(),"minimum_coordinate_coverage":float(inside.mean(0).min()),"joint_coverage":float(np.all(inside,axis=1).mean()),"mean_width":(high-low).mean(0).tolist()}


def groups(rows,model,suite,key):return {str(v):coverage([x for x in rows if x[key]==v],model,suite) for v in sorted({x[key] for x in rows},key=str)}


def core_compute():
    c=load(CONFIG);source_config=load(resolve(c,"round135_config"));point=point_from_dict(load(resolve(c,"round131_checkpoint"))["model"]);suite=load(resolve(c,"round130_checkpoint"))["program_suite"];_,generated_point,rows,acks=R135.generate();source=[x for x in rows if x["role"]=="source"];transfer=[x for x in rows if x["role"]=="transfer"];actual_names=[executed(suite,x)[1] for x in source];residuals=np.asarray([x["target"]-x["point"] for x in source]);model=calibrate(point,suite["sequences"],suite["reflection_map"],actual_names,residuals,c["target_coverage"]);source_metrics=coverage(source,model,suite);transfer_metrics=coverage(transfer,model,suite);solver=groups(transfer,model,suite,"setting");worst_solver=min(x["minimum_coordinate_coverage"] for x in solver.values());global_model=global_from_dict(load(resolve(c,"round135_checkpoint"))["model"]);global_metrics=R135.coverage(transfer,global_model);pair_map={(x["setting"],x["friction"],x["gap"],x["base_offset"],x["program"],x["velocity_sign"]):x for x in rows};point_error=[];bound_error=[]
    for key,row in pair_map.items():
        if key[-1]!=1:continue
        other=pair_map[key[:-1]+(-1,)];pa,na=executed(suite,row)[0],executed(suite,other)[0];p=np.asarray([row["point"]]);q=np.asarray([other["point"]]);_,pl,ph=bound_action_programs(model,[pa],p);_,ql,qh=bound_action_programs(model,[na],q);rlo,rhi=reflect_bounds(pl,ph);point_error.append((reflect5(p[0])-q[0]).tolist());bound_error.extend(((rlo-ql)[0].tolist(),(rhi-qh)[0].tolist()))
    orbit_cases={orbit:sum(model.program_to_orbit[name]==orbit for name in actual_names) for orbit in model.radii_by_orbit};orbit_report={orbit:{"source_cases":orbit_cases[orbit],"finite_sample_rank":min(orbit_cases[orbit],int(np.ceil((orbit_cases[orbit]+1)*c["target_coverage"])),),"radii":list(model.radii_by_orbit[orbit])} for orbit in sorted(model.radii_by_orbit)};roundtrip=from_dict(model.to_dict())
    return{"lineage":{"round135_evidence_sha256":sha(resolve(c,"round135_evidence")),"round135_checkpoint_sha256":sha(resolve(c,"round135_checkpoint")),"round131_checkpoint_sha256":sha(resolve(c,"round131_checkpoint")),"round130_checkpoint_sha256":sha(resolve(c,"round130_checkpoint"))},"population":{"rows":len(rows),"source_rows":len(source),"transfer_rows":len(transfer),"reflection_orbits":len(model.radii_by_orbit),"programs":len(model.sequences),"initialization_acknowledgements":len(acks)},"calibration":{"target_coverage":c["target_coverage"],"orbits":orbit_report,"maximum_radius_by_coordinate":np.max(np.asarray(list(model.radii_by_orbit.values())),axis=0).tolist()},"source":source_metrics,"transfer":transfer_metrics,"transfer_by_solver":solver,"transfer_by_friction":groups(transfer,model,suite,"friction"),"transfer_by_program":groups(transfer,model,suite,"program"),"transfer_by_contact_regime":groups(transfer,model,suite,"contact_regime"),"comparison":{"round135_global_transfer":global_metrics,"minimum_coverage_gain":transfer_metrics["minimum_coordinate_coverage"]-global_metrics["minimum_coordinate_coverage"],"mean_width_change":(np.asarray(transfer_metrics["mean_width"])-np.asarray(global_metrics["mean_width"])).tolist()},"reflection":{"audited_pairs":len(point_error),"maximum_point_error":float(np.max(np.abs(point_error))),"maximum_bound_error":float(np.max(np.abs(bound_error)))},"checkpoint":model.to_dict(),"audit":{"all_initializations_acknowledged":all(acks),"point_model_unchanged":model.point_model.to_dict()==point.to_dict()==generated_point.to_dict() and roundtrip.point_model.to_dict()==point.to_dict(),"worst_solver_transfer_coordinate_coverage":worst_solver,"source_calibration_reads":len(source),"transfer_selection_reads":0,"solver_identity_inference_reads":0,"goal_reads":0,"controller_executions":0}}


def expect(name,fn):
    try:fn()
    except (ContractValidationError,ValueError,TypeError):return{"case":name,"status":"pass"}
    return{"case":name,"status":"fail"}
def child():
    core=core_compute();print(hashlib.sha256(canonical_json({k:v for k,v in core.items() if k!="checkpoint"})).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round135_evidence","round135_checkpoint","round131_checkpoint","round130_checkpoint","round135_config");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json({k:v for k,v in core.items() if k!="checkpoint"})).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=3600).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};m=from_dict(core["checkpoint"]);point=np.zeros((1,5));negative=[expect("short_program",lambda:bound_action_programs(m,[next(iter(m.sequences.values()))[:-1]],point)),expect("unknown_program",lambda:bound_action_programs(m,[["not_an_action"]*10],point))];p=core["population"];gates={"exact_lineage_immutable_inputs":core["lineage"]["round135_evidence_sha256"]==c["expected_round135_evidence_sha256"] and core["lineage"]["round135_checkpoint_sha256"]==c["expected_round135_checkpoint_sha256"] and before==after,"exact_reused_factorial_population":p=={"rows":17280,"source_rows":10800,"transfer_rows":6480,"reflection_orbits":11,"programs":15,"initialization_acknowledgements":17280},"exact_effective_initialization":core["audit"]["all_initializations_acknowledged"],"exact_unchanged_equivariant_point_and_sets":core["audit"]["point_model_unchanged"] and core["reflection"]["maximum_point_error"]==0.0 and core["reflection"]["maximum_bound_error"]==0.0,"source_conditional_marginal_coverage":core["source"]["minimum_coordinate_coverage"]>=c["target_coverage"],"sealed_transfer_marginal_coverage":core["transfer"]["minimum_coordinate_coverage"]>=c["target_coverage"] and core["audit"]["worst_solver_transfer_coordinate_coverage"]>=c["minimum_worst_solver_transfer_coverage"],"finite_nonvacuous_orbit_intervals":np.isfinite(core["calibration"]["maximum_radius_by_coordinate"]).all() and np.all(np.asarray(core["calibration"]["maximum_radius_by_coordinate"])<=np.asarray(c["maximum_radii"])),"strict_dispatch_isolation_reproducibility":all(x["status"]=="pass" for x in negative) and core["audit"]["transfer_selection_reads"]==core["audit"]["solver_identity_inference_reads"]==core["audit"]["goal_reads"]==core["audit"]["controller_executions"]==0 and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round136-evidence/1.0","round":136,"title":"Reflection-paired program-conditional uncertainty","passed":passed,"project_complete":False,"gates":gates,**{k:v for k,v in core.items() if k!="checkpoint"},"negative_cases":negative,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"program-conditional solver-robust equivariant interval authority" if passed else "no program-conditional uncertainty authority","limits":["marginal per-coordinate intervals, not joint guarantee","exact known ten-action programs only","PyBullet solver family","no uncertainty-aware controller or hardware authority"]};(CONFIG.parent/c["outputs"]["checkpoint"]).resolve().write_text(json.dumps({"accepted":passed,"model":core["checkpoint"]},indent=2,sort_keys=True)+"\n",encoding="utf-8");(CONFIG.parent/c["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
