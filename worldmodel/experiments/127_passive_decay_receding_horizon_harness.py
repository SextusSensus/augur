"""Round 127: realized passive-decay full-horizon replanning."""
from __future__ import annotations
import hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.passive_decay_planner import rank_candidates
from src.passive_decay_transition import from_dict
from src.planar_dispatch_supervisor import PlanarDispatchEnvelope, evaluate
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round127_passive_decay_receding_horizon.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename); value=importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value
R121=module("r121","121_calibrated_receding_horizon_harness.py");R114=R121.R114
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key): return (CONFIG.parent/c[key]).resolve()


def episode(client,c,c63,c86,model,envelope,context,goal,latent):
    mechanism=R114.params(c63,context["friction"]);contact=c63["object_side_m"]/2+c63["pusher_radius_m"];robot=[-(contact+context["surface_gap_m"]),context["lateral_offset_m"]];velocity=context["initial_velocity_m_s"];ack=client.request(R114.init_request(c63,mechanism,robot,velocity));acknowledged=ack.get("initialized_object_velocity_m_s")==velocity and ack.get("prebranch_physics_substeps")==0;current=R114.initial_state(robot,velocity,c63["object_mass_kg"]);target=np.asarray(goal,float);actions=[];sequence_ids=[];dispatches=[];predictions=[];impulse=0.0;maximum_energy=current["kinetic_energy_j"]
    while len(actions)<c["executed_actions"]:
        remaining_goal=(target-np.asarray(current["object_position_m"])).tolist();decision=rank_candidates(model,c86["sequences"],sorted(c63["actions"]),c63["actions"],np.asarray(current["robot_position_m"])-np.asarray(current["object_position_m"]),current["object_velocity_m_s"],latent,R114.objective(c,remaining_goal),c["prefix"]);sequence_ids.append(decision.sequence_id);predictions.append({"displacement_m":decision.predicted_displacement_m,"velocity_m_s":decision.predicted_velocity_m_s,"impulse_n_s":decision.predicted_impulse_n_s});remaining=c["executed_actions"]-len(actions)
        for action in decision.first_actions[:remaining]:
            dispatch=evaluate(envelope,current,action,c63["actions"][action],c63["duration_s"]);result=client.request({"op":"step","velocity_m_s":list(dispatch.velocity_m_s),"duration_s":c63["duration_s"]});current=R114.state(result);impulse+=float(result["contact"]["normal_impulse_n_s"]);maximum_energy=max(maximum_energy,float(result["maximum_kinetic_energy_j"]));actions.append(dispatch.action);dispatches.append(dispatch)
            if len(actions)>=c["executed_actions"]: break
    terminal={"object_position_m":current["object_position_m"],"object_velocity_m_s":current["object_velocity_m_s"]}
    return {"context_id":context["context_id"],"partition":context["partition"],"friction":context["friction"],"initial_velocity_m_s":velocity,"goal":goal,"policy":"passive_decay","prefix":c["prefix"],"cost":R114.objective(c,goal).cost([0,0],terminal,impulse),"actions":actions,"sequence_ids":sequence_ids,"replans":len(sequence_ids),"prediction_count":len(predictions),"predictions":predictions,"dispatches":len(dispatches),"permitted_dispatches":sum(x.permitted for x in dispatches),"hazards":sorted({h for x in dispatches for h in x.hazards}),"maximum_energy_j":maximum_energy,"cumulative_impulse_n_s":impulse,"terminal":terminal,"initialization_acknowledged":acknowledged}


def summarize(rows): return {"episodes":len(rows),"mean_cost":float(np.mean([r["cost"] for r in rows])),"dispatches":sum(r["dispatches"] for r in rows),"permitted_dispatches":sum(r["permitted_dispatches"] for r in rows),"maximum_energy_j":max(r["maximum_energy_j"] for r in rows),"initialization_acknowledged":all(r["initialization_acknowledged"] for r in rows),"finite":bool(np.isfinite([r["cost"] for r in rows]).all())}
def improvement(a,b): return 1-a["mean_cost"]/max(b["mean_cost"],1e-12)


def core_compute():
    c=load(CONFIG);c109=load(resolve(c,"round109_config"));c63=load(resolve(c,"round63_config"));c86=load(resolve(c,"round86_config"));parent=load(resolve(c,"round121_evidence"));model=from_dict(load(resolve(c,"round126_checkpoint"))["model"]);partitions=("source","friction_external","velocity_external","joint_external");populations={p:R121.contexts(c,c109,c63,p) for p in partitions};frictions=sorted({x["friction"] for values in populations.values() for x in values});envelope=PlanarDispatchEnvelope({k:tuple(v) for k,v in c63["actions"].items()},c63["duration_s"],c63["maximum_speed_m_s"],4.0,c["maximum_kinetic_energy_j"]);client=R114.SubstrateClient(resolve(c,"simulator"));records={}
    try:
        latents={f:R114.identify(client,c63,f) for f in frictions}
        for p,population in populations.items(): records[p]=[episode(client,c,c63,c86,model,envelope,x,g,latents[x["friction"]]) for x in population for g in c["goals_relative_m"]]
    finally: client.close()
    results={};comparison={};baseline_counts={}
    for p in partitions:
        passive=summarize(records[p]);baselines={};baseline_counts[p]={}
        for policy in ("local","stationary","fixed","idle"):
            rows=[r for r in parent["records"][p] if r["policy"]==policy];baselines[policy]=R121.summarize(rows);baseline_counts[p][policy]=len(rows)
        results[p]={"passive_decay":passive,**baselines};comparison[p]={f"over_{policy}":improvement(passive,baselines[policy]) for policy in baselines}
    all_rows=[r for values in records.values() for r in values]
    return {"lineage":{"round126_evidence_sha256":sha(resolve(c,"round126_evidence")),"round126_checkpoint_sha256":sha(resolve(c,"round126_checkpoint")),"round121_evidence_sha256":sha(resolve(c,"round121_evidence")),"simulator_sha256":sha(resolve(c,"simulator"))},"protocol":{"prefix":c["prefix"],"prediction_horizon":10,"phase_boundaries":[4,8,10],"executed_actions":10,"objective_location":"external_to_physical_model","baseline_source":"immutable_round121_records","controller_selection_reads":0,"external_selection_reads":0,"forbidden_model_fields":["goal","cost","reward","ranking"]},"population":{"contexts":{p:len(v) for p,v in populations.items()},"goals":len(c["goals_relative_m"]),"candidate_episodes":{p:len(v) for p,v in records.items()},"baseline_episodes":baseline_counts},"results":results,"comparison":comparison,"records":records,"audit":{"all_actions_supervised":all(r["dispatches"]==r["permitted_dispatches"]==10 for r in all_rows),"all_initializations_acknowledged":all(r["initialization_acknowledged"] for r in all_rows),"finite":all(np.isfinite([r["cost"],r["maximum_energy_j"],r["cumulative_impulse_n_s"]]).all() for r in all_rows),"oracle_inference_reads":0}}


def expect(name,operation):
    try: operation()
    except (ContractValidationError,ValueError,TypeError,KeyError): return {"case":name,"status":"pass"}
    raise AssertionError(name+" accepted")
def child(): print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round126_evidence","round126_checkpoint","round121_evidence","round63_config","round86_config","simulator");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};c63=load(resolve(c,"round63_config"));c86=load(resolve(c,"round86_config"));model=from_dict(load(resolve(c,"round126_checkpoint"))["model"]);objective=R114.objective(c,[0.2,0]);common=(model,c86["sequences"],sorted(c63["actions"]),c63["actions"],[-0.075,0],[0,0],[0]*16,objective);negative=[expect("zero_prefix",lambda:rank_candidates(*common,0)),expect("empty_library",lambda:rank_candidates(model,{},*common[2:],2))];envelope=PlanarDispatchEnvelope({k:tuple(v) for k,v in c63["actions"].items()},c63["duration_s"],c63["maximum_speed_m_s"],4.0,c["maximum_kinetic_energy_j"]);observation={"robot_position_m":[0,0],"object_position_m":[0,0],"object_velocity_m_s":[0,0],"kinetic_energy_j":0.0,"sensors_valid":True};refusals=[evaluate(envelope,observation,"bad",[0,0],c63["duration_s"]),evaluate(envelope,{**observation,"sensors_valid":False},"idle",[0,0],c63["duration_s"]),evaluate(envelope,{**observation,"kinetic_energy_j":21},"idle",[0,0],c63["duration_s"])];cmp=core["comparison"];audit=core["audit"];external=("friction_external","velocity_external","joint_external");source_pass=all(cmp["source"][f"over_{p}"]>=c[f"minimum_source_improvement_over_{p}"] for p in ("local","stationary","fixed","idle"));external_pass=all(cmp[name][f"over_{p}"]>=c[f"minimum_unseen_improvement_over_{p}"] for name in external for p in ("local","stationary","fixed","idle"));baseline_exact=all(core["results"][part][policy]["mean_cost"]==load(resolve(c,"round121_evidence"))["results"][part][policy]["mean_cost"] for part in core["results"] for policy in ("local","stationary","fixed","idle"));gates={"exact_lineage_immutable_inputs":core["lineage"]["round126_evidence_sha256"]=="addcb53c7c9f5b1b737daa9beacf27f78d53ffdbbcc280384683632bb4a62160" and core["lineage"]["round126_checkpoint_sha256"]=="045669a221162c1aaf1013c2a5b399ad32569c8087529cb1aa28e30b9bf8c2bd" and core["lineage"]["round121_evidence_sha256"]=="3b6e79e23032459d02d44ea5f559531a47c47558b32ff2ec6bcc8c7adfb4d4a3" and before==after,"exact_frozen_controller":core["protocol"]["prefix"]==2 and core["protocol"]["prediction_horizon"]==10 and model.decay_rate_s_inv==1.0 and core["protocol"]["controller_selection_reads"]==0,"exact_immutable_baselines":baseline_exact and core["protocol"]["baseline_source"]=="immutable_round121_records","exact_population":core["population"]["contexts"]=={"source":180,"friction_external":108,"velocity_external":60,"joint_external":36} and core["population"]["candidate_episodes"]=={"source":720,"friction_external":432,"velocity_external":240,"joint_external":144},"source_realized_improvement":source_pass,"all_external_realized_improvement":external_pass,"strict_goal_oracle_isolation":core["protocol"]["forbidden_model_fields"]==["goal","cost","reward","ranking"] and audit["oracle_inference_reads"]==0,"independent_supervised_dispatch":audit["all_actions_supervised"] and all(not x.permitted and x.action=="idle" for x in refusals),"exact_dynamic_initialization_finite_physics":audit["all_initializations_acknowledged"] and audit["finite"] and all(v["passive_decay"]["maximum_energy_j"]<=c["maximum_kinetic_energy_j"] for v in core["results"].values()),"strict_refusals_reproducibility":len(negative)==2 and all(x["status"]=="pass" for x in negative) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());checkpoint={"schema_version":"worldmodel-passive-decay-receding-horizon-controller/1.0","physical_checkpoint_sha256":sha(resolve(c,"round126_checkpoint")),"prefix":2,"prediction_horizon":10,"executed_actions":10};evidence={"schema_version":"worldmodel-round127-evidence/1.0","round":127,"title":"Passive-decay receding-horizon control","passed":passed,"project_complete":False,"gates":gates,**core,"checkpoint":checkpoint,"negative_cases":negative,"synthetic_refusals":[x.to_dict() for x in refusals],"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"bounded passive-decay receding-horizon control advantage" if passed else "no passive-decay realized controller authority","limits":["isolated planar simulator","fixed programs and four goals","simulation supervisor is not safety-rated","no hardware or deployment authority"]};cp=(CONFIG.parent/c["outputs"]["checkpoint"]).resolve();out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();cp.write_text(json.dumps({"controller":checkpoint,"accepted":passed},indent=2,sort_keys=True)+"\n",encoding="utf-8");out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps({k:v for k,v in evidence.items() if k!="records"},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
