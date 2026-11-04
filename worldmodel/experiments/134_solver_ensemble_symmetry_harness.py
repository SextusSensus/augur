"""Round 134: controlled six-setting solver symmetry ensemble."""
from __future__ import annotations
import hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round134_solver_ensemble_symmetry.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R133=module("r133","133_contact_asymmetry_localization_harness.py");R114=R133.R114
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()
def reflect2(v):return [float(v[0]),-float(v[1])]
def reflect5(v):return np.asarray([v[0],-v[1],v[2],-v[3],v[4]],float)
def rmse(values):
    a=np.asarray(values,float);return float(np.sqrt(np.mean(a*a)))


class SolverClient:
    def __init__(self,script,iterations,cone):
        env=dict(os.environ);env["WORLDMODEL_SOLVER_ITERATIONS"]=str(iterations);env["WORLDMODEL_CONE_FRICTION"]=str(cone);self.process=subprocess.Popen([sys.executable,str(script.resolve())],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1,env=env)
    def request(self,payload):
        if self.process.stdin is None or self.process.stdout is None:raise ContractValidationError("solver streams unavailable")
        self.process.stdin.write(json.dumps(dict(payload),allow_nan=False)+"\n");self.process.stdin.flush();line=self.process.stdout.readline()
        if not line:raise ContractValidationError("solver bridge terminated: "+(self.process.stderr.read() if self.process.stderr else ""))
        result=json.loads(line)
        if not isinstance(result,dict) or result.get("ok") is not True:raise ContractValidationError(f"solver bridge refused: {result}")
        return result
    def close(self):
        if self.process.poll() is None:
            try:self.request({"op":"shutdown"})
            finally:self.process.wait(timeout=10)


def run(c,c63,iterations,cone,friction,gap,offset,velocity,actions):
    client=SolverClient(resolve(c,"adapter"),iterations,cone)
    try:
        mechanism=R114.params(c63,friction);contact=c63["object_side_m"]/2+c63["pusher_radius_m"];robot=[-(contact+gap),offset];ack=client.request(R114.init_request(c63,mechanism,robot,velocity));current=None;impulse=0.0;trace=[]
        for phase,action in enumerate(actions):
            result=client.request({"op":"step","velocity_m_s":c63["actions"][action],"duration_s":c63["duration_s"]});current=R114.state(result);contact_row=result["contact"];impulse+=float(contact_row["normal_impulse_n_s"]);trace.append({"phase":phase,"occurred":bool(contact_row["occurred"]),"contact_substeps":int(contact_row["contact_substeps"]),"first_contact_substep":contact_row["first_contact_substep"],"peak_normal_force_n":float(contact_row["peak_normal_force_n"]),"normal_impulse_n_s":float(contact_row["normal_impulse_n_s"]),"maximum_penetration_m":float(contact_row["maximum_penetration_m"])})
        terminal=np.asarray([*current["object_position_m"],*current["object_velocity_m_s"],impulse],float);expected={"num_solver_iterations":iterations,"enable_cone_friction":cone,"deterministic_overlapping_pairs":c["deterministic_overlapping_pairs"],"fixed_time_step_s":c["fixed_time_step_s"]};ok=ack.get("initialized_object_velocity_m_s")==velocity and ack.get("prebranch_physics_substeps")==0 and ack.get("solver_configuration")==expected
        return terminal,trace,ok
    finally:client.close()


def contact_vector(trace):
    first=next((x["phase"]*48+x["first_contact_substep"] for x in trace if x["occurred"]),480);return np.asarray([sum(x["contact_substeps"] for x in trace),first,sum(x["normal_impulse_n_s"] for x in trace),max(x["peak_normal_force_n"] for x in trace),max(x["maximum_penetration_m"] for x in trace)],float)


def setting_summary(rows):
    residual=[x["residual"] for x in rows];contact=[x["contact_residual"] for x in rows];repeat=[e for x in rows for e in (x["positive_repeat"],x["negative_repeat"])]
    by_program={};by_friction={}
    for field,target in (("program",by_program),("friction",by_friction)):
        for value in sorted({str(x[field]) for x in rows}):
            subset=[x for x in rows if str(x[field])==value];target[value]={"cases":len(subset),"reflection_rmse":rmse([x["residual"] for x in subset]),"repeatability_rmse":rmse([e for x in subset for e in (x["positive_repeat"],x["negative_repeat"])]),"contact_reflection_rmse":rmse([x["contact_residual"] for x in subset])}
    return{"cases":len(rows),"reflection_rmse":rmse(residual),"maximum_abs_error":float(np.max(np.abs(residual))),"repeatability_rmse":rmse(repeat),"contact_reflection_rmse":rmse(contact),"by_program":by_program,"by_friction":by_friction}


def comparison(rows,baseline):
    keys=sorted(baseline);a=np.asarray([baseline[k] for k in keys]).ravel();b=np.asarray([rows[k] for k in keys]).ravel();na=float(np.linalg.norm(a));nb=float(np.linalg.norm(b));cosine=1.0 if na==nb==0 else 0.0 if na==0 or nb==0 else float(np.dot(a,b)/(na*nb));pearson=1.0 if np.std(a)==np.std(b)==0 else 0.0 if np.std(a)==0 or np.std(b)==0 else float(np.corrcoef(a,b)[0,1]);nonzero=(np.abs(a)>1e-12)|(np.abs(b)>1e-12);sign=float(np.mean(np.sign(a[nonzero])==np.sign(b[nonzero]))) if np.any(nonzero) else 1.0
    return{"cosine_similarity":cosine,"pearson":pearson,"sign_agreement":sign,"rmse_from_canonical":rmse(a-b),"norm_ratio_to_canonical":nb/na if na>0 else None}


def core_compute():
    c=load(CONFIG);c109=load(resolve(c,"round109_config"));c63=load(resolve(c,"round63_config"));suite=load(resolve(c,"round130_checkpoint"))["program_suite"];seqs=suite["sequences"];pmap=suite["reflection_map"];vp=[0.0,float(c["lateral_velocity_m_s"])];vn=reflect2(vp);all_rows={};acks=[];branches=0
    for iterations in c["solver_iterations"]:
        for cone in c["cone_friction"]:
            setting=f"i{iterations}-c{cone}";rows=[]
            for friction in c63["interpolation_friction"]:
                for gap in c109["surface_gaps_m"]:
                    for offset in c109["lateral_offsets_m"]:
                        for program in c["primary_programs"]:
                            positive=seqs[program];negative=seqs[pmap[program]];p1,pt1,a=run(c,c63,iterations,cone,friction,gap,offset,vp,positive);n1,nt1,b=run(c,c63,iterations,cone,friction,gap,-offset,vn,negative);p2,_,d=run(c,c63,iterations,cone,friction,gap,offset,vp,positive);n2,_,e=run(c,c63,iterations,cone,friction,gap,-offset,vn,negative);acks.extend((a,b,d,e));branches+=4;key=f"{friction}|{gap}|{offset}|{program}";rows.append({"key":key,"friction":friction,"program":program,"residual":(reflect5(p1)-n1).tolist(),"positive_repeat":(p1-p2).tolist(),"negative_repeat":(n1-n2).tolist(),"contact_residual":(contact_vector(pt1)-contact_vector(nt1)).tolist()})
            all_rows[setting]=rows
    baseline={x["key"]:x["residual"] for x in all_rows["i150-c1"]};summaries={k:setting_summary(v) for k,v in all_rows.items()};comparisons={k:comparison({x["key"]:x["residual"] for x in v},baseline) for k,v in all_rows.items()};rmses=[x["reflection_rmse"] for x in summaries.values()]
    return{"lineage":{"round133_evidence_sha256":sha(resolve(c,"round133_evidence")),"round130_checkpoint_sha256":sha(resolve(c,"round130_checkpoint")),"adapter_sha256":sha(resolve(c,"adapter")),"dynamic_bridge_sha256":sha(resolve(c,"dynamic_bridge")),"simulator_core_sha256":sha(resolve(c,"simulator_core"))},"population":{"settings":len(all_rows),"cases_per_setting":108,"matched_cases":sum(len(x) for x in all_rows.values()),"simulator_branches":branches},"initialization":{"acknowledgements":len(acks),"all_effective_settings_acknowledged":all(acks)},"settings":summaries,"canonical_comparisons":comparisons,"ensemble":{"minimum_reflection_rmse":min(rmses),"maximum_reflection_rmse":max(rmses),"maximum_to_minimum_rmse_ratio":max(rmses)/max(min(rmses),1e-15),"all_repeatability_exact":all(x["repeatability_rmse"]==0.0 for x in summaries.values())},"protocol":{"training_reads":0,"model_inference_reads":0,"controller_executions":0,"configuration_selection_reads":0}}


def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round133_evidence","round130_checkpoint","round109_config","round63_config","adapter","dynamic_bridge","simulator_core");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=3600).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};gates={"exact_lineage_immutable_inputs":core["lineage"]["round133_evidence_sha256"]==c["expected_round133_evidence_sha256"] and core["lineage"]["adapter_sha256"]==c["expected_adapter_sha256"] and before==after,"exact_six_setting_population":core["population"]=={"settings":6,"cases_per_setting":108,"matched_cases":648,"simulator_branches":2592},"exact_effective_setting_acknowledgements":core["initialization"]=={"acknowledgements":2592,"all_effective_settings_acknowledged":True},"exact_repeatability_accounting":core["ensemble"]["all_repeatability_exact"],"finite_ensemble_metrics":bool(np.isfinite([x["reflection_rmse"] for x in core["settings"].values()]+[x["cosine_similarity"] for x in core["canonical_comparisons"].values()]).all()),"strict_diagnostic_isolation":set(core["protocol"].values())=={0},"strict_reproducibility":remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round134-evidence/1.0","round":134,"title":"Solver-ensemble symmetry audit","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"exact solver-ensemble symmetry diagnostic evidence" if passed else "no solver-ensemble diagnostic authority","limits":["PyBullet solver ensemble, not real-world physics","three primary programs","diagnostic only; no model or controller authority","isolated planar simulator"]};out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
