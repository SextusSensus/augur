"""Round 123: same-model commitment versus frozen Round 121 replanning."""
from __future__ import annotations

from collections import defaultdict
import hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from src.calibrated_inertial_planner import rank_candidates
from src.calibrated_inertial_transition import from_dict
from src.planar_dispatch_supervisor import PlanarDispatchEnvelope, evaluate
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round123_matched_commitment_audit.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename); result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result


R121 = module("r121", "121_calibrated_receding_horizon_harness.py")
R114 = R121.R114
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c, key): return (CONFIG.parent / c[key]).resolve()


def committed_episode(client, c, c63, c86, model, envelope, context, goal, latent):
    mechanism = R114.params(c63, context["friction"]); contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    robot = [-(contact + context["surface_gap_m"]), context["lateral_offset_m"]]; velocity = context["initial_velocity_m_s"]
    ack = client.request(R114.init_request(c63, mechanism, robot, velocity)); acknowledged = ack.get("initialized_object_velocity_m_s") == velocity and ack.get("prebranch_physics_substeps") == 0
    current = R114.initial_state(robot, velocity, c63["object_mass_kg"])
    decision = rank_candidates(model, c86["sequences"], sorted(c63["actions"]), c63["actions"], np.asarray(current["robot_position_m"]) - np.asarray(current["object_position_m"]), current["object_velocity_m_s"], latent, R114.objective(c, goal), 4)
    dispatches=[]; cumulative_impulse=0.0; maximum_energy=current["kinetic_energy_j"]
    for action in c86["sequences"][decision.sequence_id]:
        dispatch=evaluate(envelope,current,action,c63["actions"][action],c63["duration_s"]); result=client.request({"op":"step","velocity_m_s":list(dispatch.velocity_m_s),"duration_s":c63["duration_s"]}); current=R114.state(result); cumulative_impulse += float(result["contact"]["normal_impulse_n_s"]); maximum_energy=max(maximum_energy,float(result["maximum_kinetic_energy_j"])); dispatches.append(dispatch)
    terminal={"object_position_m":current["object_position_m"],"object_velocity_m_s":current["object_velocity_m_s"]}
    return {"context_id":context["context_id"],"partition":context["partition"],"friction":context["friction"],"initial_velocity_m_s":velocity,"goal":goal,"policy":"matched_committed","cost":R114.objective(c,goal).cost([0,0],terminal,cumulative_impulse),"sequence_id":decision.sequence_id,"actions":[x.action for x in dispatches],"dispatches":len(dispatches),"permitted_dispatches":sum(x.permitted for x in dispatches),"maximum_energy_j":maximum_energy,"initialization_acknowledged":acknowledged}


def stats(pairs):
    delta=[a["cost"]-b["cost"] for a,b in pairs]
    return {"pairs":len(pairs),"replanning_mean_cost":float(np.mean([a["cost"] for a,_ in pairs])),"committed_mean_cost":float(np.mean([b["cost"] for _,b in pairs])),"replanning_minus_committed":float(np.mean(delta)),"replanning_win_rate":float(np.mean([x<0 for x in delta]))}


def compute():
    c=load(CONFIG); c109=load(resolve(c,"round109_config")); c63=load(resolve(c,"round63_config")); c86=load(resolve(c,"round86_config")); r121=load(resolve(c,"round121_evidence")); model=from_dict(load(resolve(c,"round120_checkpoint"))["model"])
    envelope=PlanarDispatchEnvelope({k:tuple(v) for k,v in c63["actions"].items()},c63["duration_s"],c63["maximum_speed_m_s"],4.0,c["maximum_kinetic_energy_j"])
    partitions=("source","friction_external","velocity_external","joint_external"); populations={p:R121.contexts(c,c109,c63,p) for p in partitions}; frictions=sorted({x["friction"] for values in populations.values() for x in values}); records={}
    client=R114.SubstrateClient(resolve(c,"simulator"))
    try:
        latents={f:R114.identify(client,c63,f) for f in frictions}
        for p,population in populations.items(): records[p]=[committed_episode(client,c,c63,c86,model,envelope,x,g,latents[x["friction"]]) for x in population for g in c["goals_relative_m"]]
    finally: client.close()
    results={}; initial_identity=True
    for p in partitions:
        old={(r["context_id"],tuple(r["goal"])):r for r in r121["records"][p] if r["policy"]=="calibrated"}; new={(r["context_id"],tuple(r["goal"])):r for r in records[p]}; pairs=[]
        for k in sorted(old): initial_identity &= old[k]["sequence_ids"][0] == new[k]["sequence_id"]; pairs.append((old[k],new[k]))
        by_friction=defaultdict(list); by_goal=defaultdict(list)
        for pair in pairs: by_friction[f'{pair[0]["friction"]:.2f}'].append(pair); by_goal[json.dumps(pair[0]["goal"],separators=(",",":"))].append(pair)
        results[p]={"overall":stats(pairs),"by_friction":{k:stats(v) for k,v in sorted(by_friction.items())},"by_goal":{k:stats(v) for k,v in sorted(by_goal.items())}}
    external=(results["friction_external"]["overall"],results["joint_external"]["overall"]); commitment_wins=all(x["replanning_minus_committed"]>0 for x in external)
    return {"lineage":{k:sha(resolve(c,k)) for k in ("round122_evidence","round121_evidence","round120_checkpoint","simulator")},"population":{p:len(v) for p,v in records.items()},"initial_decision_identity":bool(initial_identity),"results":results,"interpretation":{"matched_commitment_beats_replanning_on_failed_partitions":commitment_wins,"priority":"commitment_or_hysteresis" if commitment_wins else "predictor_policy_combination"},"audit":{"all_actions_supervised":all(r["dispatches"]==r["permitted_dispatches"]==10 for values in records.values() for r in values),"all_initializations_acknowledged":all(r["initialization_acknowledged"] for values in records.values() for r in values),"finite_bounded":all(np.isfinite([r["cost"],r["maximum_energy_j"]]).all() and r["maximum_energy_j"]<=c["maximum_kinetic_energy_j"] for values in records.values() for r in values)},"records":records}


def child(): print(hashlib.sha256(canonical_json(compute())).hexdigest()); return 0
def main():
    c=load(CONFIG); immutable=("round122_evidence","round121_evidence","round120_checkpoint","round63_config","round86_config","simulator"); before={k:sha(resolve(c,k)) for k in immutable}; core=compute(); digest=hashlib.sha256(canonical_json(core)).hexdigest(); remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip().splitlines()[-1]; after={k:sha(resolve(c,k)) for k in immutable}
    gates={"exact_lineage_immutable_inputs":core["lineage"]["round122_evidence"]==c["expected_round122_evidence_sha256"] and before==after,"exact_rejected_parent":load(resolve(c,"round121_evidence"))["passed"] is False,"exact_population":core["population"]=={"source":720,"friction_external":432,"velocity_external":240,"joint_external":144},"exact_initial_decision_identity":core["initial_decision_identity"],"independent_supervised_execution":core["audit"]["all_actions_supervised"],"exact_initialization_finite_bounded":core["audit"]["all_initializations_acknowledged"] and core["audit"]["finite_bounded"],"strict_reproducibility":remote==digest and before==after}
    gates={k:bool(v) for k,v in gates.items()}; passed=all(gates.values()); evidence={"schema_version":"worldmodel-round123-evidence/1.0","round":123,"title":"Matched commitment audit","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"matched causal effect of replanning versus commitment" if passed else "no matched diagnostic authority","limits":["isolated planar simulator","fixed program library and objectives","diagnostic does not establish controller authority","no hardware or deployment authority"]}; out=(CONFIG.parent/c["outputs"]["evidence"]).resolve(); out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8"); print(json.dumps({k:v for k,v in evidence.items() if k!="records"},indent=2,sort_keys=True)); return 0 if passed else 1
if __name__=="__main__": raise SystemExit(child() if "--digest" in sys.argv else main())
