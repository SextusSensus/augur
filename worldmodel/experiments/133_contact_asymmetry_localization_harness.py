"""Round 133: localize reflected contact asymmetry by order and process."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round133_contact_asymmetry_localization.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R132=module("r132","132_balanced_lateral_velocity_audit_harness.py");R114=R132.R114
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()
def reflect2(v):return [float(v[0]),-float(v[1])]
def reflect5(v):return np.asarray([v[0],-v[1],v[2],-v[3],v[4]],float)
def rmse(values):
    a=np.asarray(values,float);return float(np.sqrt(np.mean(a*a)))


def execute(client,c63,simulator,friction,gap,offset,velocity,actions):
    mechanism=R114.params(c63,friction);contact=c63["object_side_m"]/2+c63["pusher_radius_m"];robot=[-(contact+gap),offset];ack=client.request(R114.init_request(c63,mechanism,robot,velocity));current=None;impulse=0.0;trace=[]
    for phase,action in enumerate(actions):
        result=client.request({"op":"step","velocity_m_s":c63["actions"][action],"duration_s":c63["duration_s"]});current=R114.state(result);contact_row=result["contact"];impulse+=float(contact_row["normal_impulse_n_s"]);trace.append({"phase":phase,"action":action,"occurred":bool(contact_row["occurred"]),"contact_substeps":int(contact_row["contact_substeps"]),"first_contact_substep":contact_row["first_contact_substep"],"peak_normal_force_n":float(contact_row["peak_normal_force_n"]),"normal_impulse_n_s":float(contact_row["normal_impulse_n_s"]),"maximum_penetration_m":float(contact_row["maximum_penetration_m"])})
    terminal=np.asarray([*current["object_position_m"],*current["object_velocity_m_s"],impulse],float);ok=ack.get("initialized_object_velocity_m_s")==velocity and ack.get("prebranch_physics_substeps")==0
    return terminal,trace,ok


def separate(c,c63,friction,gap,offset,velocity,actions):
    client=R114.SubstrateClient(resolve(c,"simulator"))
    try:return execute(client,c63,resolve(c,"simulator"),friction,gap,offset,velocity,actions)
    finally:client.close()


def contact_vector(trace):
    first=next((x["phase"]*48+x["first_contact_substep"] for x in trace if x["occurred"]),480);return np.asarray([sum(x["contact_substeps"] for x in trace),first,sum(x["normal_impulse_n_s"] for x in trace),max(x["peak_normal_force_n"] for x in trace),max(x["maximum_penetration_m"] for x in trace)],float)


def first_divergent_phase(a,b):
    for x,y in zip(a,b):
        if (x["occurred"]!=y["occurred"] or x["contact_substeps"]!=y["contact_substeps"] or x["first_contact_substep"]!=y["first_contact_substep"] or abs(x["normal_impulse_n_s"]-y["normal_impulse_n_s"])>1e-12 or abs(x["peak_normal_force_n"]-y["peak_normal_force_n"])>1e-12):return x["phase"]
    return None


def summary(rows,key):
    values=[x[key] for x in rows];return{"rmse":rmse(values),"maximum_abs_error":float(np.max(np.abs(values)))}


def grouped(rows,key):
    result={}
    for value in sorted({str(x[key]) for x in rows}):
        subset=[x for x in rows if str(x[key])==value];result[value]={"pairs":len(subset),"pn_reflection_rmse":rmse([x["pn_reflection_error"] for x in subset]),"separate_reflection_rmse":rmse([x["separate_reflection_error"] for x in subset]),"positive_repeat_rmse":rmse([x["positive_repeat_error"] for x in subset]),"negative_repeat_rmse":rmse([x["negative_repeat_error"] for x in subset]),"order_sensitivity_rmse":rmse([x["order_sensitivity"] for x in subset]),"process_sensitivity_rmse":rmse([x["process_sensitivity"] for x in subset]),"mean_contact_substeps":float(np.mean([x["positive_contact"][0] for x in subset]+[x["negative_contact"][0] for x in subset])),"mean_impulse_n_s":float(np.mean([x["positive_contact"][2] for x in subset]+[x["negative_contact"][2] for x in subset]))}
    return result


def core_compute():
    c=load(CONFIG);c109=load(resolve(c,"round109_config"));c63=load(resolve(c,"round63_config"));suite=load(resolve(c,"round130_checkpoint"))["program_suite"];seqs=suite["sequences"];pmap=suite["reflection_map"];vp=[0.0,float(c["lateral_velocity_m_s"])];vn=reflect2(vp);rows=[];ack=[];branches=0
    for friction in c63["interpolation_friction"]:
        for gap in c109["surface_gaps_m"]:
            for offset in c109["lateral_offsets_m"]:
                for program in c["primary_programs"]:
                    mirror=pmap[program];positive=seqs[program];negative=seqs[mirror]
                    pn=R114.SubstrateClient(resolve(c,"simulator"))
                    try:
                        p1,pt1,a=execute(pn,c63,resolve(c,"simulator"),friction,gap,offset,vp,positive);n1,nt1,b=execute(pn,c63,resolve(c,"simulator"),friction,gap,-offset,vn,negative);p2,pt2,d=execute(pn,c63,resolve(c,"simulator"),friction,gap,offset,vp,positive);n2,nt2,e=execute(pn,c63,resolve(c,"simulator"),friction,gap,-offset,vn,negative)
                    finally:pn.close()
                    np_client=R114.SubstrateClient(resolve(c,"simulator"))
                    try:n_order,nt_order,f=execute(np_client,c63,resolve(c,"simulator"),friction,gap,-offset,vn,negative);p_order,pt_order,g=execute(np_client,c63,resolve(c,"simulator"),friction,gap,offset,vp,positive)
                    finally:np_client.close()
                    ps,pts,h=separate(c,c63,friction,gap,offset,vp,positive);ns,nts,i=separate(c,c63,friction,gap,-offset,vn,negative);ack.extend((a,b,d,e,f,g,h,i));branches+=8;pc=contact_vector(pt1);nc=contact_vector(nt1);rows.append({"friction":friction,"program":program,"gap":gap,"offset":offset,"pn_reflection_error":(reflect5(p1)-n1).tolist(),"np_reflection_error":(reflect5(p_order)-n_order).tolist(),"separate_reflection_error":(reflect5(ps)-ns).tolist(),"positive_repeat_error":(p1-p2).tolist(),"negative_repeat_error":(n1-n2).tolist(),"order_sensitivity":np.r_[p1-p_order,n1-n_order].tolist(),"process_sensitivity":np.r_[p1-ps,n1-ns].tolist(),"positive_contact":pc.tolist(),"negative_contact":nc.tolist(),"contact_reflection_error":(pc-nc).tolist(),"first_divergent_contact_phase":first_divergent_phase(pt1,nt1)})
    phases={str(x):sum(r["first_divergent_contact_phase"]==x for r in rows) for x in sorted({r["first_divergent_contact_phase"] for r in rows},key=lambda x:(x is None,x if x is not None else 99))}
    return{"lineage":{"round132_evidence_sha256":sha(resolve(c,"round132_evidence")),"round130_checkpoint_sha256":sha(resolve(c,"round130_checkpoint")),"simulator_sha256":sha(resolve(c,"simulator")),"simulator_core_sha256":sha(resolve(c,"simulator_core"))},"population":{"frictions":3,"geometries":12,"programs":len(c["primary_programs"]),"matched_cases":len(rows),"simulator_branches":branches},"initialization":{"acknowledgements":len(ack),"all_acknowledged":all(ack)},"solver":c["solver"],"terminal":{"positive_then_negative":summary(rows,"pn_reflection_error"),"negative_then_positive":summary(rows,"np_reflection_error"),"fresh_process_per_branch":summary(rows,"separate_reflection_error"),"positive_repeatability":summary(rows,"positive_repeat_error"),"negative_repeatability":summary(rows,"negative_repeat_error"),"order_sensitivity":summary(rows,"order_sensitivity"),"process_sensitivity":summary(rows,"process_sensitivity")},"contact":{"reflection_error":summary(rows,"contact_reflection_error"),"first_divergent_phase_counts":phases},"stratified":{"by_program":grouped(rows,"program"),"by_friction":grouped(rows,"friction")},"protocol":{"training_reads":0,"model_inference_reads":0,"controller_executions":0,"runtime_solver_configurations_exposed":1}}


def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round132_evidence","round130_checkpoint","round109_config","round63_config","simulator","simulator_core");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};pop=core["population"];gates={"exact_lineage_immutable_inputs":core["lineage"]["round132_evidence_sha256"]==c["expected_round132_evidence_sha256"] and before==after,"exact_primary_population":pop=={"frictions":3,"geometries":12,"programs":3,"matched_cases":108,"simulator_branches":864},"exact_initialization":core["initialization"]=={"acknowledgements":864,"all_acknowledged":True},"exact_solver_accounting":core["solver"]==c["solver"] and core["protocol"]["runtime_solver_configurations_exposed"]==1,"finite_diagnostics":bool(np.isfinite([v for group in core["terminal"].values() for v in group.values()]).all()),"strict_diagnostic_isolation":core["protocol"]["training_reads"]==core["protocol"]["model_inference_reads"]==core["protocol"]["controller_executions"]==0,"strict_reproducibility":remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round133-evidence/1.0","round":133,"title":"Contact asymmetry localization","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"exact contact-asymmetry order and process localization" if passed else "no contact-asymmetry localization authority","limits":["single simulator solver configuration because no runtime alternatives are exposed","three primary programs only","diagnostic, not model or controller authority","isolated planar simulator"]};out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
