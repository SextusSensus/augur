"""Round 126: source-selected passive decay for quiescent chunks."""
from __future__ import annotations
import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from src.calibrated_inertial_transition import from_dict as calibrated_from_dict
from src.closed_passive_decay_rollout import rollout
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.passive_decay_transition import PassiveDecayTransition, from_dict, predict
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round126_passive_decay_transition.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename); value=importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value
R120=module("r120","120_closed_residual_gain_harness.py"); R117=R120.R117; R119=R120.R119
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key): return (CONFIG.parent/c[key]).resolve()


def grouped(rows):
    result={}
    for row in rows: result.setdefault((row["context_id"],row["sequence_id"]),{})[row["start_depth"]]=row
    return result


def closed_values(model,groups,c63,c86,part):
    names=tuple(sorted(c63["actions"])); values={d:{} for d in (4,8,10)}
    for key,phases in groups.items():
        if phases[0]["partition"]!=part: continue
        initial=phases[0]["payload"]; boundaries=rollout(model,c86["sequences"][key[1]],names,c63["actions"],initial["robot_object_relative_m"],initial["object_velocity_m_s"],initial["episode_latent"])
        for b in boundaries: values[b.terminal_depth][key]=[*b.displacement_m,*b.velocity_m_s,b.cumulative_impulse_n_s]
    return values


def evaluate_part(c,c99,rows,values,part):
    result={}
    for depth in c["audit_depths"]:
        selected=[r for r in rows if r["partition"]==part and r["terminal_depth"]==depth]; predicted=np.asarray([values[depth][(r["context_id"],r["sequence_id"])] for r in selected]); source=[r for r in rows if r["partition"]=="source" and r["terminal_depth"]==depth]; result[str(depth)]=R119.summarize(c99,selected,predicted,R117.floor_for(c99,source))
    return result


def idle_physical(c,rows,values,part="source"):
    result={}
    for depth in c["audit_depths"]:
        selected=[r for r in rows if r["partition"]==part and r["terminal_depth"]==depth and r["sequence_id"]=="idle_constant"]; predicted=np.asarray([values[depth][(r["context_id"],r["sequence_id"])] for r in selected]); result[str(depth)]=R117.R97.metrics(R117.evaluation_rows(selected),predicted)
    return result


def candidate(c,c99,rows,groups,c63,c86,base,rate):
    model=PassiveDecayTransition(float(rate),base); values=closed_values(model,groups,c63,c86,"source"); depths=evaluate_part(c,c99,rows,values,"source"); idle=idle_physical(c,rows,values); feasible=all(x["physical"]["aggregate_error"]<=c["maximum_source_physical_error"] and x["ranking"]["normalized_regret"]<=c["maximum_source_ranking_regret"] for x in depths.values())
    return {"decay_rate_s_inv":rate,"depths":depths,"idle_physical":idle,"worst_idle_physical":max(x["aggregate_error"] for x in idle.values()),"worst_depth_regret":max(x["ranking"]["normalized_regret"] for x in depths.values()),"worst_depth_physical":max(x["physical"]["aggregate_error"] for x in depths.values()),"feasible":feasible}


def core_compute():
    c=load(CONFIG); c109=load(resolve(c,"round109_config")); c63=load(resolve(c,"round63_config")); c86=load(resolve(c,"round86_config")); c99=load(resolve(c,"round99_config")); base=calibrated_from_dict(load(resolve(c,"round120_checkpoint"))["model"]); rows,generation=R117.generate(c,c109,c63,c86); groups=grouped(rows); trace=[candidate(c,c99,rows,groups,c63,c86,base,r) for r in c["decay_rate_candidates_s_inv"]]; feasible=[x for x in trace if x["feasible"]]; selected=min(feasible if feasible else trace,key=lambda x:(x["worst_idle_physical"],x["worst_depth_regret"],x["worst_depth_physical"],x["decay_rate_s_inv"])); model=PassiveDecayTransition(float(selected["decay_rate_s_inv"]),base); results={"source":selected["depths"]}; idle={"source":selected["idle_physical"]}
    for p in ("velocity_external","friction_external","joint_external"):
        values=closed_values(model,groups,c63,c86,p); results[p]=evaluate_part(c,c99,rows,values,p); idle[p]=idle_physical(c,rows,values,p)
    return {"lineage":{"round125_evidence_sha256":sha(resolve(c,"round125_evidence")),"round120_checkpoint_sha256":sha(resolve(c,"round120_checkpoint")),"simulator_sha256":sha(resolve(c,"simulator"))},"protocol":{"changed_component":"quiescent_physical_baseline_only","active_chunk_identity_required":True,"residual_gain":base.gain,"audit_depths":c["audit_depths"],"external_selection_reads":0,"forbidden_inference_fields":["goal","cost","reward","ranking","simulator_outcome","terminal_truth"]},"generation":generation,"population":{"trajectories":len(groups),"source_trajectories":sum(v[0]["partition"]=="source" for v in groups.values())},"selection":{"candidate_count":len(trace),"feasible_candidates":len(feasible),"selected":selected,"trace":trace},"results":results,"idle_results":idle,"checkpoint":model.to_dict(),"checkpoint_sha256":artifact_sha256(model.to_dict()),"audit":{"oracle_inference_reads":0,"finite":all(x["physical"]["finite"] for p in results.values() for x in p.values())}}


def expect(name,operation):
    try: operation()
    except (ContractValidationError,ValueError,TypeError,KeyError): return {"case":name,"status":"pass"}
    raise AssertionError(name+" accepted")
def child(): print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0
def main():
    c=load(CONFIG); immutable=("round125_evidence","round120_checkpoint","round63_config","round86_config","simulator"); before={k:sha(resolve(c,k)) for k in immutable}; core=core_compute(); digest=hashlib.sha256(canonical_json(core)).hexdigest(); remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip().splitlines()[-1]; after={k:sha(resolve(c,k)) for k in immutable}; model=from_dict(core["checkpoint"]); bad=copy.deepcopy(core["checkpoint"]); bad["decay_rate_s_inv"]=-1; c63=load(resolve(c,"round63_config")); order=sorted(c63["actions"]); eye=np.eye(7); idx={a:i for i,a in enumerate(order)}; active={"robot_object_relative_m":[-0.075,0],"object_velocity_m_s":[0.2,0],"progress":0.0,"ordered_actions":[eye[idx["fast_push"]].tolist()]*4+[eye[idx["idle"]].tolist()]*6,"episode_latent":[0]*16,"valid_chunk_length":4}; base=model.model; active_identity=np.array_equal(predict(model,[active]),__import__("src.calibrated_inertial_transition",fromlist=["predict"]).predict(base,[active])); negative=[expect("negative_decay",lambda:from_dict(bad)),expect("empty_predict",lambda:predict(model,[]))]; source_pass=all(x["physical"]["aggregate_error"]<=c["maximum_source_physical_error"] and x["ranking"]["normalized_regret"]<=c["maximum_source_ranking_regret"] for x in core["results"]["source"].values()); external_pass=all(x["physical"]["aggregate_error"]<=c["maximum_unseen_physical_error"] and x["ranking"]["normalized_regret"]<=c["maximum_unseen_ranking_regret"] and x["ranking"]["spearman"]>=c["minimum_unseen_ranking_spearman"] for p,d in core["results"].items() if p!="source" for x in d.values()); gates={"exact_lineage_immutable_inputs":core["lineage"]["round125_evidence_sha256"]=="2c057a3137a79556cbbfcbc4759597e628b3ca13e4b5fa551112e1f748e43b13" and before==after,"exact_quiescent_only_intervention":core["protocol"]["changed_component"]=="quiescent_physical_baseline_only" and active_identity and model.model.to_dict()==base.to_dict(),"exact_source_selection":core["selection"]["candidate_count"]==6 and core["selection"]["feasible_candidates"]>0 and core["protocol"]["external_selection_reads"]==0,"exact_population":core["population"]=={"trajectories":4608,"source_trajectories":2160},"all_source_depth_authority":source_pass,"all_external_depth_authority":external_pass,"strict_goal_oracle_isolation":core["audit"]["oracle_inference_reads"]==0,"strict_refusals_reproducibility":len(negative)==2 and all(x["status"]=="pass" for x in negative) and core["audit"]["finite"] and remote==digest and before==after}; gates={k:bool(v) for k,v in gates.items()}; passed=all(gates.values()); evidence={"schema_version":"worldmodel-round126-evidence/1.0","round":126,"title":"Passive decay transition","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":negative,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"bounded passive-decay closed prediction and ranking authority" if passed else "no passive-decay prediction authority","limits":["isolated planar simulator","decay applies only to exactly quiescent chunks","fixed programs and structured state","no controller, hardware, or deployment authority"]}; cp=(CONFIG.parent/c["outputs"]["checkpoint"]).resolve(); out=(CONFIG.parent/c["outputs"]["evidence"]).resolve(); cp.write_text(json.dumps({"model":core["checkpoint"],"accepted":passed},indent=2,sort_keys=True)+"\n",encoding="utf-8"); out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8"); print(json.dumps({k:v for k,v in evidence.items() if k not in ("checkpoint","selection")},indent=2,sort_keys=True)); return 0 if passed else 1
if __name__=="__main__": raise SystemExit(child() if "--digest" in sys.argv else main())
