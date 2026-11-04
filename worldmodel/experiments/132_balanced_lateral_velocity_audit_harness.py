"""Round 132: fresh matched +/- lateral-velocity reflection audit."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.closed_passive_decay_rollout import rollout as passive_rollout
from src.closed_reflection_equivariant_rollout import rollout as equivariant_rollout
from src.passive_decay_transition import from_dict as passive_from_dict
from src.reflection_equivariant_transition import from_dict as equivariant_from_dict
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round132_balanced_lateral_velocity_audit.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R129=module("r129","129_reflection_equivariance_audit_harness.py");R114=R129.R114
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()
def reflect2(v):return [float(v[0]),-float(v[1])]
def reflect5(v):return np.asarray([v[0],-v[1],v[2],-v[3],v[4]],float)
def vector(boundary):return np.asarray([*boundary.displacement_m,*boundary.velocity_m_s,boundary.cumulative_impulse_n_s],float)


def ranks(values):
    values=np.asarray(values,float);order=np.argsort(values,kind="stable");result=np.empty(len(values),float);i=0
    while i<len(values):
        j=i+1
        while j<len(values) and values[order[j]]==values[order[i]]:j+=1
        result[order[i:j]]=(i+j-1)/2.0;i=j
    return result


def spearman(a,b):
    x=ranks(a);y=ranks(b);sx=float(np.std(x));sy=float(np.std(y))
    return 1.0 if sx==0.0 and sy==0.0 else 0.0 if sx==0.0 or sy==0.0 else float(np.corrcoef(x,y)[0,1])


def cost(objective,outcome):
    return float(objective.cost([0,0],{"object_position_m":outcome[:2],"object_velocity_m_s":outcome[2:4]},float(outcome[4])))


def summarize(errors):
    a=np.asarray(errors,float);return{"coordinate_rmse":np.sqrt(np.mean(a*a,axis=0)).tolist(),"aggregate_rmse":float(np.sqrt(np.mean(a*a))),"maximum_abs_error":float(np.max(np.abs(a)))}


def model_summary(branch_errors,symmetry_errors,records):
    regrets=[];correlations=[];mirror=[];selected_costs=[]
    for row in records:
        p=np.asarray(row["positive_predicted_costs"]);n=np.asarray(row["negative_predicted_costs"]);pa=np.asarray(row["positive_actual_costs"]);na=np.asarray(row["negative_actual_costs"]);names=row["programs"];pmap=row["reflection_map"]
        pi=int(np.argmin(p));ni=int(np.argmin(n));mirror.append(pmap[names[pi]]==names[ni])
        for prediction,actual in ((p,pa),(n,na)):
            selected=int(np.argmin(prediction));span=max(float(np.max(actual)-np.min(actual)),1e-12);regrets.append(float((actual[selected]-np.min(actual))/span));correlations.append(spearman(prediction,actual));selected_costs.append(float(actual[selected]))
    return{"physical_error":summarize(branch_errors),"reflection_error":summarize(symmetry_errors),"ranking":{"mean_normalized_regret":float(np.mean(regrets)),"mean_spearman":float(np.mean(correlations)),"selection_equivariance_rate":float(np.mean(mirror)),"mean_realized_selected_cost":float(np.mean(selected_costs)),"groups_per_sign":len(records)}}


def grouped_breakdown(details,key):
    result={}
    for label in sorted({str(x[key]) for x in details}):
        rows=[x for x in details if str(x[key])==label]
        result[label]={"pairs":len(rows),"substrate_reflection_rmse":summarize([x["substrate_error"] for x in rows])["aggregate_rmse"],"realized_paired_cost_mae":float(np.mean([abs(x["positive_actual_cost"]-x["negative_actual_cost"]) for x in rows])),"round126_physical_rmse":summarize([e for x in rows for e in x["round126_branch_errors"]])["aggregate_rmse"],"round131_physical_rmse":summarize([e for x in rows for e in x["round131_branch_errors"]])["aggregate_rmse"]}
    return result


def goal_breakdown(records,model_key):
    result={}
    for sign,predicted,actual in (("positive","positive_"+model_key+"_costs","positive_actual_costs"),("negative","negative_"+model_key+"_costs","negative_actual_costs")):
        regrets=[];rho=[];selected=[]
        for row in records:
            p=np.asarray(row[predicted]);a=np.asarray(row[actual]);i=int(np.argmin(p));span=max(float(np.max(a)-np.min(a)),1e-12);regrets.append(float((a[i]-np.min(a))/span));rho.append(spearman(p,a));selected.append(float(a[i]))
        result[sign]={"groups":len(records),"mean_normalized_regret":float(np.mean(regrets)),"mean_spearman":float(np.mean(rho)),"mean_realized_selected_cost":float(np.mean(selected))}
    return result


def execute(client,c,c63,friction,gap,offset,velocity,actions):
    mechanism=R114.params(c63,friction);contact=c63["object_side_m"]/2+c63["pusher_radius_m"];robot=[-(contact+gap),offset];ack=client.request(R114.init_request(c63,mechanism,robot,velocity));current=None;impulse=0.0
    for action in actions:
        result=client.request({"op":"step","velocity_m_s":c63["actions"][action],"duration_s":c63["duration_s"]});current=R114.state(result);impulse+=float(result["contact"]["normal_impulse_n_s"])
    outcome=np.asarray([*current["object_position_m"],*current["object_velocity_m_s"],impulse],float);ok=ack.get("initialized_object_velocity_m_s")==velocity and ack.get("prebranch_physics_substeps")==0
    return outcome,ok


def core_compute():
    c=load(CONFIG);c109=load(resolve(c,"round109_config"));c63=load(resolve(c,"round63_config"));suite=load(resolve(c,"round130_checkpoint"))["program_suite"];sequences=suite["sequences"];pmap=suite["reflection_map"];order=sorted(c63["actions"]);passive=passive_from_dict(load(resolve(c,"round126_checkpoint"))["model"]);equivariant=equivariant_from_dict(load(resolve(c,"round131_checkpoint"))["model"]);vp=[0.0,float(c["lateral_velocity_m_s"])];vn=reflect2(vp);op=R114.objective(c,c["goals_m"][0]);on=R114.objective(c,c["goals_m"][1]);frictions=c63["interpolation_friction"];client=R114.SubstrateClient(resolve(c,"simulator"));substrate_errors=[];objective_errors=[];ack=[];passive_branch=[];equivariant_branch=[];passive_symmetry=[];equivariant_symmetry=[];records=[];details=[]
    try:
        latents={f:R114.identify(client,c63,f) for f in frictions}
        for friction in frictions:
            latent=latents[friction]
            for gap in c109["surface_gaps_m"]:
                for offset in c109["lateral_offsets_m"]:
                    contact=c63["object_side_m"]/2+c63["pusher_radius_m"];rp=[-(contact+gap),offset];rn=reflect2(rp);row={"friction":friction,"gap":gap,"offset":offset,"programs":sorted(sequences),"reflection_map":pmap,"positive_actual_costs":[],"negative_actual_costs":[],"positive_passive_costs":[],"negative_passive_costs":[],"positive_equivariant_costs":[],"negative_equivariant_costs":[]}
                    for name in row["programs"]:
                        mirror=pmap[name];seq=sequences[name];mseq=sequences[mirror];ap,aok=execute(client,c,c63,friction,gap,offset,vp,seq);an,nok=execute(client,c,c63,friction,gap,-offset,vn,mseq);ack.extend((aok,nok));substrate_errors.append((reflect5(ap)-an).tolist());objective_errors.append(abs(cost(op,ap)-cost(on,reflect5(ap))))
                        pp=vector(passive_rollout(passive,seq,order,c63["actions"],rp,vp,latent)[-1]);pn=vector(passive_rollout(passive,mseq,order,c63["actions"],rn,vn,latent)[-1]);ep=vector(equivariant_rollout(equivariant,seq,order,c63["actions"],rp,vp,latent)[-1]);en=vector(equivariant_rollout(equivariant,mseq,order,c63["actions"],rn,vn,latent)[-1]);pbe=((pp-ap).tolist(),(pn-an).tolist());ebe=((ep-ap).tolist(),(en-an).tolist());se=(reflect5(ap)-an).tolist();passive_branch.extend(pbe);equivariant_branch.extend(ebe);passive_symmetry.append((reflect5(pp)-pn).tolist());equivariant_symmetry.append((reflect5(ep)-en).tolist());pac=cost(op,ap);nac=cost(on,an);row["positive_actual_costs"].append(pac);row["negative_actual_costs"].append(nac);row["positive_passive_costs"].append(cost(op,pp));row["negative_passive_costs"].append(cost(on,pn));row["positive_equivariant_costs"].append(cost(op,ep));row["negative_equivariant_costs"].append(cost(on,en));details.append({"mechanism_id":f"f{friction:.2f}","friction":friction,"program":name,"substrate_error":se,"positive_actual_cost":pac,"negative_actual_cost":nac,"round126_branch_errors":pbe,"round131_branch_errors":ebe})
                    records.append(row)
    finally:client.close()
    actual_mirror=[]
    for row in records:
        names=row["programs"];pi=int(np.argmin(row["positive_actual_costs"]));ni=int(np.argmin(row["negative_actual_costs"]));actual_mirror.append(pmap[names[pi]]==names[ni])
    passive_records=[{"programs":r["programs"],"reflection_map":pmap,"positive_actual_costs":r["positive_actual_costs"],"negative_actual_costs":r["negative_actual_costs"],"positive_predicted_costs":r["positive_passive_costs"],"negative_predicted_costs":r["negative_passive_costs"]} for r in records];equivariant_records=[{"programs":r["programs"],"reflection_map":pmap,"positive_actual_costs":r["positive_actual_costs"],"negative_actual_costs":r["negative_actual_costs"],"positive_predicted_costs":r["positive_equivariant_costs"],"negative_predicted_costs":r["negative_equivariant_costs"]} for r in records]
    return{"lineage":{"round131_evidence_sha256":sha(resolve(c,"round131_evidence")),"round131_checkpoint_sha256":sha(resolve(c,"round131_checkpoint")),"round130_checkpoint_sha256":sha(resolve(c,"round130_checkpoint")),"round126_checkpoint_sha256":sha(resolve(c,"round126_checkpoint")),"simulator_sha256":sha(resolve(c,"simulator"))},"population":{"frictions":len(frictions),"geometries":len(c109["surface_gaps_m"])*len(c109["lateral_offsets_m"]),"programs":len(sequences),"matched_pairs":len(substrate_errors),"simulator_branches":2*len(substrate_errors),"ranking_groups":len(records)},"initialization":{"all_acknowledged":all(ack),"acknowledgements":len(ack)},"substrate":{"reflection_error":summarize(substrate_errors),"objective_maximum_abs_symmetry_error":max(objective_errors),"realized_selection_equivariance_rate":float(np.mean(actual_mirror))},"round126":model_summary(passive_branch,passive_symmetry,passive_records),"round131":model_summary(equivariant_branch,equivariant_symmetry,equivariant_records),"stratified":{"by_mechanism":grouped_breakdown(details,"mechanism_id"),"by_friction":grouped_breakdown(details,"friction"),"by_program":grouped_breakdown(details,"program"),"by_goal":{"round126":goal_breakdown(records,"passive"),"round131":goal_breakdown(records,"equivariant")}},"protocol":{"training_reads":0,"selection_reads":0,"controller_executions":0,"paired_velocity_m_s":[vp,vn]}}


def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round131_evidence","round131_checkpoint","round130_checkpoint","round126_checkpoint","round109_config","round63_config","simulator");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};pop=core["population"];finite=np.isfinite([*core["substrate"]["reflection_error"]["coordinate_rmse"],*core["round126"]["physical_error"]["coordinate_rmse"],*core["round131"]["physical_error"]["coordinate_rmse"],core["round126"]["ranking"]["mean_spearman"],core["round131"]["ranking"]["mean_spearman"]]).all();gates={"exact_lineage_immutable_inputs":core["lineage"]["round131_evidence_sha256"]==c["expected_round131_evidence_sha256"] and core["lineage"]["round131_checkpoint_sha256"]==c["expected_round131_checkpoint_sha256"] and core["lineage"]["round130_checkpoint_sha256"]==c["expected_round130_checkpoint_sha256"] and before==after,"exact_balanced_population":pop=={"frictions":3,"geometries":12,"programs":15,"matched_pairs":540,"simulator_branches":1080,"ranking_groups":36},"exact_simulator_initialization":core["initialization"]=={"all_acknowledged":True,"acknowledgements":1080},"exact_objective_symmetry":core["substrate"]["objective_maximum_abs_symmetry_error"]==0.0,"finite_layer_metrics":bool(finite),"strict_diagnostic_isolation":core["protocol"]=={"training_reads":0,"selection_reads":0,"controller_executions":0,"paired_velocity_m_s":[[0.0,0.06],[0.0,-0.06]]},"strict_reproducibility":remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round132-evidence/1.0","round":132,"title":"Balanced lateral-velocity reflection audit","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"exact balanced lateral-velocity diagnostic evidence" if passed else "no balanced reflection diagnostic authority","limits":["diagnostic only; neither model promoted","isolated planar simulator","fifteen fixed programs and depth-ten horizon","no controller, perception, hardware, or deployment authority"]};out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
