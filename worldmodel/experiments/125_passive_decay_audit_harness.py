"""Round 125: frozen idle prediction versus realized passive decay."""
from __future__ import annotations

from collections import defaultdict
import hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from src.calibrated_inertial_transition import from_dict as calibrated_from_dict
from src.closed_calibrated_inertial_rollout import rollout
from src.residual_gain_calibration import from_dict as local_from_dict, predict as local_predict
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round125_passive_decay_audit.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename); value=importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value
R121=module("r121","121_calibrated_receding_horizon_harness.py"); R114=R121.R114
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key): return (CONFIG.parent/c[key]).resolve()


def summarize(rows):
    def rmse(key): return float(np.sqrt(np.mean([np.dot(r[key],r[key])/len(r[key]) for r in rows])))
    return {"rows":len(rows),"old_displacement_rmse":rmse("old_displacement_error"),"calibrated_displacement_rmse":rmse("calibrated_displacement_error"),"old_velocity_rmse":rmse("old_velocity_error"),"calibrated_velocity_rmse":rmse("calibrated_velocity_error"),"old_cost_mae":float(np.mean([abs(r["old_predicted_cost"]-r["realized_cost"]) for r in rows])),"calibrated_cost_mae":float(np.mean([abs(r["calibrated_predicted_cost"]-r["realized_cost"]) for r in rows])),"old_idle_selection_rate":float(np.mean([r["old_selected_idle"] for r in rows])),"calibrated_idle_selection_rate":float(np.mean([r["calibrated_selected_idle"] for r in rows])),"realized_terminal_speed":float(np.mean([np.linalg.norm(r["realized_velocity"]) for r in rows])),"old_predicted_terminal_speed":float(np.mean([np.linalg.norm(r["old_predicted_velocity"]) for r in rows])),"calibrated_predicted_terminal_speed":float(np.mean([np.linalg.norm(r["calibrated_predicted_velocity"]) for r in rows]))}


def compute():
    c=load(CONFIG); c109=load(resolve(c,"round109_config")); c63=load(resolve(c,"round63_config")); c86=load(resolve(c,"round86_config")); e121=load(resolve(c,"round121_evidence")); e124=load(resolve(c,"round124_evidence")); old=local_from_dict(load(resolve(c,"round113_checkpoint"))["model"]); calibrated=calibrated_from_dict(load(resolve(c,"round120_checkpoint"))["model"]); partitions=("source","friction_external","velocity_external","joint_external"); populations={p:{x["context_id"]:x for x in R121.contexts(c,c109,c63,p)} for p in partitions}; frictions=sorted({x["friction"] for values in populations.values() for x in values.values()}); client=R114.SubstrateClient(resolve(c,"simulator"))
    try: latents={f:R114.identify(client,c63,f) for f in frictions}
    finally: client.close()
    order=sorted(c63["actions"]); eye=np.eye(len(order)); index={a:i for i,a in enumerate(order)}; idle_actions=c86["sequences"]["idle_constant"]; padded=[eye[index[a]].tolist() for a in idle_actions]; records={}; reconstruction=True
    for p in partitions:
        idle={(r["context_id"],tuple(r["goal"])):r for r in e121["records"][p] if r["policy"]=="idle" and r["goal"]==[0.0,0.0]}; ranking={(r["context_id"],tuple(r["goal"])):r for r in e124["records"][p] if r["goal"]==[0.0,0.0]}; rows=[]
        for k in sorted(idle):
            actual=idle[k]; context=populations[p][actual["context_id"]]; contact=c63["object_side_m"]/2+c63["pusher_radius_m"]; relative=[-(contact+context["surface_gap_m"]),context["lateral_offset_m"]]; latent=latents[actual["friction"]]; payload={"robot_object_relative_m":relative,"object_velocity_m_s":actual["initial_velocity_m_s"],"progress":0.0,"ordered_actions":padded,"episode_latent":latent}; old_out=local_predict(old,[payload])[0]; new_out=rollout(calibrated,idle_actions,order,c63["actions"],relative,actual["initial_velocity_m_s"],latent)[-1]; realized_pos=np.asarray(actual["terminal"]["object_position_m"],float); realized_vel=np.asarray(actual["terminal"]["object_velocity_m_s"],float); objective=R114.objective({"position_scale_m":0.25,"velocity_scale_m_s":1.0,"velocity_weight":0.10,"impulse_scale_n_s":1.0,"impulse_weight":0.02},[0,0]); old_terminal={"object_position_m":old_out[:2],"object_velocity_m_s":old_out[2:4]}; new_terminal={"object_position_m":new_out.displacement_m,"object_velocity_m_s":new_out.velocity_m_s}; rr=ranking[k]
            reconstruction &= actual["actions"]==idle_actions
            rows.append({"context_id":actual["context_id"],"partition":p,"friction":actual["friction"],"initial_velocity_m_s":actual["initial_velocity_m_s"],"realized_displacement":realized_pos.tolist(),"realized_velocity":realized_vel.tolist(),"old_predicted_displacement":old_out[:2].tolist(),"old_predicted_velocity":old_out[2:4].tolist(),"calibrated_predicted_displacement":list(new_out.displacement_m),"calibrated_predicted_velocity":list(new_out.velocity_m_s),"old_displacement_error":(old_out[:2]-realized_pos).tolist(),"old_velocity_error":(old_out[2:4]-realized_vel).tolist(),"calibrated_displacement_error":(np.asarray(new_out.displacement_m)-realized_pos).tolist(),"calibrated_velocity_error":(np.asarray(new_out.velocity_m_s)-realized_vel).tolist(),"realized_cost":actual["cost"],"old_predicted_cost":objective.cost([0,0],old_terminal,float(old_out[4])),"calibrated_predicted_cost":objective.cost([0,0],new_terminal,new_out.cumulative_impulse_n_s),"old_selected_idle":rr["old_sequence"]=="idle_constant","calibrated_selected_idle":rr["calibrated_sequence"]=="idle_constant"})
        records[p]=rows
    results={}
    for p,rows in records.items():
        bf=defaultdict(list); bv=defaultdict(list)
        for r in rows: bf[f'{r["friction"]:.2f}'].append(r); bv[json.dumps(r["initial_velocity_m_s"],separators=(",",":"))].append(r)
        results[p]={"overall":summarize(rows),"by_friction":{k:summarize(v) for k,v in sorted(bf.items())},"by_velocity":{k:summarize(v) for k,v in sorted(bv.items())}}
    held=[r for p in ("velocity_external","joint_external") for r in records[p]]; hs=summarize(held); passive_failure=hs["calibrated_velocity_rmse"]>hs["old_velocity_rmse"] and hs["calibrated_cost_mae"]>hs["old_cost_mae"] and hs["calibrated_idle_selection_rate"]<hs["old_idle_selection_rate"]
    return {"lineage":{k:sha(resolve(c,k)) for k in ("round124_evidence","round121_evidence","round120_checkpoint","round113_checkpoint","simulator")},"population":{p:len(v) for p,v in records.items()},"exact_idle_execution_reconstruction":bool(reconstruction),"results":results,"heldout_velocity_combined":hs,"interpretation":{"passive_decay_failure_supported":passive_failure,"priority":"dimensioned_passive_decay_baseline" if passive_failure else "unresolved_predictor_policy_interaction"},"records":records}


def child(): print(hashlib.sha256(canonical_json(compute())).hexdigest()); return 0
def main():
    c=load(CONFIG); immutable=("round124_evidence","round121_evidence","round120_checkpoint","round113_checkpoint","round63_config","round86_config","simulator"); before={k:sha(resolve(c,k)) for k in immutable}; core=compute(); digest=hashlib.sha256(canonical_json(core)).hexdigest(); remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=300).stdout.strip().splitlines()[-1]; after={k:sha(resolve(c,k)) for k in immutable}; gates={"exact_lineage_immutable_inputs":core["lineage"]["round124_evidence"]==c["expected_round124_evidence_sha256"] and before==after,"exact_parent_status":load(resolve(c,"round124_evidence"))["passed"] is True and load(resolve(c,"round121_evidence"))["passed"] is False,"exact_idle_population":core["population"]=={"source":180,"friction_external":108,"velocity_external":60,"joint_external":36},"exact_idle_execution_reconstruction":core["exact_idle_execution_reconstruction"],"complete_physical_cost_stratification":all(core["results"][p]["by_friction"] and core["results"][p]["by_velocity"] for p in core["results"]),"strict_reproducibility":remote==digest and before==after}; gates={k:bool(v) for k,v in gates.items()}; passed=all(gates.values()); evidence={"schema_version":"worldmodel-round125-evidence/1.0","round":125,"title":"Passive decay audit","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"exact passive-decay failure localization" if passed else "no passive-decay diagnostic authority","limits":["frozen idle episodes and zero-displacement goal","old predictor is a four-action heuristic against ten-action realization","isolated planar simulator","no controller or deployment authority"]}; out=(CONFIG.parent/c["outputs"]["evidence"]).resolve(); out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8"); print(json.dumps({k:v for k,v in evidence.items() if k!="records"},indent=2,sort_keys=True)); return 0 if passed else 1
if __name__=="__main__": raise SystemExit(child() if "--digest" in sys.argv else main())
