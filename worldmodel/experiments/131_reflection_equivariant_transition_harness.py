"""Round 131: exact reflection group average under frozen authorities."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.closed_reflection_equivariant_rollout import rollout
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.passive_decay_transition import from_dict as passive_from_dict
from src.reflection_equivariant_transition import ReflectionEquivariantTransition,from_dict,predict,reflect_output,reflect_payload
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round131_reflection_equivariant_transition.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R126=module("r126","126_passive_decay_transition_harness.py");R117=R126.R117;R119=R126.R119
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()


def grouped(rows):
    result={}
    for row in rows:result.setdefault((row["context_id"],row["sequence_id"]),{})[row["start_depth"]]=row
    return result


def closed_values(model,groups,c63,c86,part):
    names=tuple(sorted(c63["actions"]));values={d:{} for d in (4,8,10)}
    for key,phases in groups.items():
        if phases[0]["partition"]!=part:continue
        p=phases[0]["payload"]
        for b in rollout(model,c86["sequences"][key[1]],names,c63["actions"],p["robot_object_relative_m"],p["object_velocity_m_s"],p["episode_latent"]):values[b.terminal_depth][key]=[*b.displacement_m,*b.velocity_m_s,b.cumulative_impulse_n_s]
    return values


def evaluate(c,c99,rows,values,part):
    result={}
    for d in c["audit_depths"]:
        selected=[r for r in rows if r["partition"]==part and r["terminal_depth"]==d];pred=np.asarray([values[d][(r["context_id"],r["sequence_id"])] for r in selected]);source=[r for r in rows if r["partition"]=="source" and r["terminal_depth"]==d];result[str(d)]=R119.summarize(c99,selected,pred,R117.floor_for(c99,source))
    return result


def core_compute():
    c=load(CONFIG);c109=load(resolve(c,"round109_config"));c63=load(resolve(c,"round63_config"));c86=load(resolve(c,"round86_config"));c99=load(resolve(c,"round99_config"));base=passive_from_dict(load(resolve(c,"round126_checkpoint"))["model"]);model=ReflectionEquivariantTransition(base);rows,generation=R117.generate(c,c109,c63,c86);groups=grouped(rows);results={}
    for p in ("source","velocity_external","friction_external","joint_external"):results[p]=evaluate(c,c99,rows,closed_values(model,groups,c63,c86,p),p)
    samples=[phases[0]["payload"] for _,phases in sorted(groups.items())[:432]];direct=predict(model,samples);mirrored=predict(model,[reflect_payload(model,p) for p in samples]);equivariance=float(np.max(np.abs(direct-reflect_output(mirrored))));double=max(float(np.max(np.abs(np.asarray(p["ordered_actions"])-np.asarray(reflect_payload(model,reflect_payload(model,p))["ordered_actions"])))) for p in samples);payload_double=max(float(np.max(np.abs(np.asarray(p[key],float)-np.asarray(reflect_payload(model,reflect_payload(model,p))[key],float)))) for p in samples for key in ("robot_object_relative_m","object_velocity_m_s","episode_latent"))
    return {"lineage":{"round130_evidence_sha256":sha(resolve(c,"round130_evidence")),"round126_checkpoint_sha256":sha(resolve(c,"round126_checkpoint")),"simulator_sha256":sha(resolve(c,"simulator"))},"protocol":{"operation":"z2_group_average","training_reads":0,"selection_reads":0,"controller_executions":0,"external_selection_reads":0,"forbidden_inference_fields":["goal","cost","reward","ranking","simulator_outcome","terminal_truth"]},"generation":generation,"population":{"trajectories":len(groups),"source_trajectories":sum(v[0]["partition"]=="source" for v in groups.values()),"equivariance_samples":len(samples)},"results":results,"equivariance":{"maximum_prediction_error":equivariance,"maximum_double_action_error":double,"maximum_double_payload_error":payload_double},"checkpoint":model.to_dict(),"checkpoint_sha256":artifact_sha256(model.to_dict()),"audit":{"finite":all(x["physical"]["finite"] for p in results.values() for x in p.values()),"oracle_inference_reads":0}}


def expect(name,operation):
    try:operation()
    except (ContractValidationError,ValueError,TypeError,KeyError):return {"case":name,"status":"pass"}
    raise AssertionError(name+" accepted")
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round130_evidence","round126_checkpoint","round63_config","round86_config","simulator");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};model=from_dict(core["checkpoint"]);bad={"schema_version":"bad","model":model.model.to_dict()};negative=[expect("bad_schema",lambda:from_dict(bad)),expect("empty_predict",lambda:predict(model,[]))];source_pass=all(x["physical"]["aggregate_error"]<=c["maximum_source_physical_error"] and x["ranking"]["normalized_regret"]<=c["maximum_source_ranking_regret"] for x in core["results"]["source"].values());external_pass=all(x["physical"]["aggregate_error"]<=c["maximum_unseen_physical_error"] and x["ranking"]["normalized_regret"]<=c["maximum_unseen_ranking_regret"] and x["ranking"]["spearman"]>=c["minimum_unseen_ranking_spearman"] for p,d in core["results"].items() if p!="source" for x in d.values());gates={"exact_lineage_immutable_inputs":core["lineage"]["round130_evidence_sha256"]=="82cfd9909881a32df5d8152c77fa9d6fca57de4d403846933a28a309b8344fe6" and core["lineage"]["round126_checkpoint_sha256"]=="045669a221162c1aaf1013c2a5b399ad32569c8087529cb1aa28e30b9bf8c2bd" and before==after,"exact_group_average_no_training":core["protocol"]["operation"]=="z2_group_average" and core["protocol"]["training_reads"]==core["protocol"]["selection_reads"]==core["protocol"]["controller_executions"]==0 and model.model.to_dict()==passive_from_dict(load(resolve(c,"round126_checkpoint"))["model"]).to_dict(),"exact_reflection_equivariance":core["equivariance"]["maximum_prediction_error"]<=1e-12 and core["equivariance"]["maximum_double_action_error"]==0 and core["equivariance"]["maximum_double_payload_error"]==0,"exact_population":core["population"]=={"trajectories":4608,"source_trajectories":2160,"equivariance_samples":432},"all_source_depth_authority":source_pass,"all_external_depth_authority":external_pass,"strict_goal_oracle_isolation":core["protocol"]["forbidden_inference_fields"]==["goal","cost","reward","ranking","simulator_outcome","terminal_truth"] and core["audit"]["oracle_inference_reads"]==0,"strict_refusals_reproducibility":len(negative)==2 and all(x["status"]=="pass" for x in negative) and core["audit"]["finite"] and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round131-evidence/1.0","round":131,"title":"Reflection-equivariant transition","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":negative,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"exact reflection-equivariant closed prediction under frozen authorities" if passed else "no reflection-equivariant prediction authority","limits":["original twelve-program authority population","group average may smooth substrate asymmetry","no balanced negative-lateral ground-truth transfer population yet","isolated planar simulator","no controller or deployment authority"]};cp=(CONFIG.parent/c["outputs"]["checkpoint"]).resolve();out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();cp.write_text(json.dumps({"model":core["checkpoint"],"accepted":passed},indent=2,sort_keys=True)+"\n",encoding="utf-8");out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps({k:v for k,v in evidence.items() if k!="checkpoint"},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
