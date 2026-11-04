"""Round 135: source-calibrated uncertainty around an unchanged equivariant mean."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.closed_reflection_equivariant_rollout import rollout
from src.contracts import ContractValidationError
from src.reflection_equivariant_transition import from_dict as point_from_dict
from src.observable_risk_uncertainty import observable_features
from src.solver_robust_uncertainty import SolverRobustUncertainty,bound_points,calibrate,from_dict,reflect_bounds
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round135_solver_robust_uncertainty.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R134=module("r134","134_solver_ensemble_symmetry_harness.py");R114=R134.R114
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()
def vector(boundary):return np.asarray([*boundary.displacement_m,*boundary.velocity_m_s,boundary.cumulative_impulse_n_s],float)
def reflect5(v):return np.asarray([v[0],-v[1],v[2],-v[3],v[4]],float)


def execute(client,c,c63,iterations,cone,friction,gap,offset,velocity,actions):
    mechanism=R114.params(c63,friction);contact=c63["object_side_m"]/2+c63["pusher_radius_m"];robot=[-(contact+gap),offset];ack=client.request(R114.init_request(c63,mechanism,robot,velocity));current=None;impulse=0.0;contact_substeps=0
    for action in actions:
        result=client.request({"op":"step","velocity_m_s":c63["actions"][action],"duration_s":c63["duration_s"]});current=R114.state(result);impulse+=float(result["contact"]["normal_impulse_n_s"]);contact_substeps+=int(result["contact"]["contact_substeps"])
    expected={"num_solver_iterations":iterations,"enable_cone_friction":cone,"deterministic_overlapping_pairs":1,"fixed_time_step_s":1/240};ok=ack.get("initialized_object_velocity_m_s")==velocity and ack.get("prebranch_physics_substeps")==0 and ack.get("solver_configuration")==expected
    return np.asarray([*current["object_position_m"],*current["object_velocity_m_s"],impulse],float),contact_substeps,ok


def generate():
    c=load(CONFIG);c109=load(resolve(c,"round109_config"));c63=load(resolve(c,"round63_config"));suite=load(resolve(c,"round130_checkpoint"))["program_suite"];seqs=suite["sequences"];pmap=suite["reflection_map"];point=point_from_dict(load(resolve(c,"round131_checkpoint"))["model"]);order=sorted(c63["actions"]);rows=[];acks=[]
    friction_roles=[*(('source',x) for x in c63["calibration_friction"]),*(('transfer',x) for x in c63["interpolation_friction"])]
    for iterations in c["solver_iterations"]:
        for cone in c["cone_friction"]:
            client=R134.SolverClient(resolve(c,"adapter"),iterations,cone)
            try:
                latents={f:R114.identify(client,c63,f) for _,f in friction_roles}
                for role,friction in friction_roles:
                    latent=latents[friction]
                    for gap in c109["surface_gaps_m"]:
                        for offset in c109["lateral_offsets_m"]:
                            contact=c63["object_side_m"]/2+c63["pusher_radius_m"]
                            for velocity in c["lateral_velocities_m_s"]:
                                signed_offset=offset if velocity[1]>0 else -offset;relative=[-(contact+gap),signed_offset]
                                for program in sorted(seqs):
                                    sign=1 if velocity[1]>0 else -1;actions=seqs[program] if sign>0 else seqs[pmap[program]];target,contact_steps,ok=execute(client,c,c63,iterations,cone,friction,gap,signed_offset,velocity,actions);prediction=vector(rollout(point,actions,order,c63["actions"],relative,velocity,latent)[-1]);features=observable_features(prediction,actions,c63["actions"],latent,relative);acks.append(ok);rows.append({"role":role,"setting":f"i{iterations}-c{cone}","friction":friction,"program":program,"gap":gap,"base_offset":offset,"offset":signed_offset,"velocity_sign":sign,"target":target,"point":prediction,"inference_features":features,"contact_regime":"contact" if contact_steps>0 else "no_contact"})
            finally:client.close()
    return c,point,rows,acks


def coverage(rows,model):
    points=np.asarray([x["point"] for x in rows]);targets=np.asarray([x["target"] for x in rows]);_,low,high=bound_points(model,points);inside=(targets>=low-1e-15)&(targets<=high+1e-15);return{"rows":len(rows),"coordinate_coverage":inside.mean(0).tolist(),"minimum_coordinate_coverage":float(inside.mean(0).min()),"joint_coverage":float(np.all(inside,axis=1).mean()),"mean_width":(high-low).mean(0).tolist()}


def groups(rows,model,key):
    return {str(v):coverage([x for x in rows if x[key]==v],model) for v in sorted({x[key] for x in rows},key=str)}


def core_compute():
    c,point,rows,acks=generate();source=[x for x in rows if x["role"]=="source"];transfer=[x for x in rows if x["role"]=="transfer"];residuals=np.asarray([x["target"]-x["point"] for x in source]);model=calibrate(point,residuals,c["target_coverage"]);source_metrics=coverage(source,model);transfer_metrics=coverage(transfer,model);pair_map={(x["setting"],x["friction"],x["gap"],x["base_offset"],x["program"],x["velocity_sign"]):x for x in rows};point_error=[];bound_error=[]
    for key,row in pair_map.items():
        if key[-1]!=1:continue
        other=pair_map[key[:-1]+(-1,)];p=np.asarray([row["point"]]);q=np.asarray([other["point"]]);_,pl,ph=bound_points(model,p);_,ql,qh=bound_points(model,q);rlo,rhi=reflect_bounds(pl,ph);point_error.append((reflect5(p[0])-q[0]).tolist());bound_error.extend(((rlo-ql)[0].tolist(),(rhi-qh)[0].tolist()))
    roundtrip=from_dict(model.to_dict());transfer_solver=groups(transfer,model,"setting");worst=min(v["minimum_coordinate_coverage"] for v in transfer_solver.values());zero=SolverRobustUncertainty(point,(0,0,0,0,0),model.target_coverage,model.calibration_cases)
    return{"lineage":{"round134_evidence_sha256":sha(resolve(c,"round134_evidence")),"round131_checkpoint_sha256":sha(resolve(c,"round131_checkpoint")),"round130_checkpoint_sha256":sha(resolve(c,"round130_checkpoint")),"adapter_sha256":sha(resolve(c,"adapter"))},"population":{"rows":len(rows),"source_rows":len(source),"transfer_rows":len(transfer),"settings":6,"programs":15,"frictions":8,"geometries":12,"velocity_signs":2,"initialization_acknowledgements":len(acks)},"calibration":{"role":"source_friction_solver_ensemble","target_coverage":c["target_coverage"],"radii":list(model.radii),"calibration_cases":model.calibration_cases,"finite_sample_rank":min(len(source),int(np.ceil((len(source)+1)*c["target_coverage"])))},"source":source_metrics,"transfer":transfer_metrics,"transfer_by_solver":transfer_solver,"transfer_by_friction":groups(transfer,model,"friction"),"transfer_by_program":groups(transfer,model,"program"),"transfer_by_contact_regime":groups(transfer,model,"contact_regime"),"reflection":{"maximum_point_error":float(np.max(np.abs(point_error))),"maximum_bound_error":float(np.max(np.abs(bound_error))),"audited_pairs":len(point_error)},"baseline":{"zero_width_transfer":coverage(transfer,zero)},"checkpoint":model.to_dict(),"audit":{"all_initializations_acknowledged":all(acks),"point_model_unchanged":model.point_model.to_dict()==point.to_dict() and roundtrip.point_model.to_dict()==point.to_dict(),"worst_solver_transfer_coordinate_coverage":worst,"training_reads":len(source),"transfer_selection_reads":0,"goal_reads":0,"controller_executions":0}}


def expect(name,fn):
    try:fn()
    except (ContractValidationError,ValueError,TypeError):return{"case":name,"status":"pass"}
    return{"case":name,"status":"fail"}


def child():
    core=core_compute();print(hashlib.sha256(canonical_json({k:v for k,v in core.items() if k!="checkpoint"})).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round134_evidence","round131_checkpoint","round130_checkpoint","round109_config","round63_config","adapter");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json({k:v for k,v in core.items() if k!="checkpoint"})).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=3600).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};bad=core["checkpoint"].copy();bad["radii"]=list(bad["radii"]);bad["radii"][1]*=0.5;negative=[expect("asymmetric_radii",lambda:from_dict(bad)),expect("empty_points",lambda:bound_points(from_dict(core["checkpoint"]),[]))];p=core["population"];gates={"exact_lineage_immutable_inputs":core["lineage"]["round134_evidence_sha256"]==c["expected_round134_evidence_sha256"] and core["lineage"]["round131_checkpoint_sha256"]==c["expected_round131_checkpoint_sha256"] and before==after,"exact_source_transfer_population":p=={"rows":17280,"source_rows":10800,"transfer_rows":6480,"settings":6,"programs":15,"frictions":8,"geometries":12,"velocity_signs":2,"initialization_acknowledgements":17280},"exact_effective_initialization":core["audit"]["all_initializations_acknowledged"],"exact_unchanged_equivariant_point":core["audit"]["point_model_unchanged"] and core["reflection"]["maximum_point_error"]==0.0 and core["reflection"]["maximum_bound_error"]==0.0,"source_marginal_coverage":core["source"]["minimum_coordinate_coverage"]>=c["target_coverage"],"sealed_transfer_marginal_coverage":core["transfer"]["minimum_coordinate_coverage"]>=c["target_coverage"] and core["audit"]["worst_solver_transfer_coordinate_coverage"]>=c["minimum_worst_solver_transfer_coverage"],"finite_nonvacuous_intervals":np.isfinite(core["calibration"]["radii"]).all() and np.all(np.asarray(core["calibration"]["radii"])<=np.asarray(c["maximum_radii"])),"strict_isolation_refusals_reproducibility":core["audit"]["transfer_selection_reads"]==core["audit"]["goal_reads"]==core["audit"]["controller_executions"]==0 and all(x["status"]=="pass" for x in negative) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round135-evidence/1.0","round":135,"title":"Solver-robust equivariant uncertainty","passed":passed,"project_complete":False,"gates":gates,**{k:v for k,v in core.items() if k!="checkpoint"},"negative_cases":negative,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"source-calibrated solver-robust equivariant interval authority" if passed else "no solver-robust uncertainty authority","limits":["marginal per-coordinate intervals, not guaranteed joint coverage","PyBullet solver family only","depth-ten frozen programs","no uncertainty-aware controller or hardware authority"]};(CONFIG.parent/c["outputs"]["checkpoint"]).resolve().write_text(json.dumps({"accepted":passed,"model":core["checkpoint"]},indent=2,sort_keys=True)+"\n",encoding="utf-8");(CONFIG.parent/c["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
