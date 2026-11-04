"""Round 129: layered lateral-reflection audit."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.passive_decay_planner import rank_candidates
from src.passive_decay_transition import from_dict
from src.closed_passive_decay_rollout import rollout
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round129_reflection_equivariance_audit.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R127=module("r127","127_passive_decay_receding_horizon_harness.py");R121=R127.R121;R114=R127.R114
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()
def reflect2(v):return [float(v[0]),-float(v[1])]
def reflect5(v):return np.asarray([v[0],-v[1],v[2],-v[3],v[4]],float)


def maps(c63,c86):
    actions=c63["actions"];amap={}
    for name,value in actions.items():
        target=np.asarray(reflect2(value));matches=[other for other,vector in actions.items() if np.array_equal(np.asarray(vector,float),target)]
        if len(matches)!=1:raise ValueError("action reflection is not unique")
        amap[name]=matches[0]
    pmap={}
    for name,sequence in c86["sequences"].items():
        mirrored=[amap[a] for a in sequence];matches=[other for other,value in c86["sequences"].items() if value==mirrored];pmap[name]=matches[0] if len(matches)==1 else None
    return amap,pmap


def execute(client,c,c63,friction,gap,offset,velocity,actions):
    mechanism=R114.params(c63,friction);contact=c63["object_side_m"]/2+c63["pusher_radius_m"];robot=[-(contact+gap),offset];ack=client.request(R114.init_request(c63,mechanism,robot,velocity));current=None;impulse=0.0
    for action in actions[:c["substrate_horizon"]]:
        result=client.request({"op":"step","velocity_m_s":c63["actions"][action],"duration_s":c63["duration_s"]});current=R114.state(result);impulse+=float(result["contact"]["normal_impulse_n_s"])
    return np.asarray([*current["object_position_m"],*current["object_velocity_m_s"],impulse],float),ack.get("initialized_object_velocity_m_s")==velocity and ack.get("prebranch_physics_substeps")==0


def existing_coverage(c,c109,c63,amap,e127):
    parts=("source","friction_external","velocity_external","joint_external");result={}
    for p in parts:
        contexts=R121.contexts(c,c109,c63,p);meta={x["context_id"]:x for x in contexts};signatures={(x["friction"],tuple(x["initial_velocity_m_s"]),x["surface_gap_m"],x["lateral_offset_m"]):x["context_id"] for x in contexts};records={(r["context_id"],tuple(r["goal"])):r for r in e127["records"][p]};seen=set();pairs=[]
        for key,row in records.items():
            m=meta[row["context_id"]];sig=(m["friction"],tuple(reflect2(m["initial_velocity_m_s"])),m["surface_gap_m"],-m["lateral_offset_m"]);other_id=signatures.get(sig);other_key=(other_id,tuple(reflect2(row["goal"]))) if other_id else None
            if other_key not in records:continue
            token=tuple(sorted((str(key),str(other_key))))
            if token in seen:continue
            seen.add(token);other=records[other_key];terminal=np.asarray([*row["terminal"]["object_position_m"],*row["terminal"]["object_velocity_m_s"],row["cumulative_impulse_n_s"]]);ot=np.asarray([*other["terminal"]["object_position_m"],*other["terminal"]["object_velocity_m_s"],other["cumulative_impulse_n_s"]]);pairs.append({"cost_error":abs(row["cost"]-other["cost"]),"terminal_error":(reflect5(terminal)-ot).tolist(),"action_mirror":([amap[a] for a in row["actions"]]==other["actions"])})
        result[p]={"pairs":len(pairs),"cost_mae":float(np.mean([x["cost_error"] for x in pairs])) if pairs else None,"terminal_rmse":float(np.sqrt(np.mean([np.mean(np.square(x["terminal_error"])) for x in pairs]))) if pairs else None,"action_mirror_rate":float(np.mean([x["action_mirror"] for x in pairs])) if pairs else None}
    return result


def core_compute():
    c=load(CONFIG);c109=load(resolve(c,"round109_config"));c63=load(resolve(c,"round63_config"));c86=load(resolve(c,"round86_config"));e127=load(resolve(c,"round127_evidence"));model=from_dict(load(resolve(c,"round126_checkpoint"))["model"]);amap,pmap=maps(c63,c86);order=sorted(c63["actions"]);velocity=list(c["reflection_velocity_m_s"]);mirror_velocity=reflect2(velocity);frictions=c63["interpolation_friction"];client=R114.SubstrateClient(resolve(c,"simulator"));model_errors=[];substrate_errors=[];objective_errors=[];composed_cost_errors=[];ranking=[];ack=[]
    try:
        latents={f:R114.identify(client,c63,f) for f in frictions}
        for friction in frictions:
            latent=latents[friction]
            for gap in c109["surface_gaps_m"]:
                for offset in c109["lateral_offsets_m"]:
                    contact=c63["object_side_m"]/2+c63["pusher_radius_m"];relative=[-(contact+gap),offset];mirror_relative=reflect2(relative)
                    for sequence_id,sequence in sorted(c86["sequences"].items()):
                        mirrored=[amap[a] for a in sequence];a=rollout(model,sequence,order,c63["actions"],relative,velocity,latent)[-1];b=rollout(model,mirrored,order,c63["actions"],mirror_relative,mirror_velocity,latent)[-1];av=np.asarray([*a.displacement_m,*a.velocity_m_s,a.cumulative_impulse_n_s]);bv=np.asarray([*b.displacement_m,*b.velocity_m_s,b.cumulative_impulse_n_s]);model_errors.append((reflect5(av)-bv).tolist());sa,aa=execute(client,c,c63,friction,gap,offset,velocity,sequence);sb,ab=execute(client,c,c63,friction,gap,-offset,mirror_velocity,mirrored);substrate_errors.append((reflect5(sa)-sb).tolist());ack.extend((aa,ab));op=R114.objective(c,c["reflection_goals_m"][0]);om=R114.objective(c,c["reflection_goals_m"][1]);original_cost=op.cost([0,0],{"object_position_m":a.displacement_m,"object_velocity_m_s":a.velocity_m_s},a.cumulative_impulse_n_s);exact_reflected=reflect5(av);objective_errors.append(abs(original_cost-om.cost([0,0],{"object_position_m":exact_reflected[:2],"object_velocity_m_s":exact_reflected[2:4]},exact_reflected[4])));composed_cost_errors.append(abs(original_cost-om.cost([0,0],{"object_position_m":b.displacement_m,"object_velocity_m_s":b.velocity_m_s},b.cumulative_impulse_n_s)))
                    d1=rank_candidates(model,c86["sequences"],order,c63["actions"],relative,velocity,latent,R114.objective(c,c["reflection_goals_m"][0]),2);d2=rank_candidates(model,c86["sequences"],order,c63["actions"],mirror_relative,mirror_velocity,latent,R114.objective(c,c["reflection_goals_m"][1]),2);expected=pmap[d1.sequence_id];ranking.append({"original":d1.sequence_id,"reflected":d2.sequence_id,"expected":expected,"closed_expected":expected is not None,"selection_equivariant":expected==d2.sequence_id if expected else False})
    finally:client.close()
    me=np.asarray(model_errors);se=np.asarray(substrate_errors);closure=sum(v is not None for v in pmap.values())/len(pmap);coverage=existing_coverage(c,c109,c63,amap,e127);closed=[x for x in ranking if x["closed_expected"]]
    return {"lineage":{"round128_evidence_sha256":sha(resolve(c,"round128_evidence")),"round127_evidence_sha256":sha(resolve(c,"round127_evidence")),"round126_checkpoint_sha256":sha(resolve(c,"round126_checkpoint")),"simulator_sha256":sha(resolve(c,"simulator"))},"reflection":{"action_map":amap,"program_map":pmap,"program_closure_rate":closure,"missing_program_mirrors":sorted(k for k,v in pmap.items() if v is None)},"population":{"frictions":len(frictions),"geometries":len(c109["surface_gaps_m"])*len(c109["lateral_offsets_m"]),"program_pairs":len(model_errors),"substrate_branches":2*len(substrate_errors),"ranking_pairs":len(ranking)},"model":{"coordinate_rmse":np.sqrt(np.mean(me*me,axis=0)).tolist(),"aggregate_rmse":float(np.sqrt(np.mean(me*me))),"composed_objective_cost_mae":float(np.mean(composed_cost_errors)),"composed_objective_cost_max_error":max(composed_cost_errors)},"substrate":{"coordinate_rmse":np.sqrt(np.mean(se*se,axis=0)).tolist(),"aggregate_rmse":float(np.sqrt(np.mean(se*se))),"all_initializations_acknowledged":all(ack)},"objective":{"maximum_abs_symmetry_error":max(objective_errors)},"ranking":{"closed_selection_pairs":len(closed),"selection_equivariance_rate":float(np.mean([x["selection_equivariant"] for x in closed])) if closed else 0.0,"records":ranking},"round127_true_reflection_coverage":coverage,"interpretation":{"library_reflection_closed":closure==1.0,"heldout_velocity_true_reflection_available":coverage["velocity_external"]["pairs"]>0 and coverage["joint_external"]["pairs"]>0,"priority":"close_program_library" if closure<1 else "model_equivariance" if float(np.sqrt(np.mean(me*me)))>float(np.sqrt(np.mean(se*se)))+1e-6 else "substrate_characterization"}}


def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round128_evidence","round127_evidence","round126_checkpoint","round63_config","round86_config","simulator");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1200).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};gates={"exact_lineage_immutable_inputs":core["lineage"]["round128_evidence_sha256"]==c["expected_round128_evidence_sha256"] and before==after,"exact_action_reflection":core["reflection"]["action_map"]=={"retract":"retract","idle":"idle","cautious_push":"cautious_push","steady_push":"steady_push","fast_push":"fast_push","left_arc":"right_arc","right_arc":"left_arc"},"exact_layered_population":core["population"]=={"frictions":3,"geometries":12,"program_pairs":432,"substrate_branches":864,"ranking_pairs":36},"exact_simulator_initialization":core["substrate"]["all_initializations_acknowledged"],"finite_layer_metrics":np.isfinite([*core["model"]["coordinate_rmse"],*core["substrate"]["coordinate_rmse"],core["objective"]["maximum_abs_symmetry_error"],core["ranking"]["selection_equivariance_rate"]]).all(),"exact_coverage_accounting":core["round127_true_reflection_coverage"]["source"]["pairs"]>0 and core["round127_true_reflection_coverage"]["friction_external"]["pairs"]>0 and core["round127_true_reflection_coverage"]["velocity_external"]["pairs"]==0 and core["round127_true_reflection_coverage"]["joint_external"]["pairs"]==0,"strict_reproducibility":remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round129-evidence/1.0","round":129,"title":"Reflection equivariance audit","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"exact layered localization of lateral reflection symmetry" if passed else "no reflection diagnostic authority","limits":["diagnostic symmetry audit, not a repaired model or library","four-action substrate and ten-action model horizons reported separately","held-out velocity population lacks negative-lateral counterpart","isolated planar simulator","no controller or deployment authority"]};out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
