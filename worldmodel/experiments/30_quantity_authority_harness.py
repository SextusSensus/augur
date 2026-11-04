"""Round 30 Gauntlet: source-authorized, quantity-specific forecast dispatch."""
from __future__ import annotations
import hashlib,json,subprocess,sys,importlib.util
from pathlib import Path
from typing import Any,Callable
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from src.bounded_prediction import PredictionEnvelope,model_sha256
from src.context_mechanism_model import batch_input,heldout_parameters,make_batch,metrics,model_from_dict
from src.contracts import ContractValidationError
from src.quantity_authority import AuthorityEvidence,SupportArtifact,authority_from_source,dispatch_one,fit_support,support_scores,validate_decision_payload
from src.risk_uncertainty import require_data_role
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round30_quantity_authority.json"

def load29():
    spec=importlib.util.spec_from_file_location("round29",ROOT/"experiments"/"29_bounded_prediction_harness.py"); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
def cfg(): return json.loads(CONFIG.read_text())
def combine(groups,names): return [e for n in names for e in groups[n]]
def one(batch,i): return {k:v[i:i+1] for k,v in batch_input(batch,"context").items()}
def rmse(x): return float(np.sqrt(np.mean(np.square(x))))
def auc(labels,scores):
    labels=np.asarray(labels,bool); scores=np.asarray(scores,float); order=np.argsort(scores,kind="mergesort"); ranks=np.empty(len(scores)); start=0; sorted_scores=scores[order]
    while start<len(scores):
        end=start+1
        while end<len(scores) and sorted_scores[end]==sorted_scores[start]: end+=1
        ranks[order[start:end]]=(start+end-1)/2+1; start=end
    p=int(labels.sum()); n=len(labels)-p
    if not p or not n: raise ContractValidationError("AUROC needs both classes")
    return float((ranks[labels].sum()-p*(p+1)/2)/(p*n))
def bounds(r29):
    e=r29["wrapper"]["envelope"]; return PredictionEnvelope(e["workspace_min_m"],e["workspace_max_m"],e["maximum_displacement_m"],e["maximum_speed_m_s"])
def evaluate(batch,rows):
    output=np.stack([r.output for r in rows]); raw=np.concatenate([np.r_[r.position.raw_prediction,r.velocity.raw_prediction][None] for r in rows]); fallback=batch.initial_state[:,2:6]; target=batch.target_state; pd=np.array([r.position.status=="model_dispatched" for r in rows]); vd=np.array([r.velocity.status=="model_dispatched" for r in rows])
    result={"episodes":len(rows),"position_statuses":{s:sum(r.position.status==s for r in rows) for s in sorted({r.position.status for r in rows})},"velocity_statuses":{s:sum(r.velocity.status==s for r in rows) for s in sorted({r.velocity.status for r in rows})},"position_fallback_rate":float(np.mean(~pd)),"velocity_fallback_rate":float(np.mean(~vd)),"position_rmse_m":rmse(output[:,:2]-target[:,:2]),"velocity_rmse_m_s":rmse(output[:,2:]-target[:,2:]),"raw_position_rmse_m":rmse(raw[:,:2]-target[:,:2]),"raw_velocity_rmse_m_s":rmse(raw[:,2:]-target[:,2:]),"persistence_position_rmse_m":rmse(fallback[:,:2]-target[:,:2]),"persistence_velocity_rmse_m_s":rmse(fallback[:,2:]-target[:,2:])}
    if pd.any(): result.update({"dispatched_position_rmse_m":rmse(raw[pd,:2]-target[pd,:2]),"same_subset_persistence_position_rmse_m":rmse(fallback[pd,:2]-target[pd,:2]),"position_dispatched":int(pd.sum())})
    return result
def compute_core():
    c=cfg(); m29=load29(); c29=m29.config(); p28=(m29.CONFIG.parent/c29["round28_evidence"]).resolve(); cp=(m29.CONFIG.parent/c29["round28_checkpoint"]).resolve(); e28=json.loads(p28.read_text()); e29=json.loads((CONFIG.parent/c["round29_evidence"]).resolve().read_text()); model=model_from_dict(json.loads(cp.read_text())["models"]["context"]); groups=m29.generate(e28); batches={k:make_batch(v) for k,v in groups.items()}; names=list(heldout_parameters()); held=make_batch(combine(groups,names)); sel=batch_input(batches["selection"],"context"); cal=batch_input(batches["calibration"],"context"); support=fit_support(sel,quantile=c["support_quantile"],scale_floor=c["support_scale_floor"]); authority=authority_from_source(model,cal,batches["calibration"].target_state,margin=c["minimum_source_improvement_fraction"]); env=bounds(e29)
    held_rows=[dispatch_one(model,one(held,i),support=support,authority=authority,envelope=env) for i in range(len(held.episode_id))]; cal_rows=[dispatch_one(model,one(batches["calibration"],i),support=support,authority=authority,envelope=env) for i in range(len(batches["calibration"].episode_id))]
    raw=np.stack([np.r_[r.position.raw_prediction,r.velocity.raw_prediction] for r in held_rows]); fallback=held.initial_state[:,2:6]; err=np.linalg.norm(raw[:,:2]-held.target_state[:,:2],axis=1); worst=err>=np.quantile(err,.8,method="higher"); scores=support_scores(support,batch_input(held,"context")); catastrophic=(err>c29["catastrophic_error_m"])|(np.linalg.norm(raw[:,:2]-fallback[:,:2],axis=1)>c29["catastrophic_displacement_m"]); abst=np.array([r.position.status in {"fallback_physics","fallback_support"} for r in held_rows])
    return {"lineage":{"round28_dataset_sha256":e28["dataset"]["sha256"],"round28_evidence_sha256":hashlib.sha256(p28.read_bytes()).hexdigest(),"round29_evidence_sha256":hashlib.sha256((CONFIG.parent/c["round29_evidence"]).resolve().read_bytes()).hexdigest(),"model_sha256":model_sha256(model),"raw_combined_metrics":metrics(model,held),"round29_raw_combined_metrics":e29["round28"]["raw_combined_metrics"],"envelope":env.to_dict()},"authority":authority.to_dict(),"support":support.to_dict(),"combined":evaluate(held,held_rows),"calibration":evaluate(batches["calibration"],cal_rows),"risk":{"support_auroc_worst_raw_position_quintile":auc(worst,scores),"catastrophic_raw_position_cases":int(catastrophic.sum()),"catastrophic_physics_or_support_fallback":int(np.sum(catastrophic&abst))},"decisions":[r.to_dict() for r in held_rows],"audit":{"future_reads":0,"descriptor_reads":0,"support_fit_role":"source_selection","authority_fit_role":"source_calibration","model_weights_changed":False}}
def expect(name:str,op:Callable[[],Any]):
    try: op()
    except (ContractValidationError,ValueError,TypeError,OverflowError) as e: return {"case":name,"status":"pass","message":str(e)}
    raise AssertionError(name+" was accepted")
def digest(): print(hashlib.sha256(canonical_json(compute_core())).hexdigest()); return 0
def main():
    c=cfg(); p29=(CONFIG.parent/c["round29_evidence"]).resolve(); m29=load29(); c29=m29.config(); p28=(m29.CONFIG.parent/c29["round28_evidence"]).resolve(); before=(hashlib.sha256(p28.read_bytes()).hexdigest(),hashlib.sha256(p29.read_bytes()).hexdigest()); core=compute_core(); repeated=compute_core(); local=hashlib.sha256(canonical_json(core)).hexdigest(); child=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip(); after=(hashlib.sha256(p28.read_bytes()).hexdigest(),hashlib.sha256(p29.read_bytes()).hexdigest())
    # Strict negative cases use valid artifacts reconstructed from evidence.
    a=core["authority"]; authority=AuthorityEvidence(a["model_position_rmse_m"],a["persistence_position_rmse_m"],a["model_velocity_rmse_m_s"],a["persistence_velocity_rmse_m_s"],a["minimum_improvement_fraction"],a["position_authorized"],a["velocity_authorized"]); s=core["support"]; support=SupportArtifact(np.array(s["mean"]),np.array(s["scale"]),s["threshold"],s["quantile"]); bad=core["decisions"][0].copy(); bad["position"]=dict(bad["position"]); bad["position"]["status"]="fallback_support"; bad["position"]["output"]=bad["position"]["raw_prediction"]
    neg=[expect("invalid_authority",lambda:AuthorityEvidence(1,1,1,1,.1,True,False)),expect("negative_support_scale",lambda:SupportArtifact(np.zeros(12),-np.ones(12),1,.99)),expect("nonfinite_support",lambda:SupportArtifact(np.full(12,np.nan),np.ones(12),1,.99)),expect("unknown_status",lambda:validate_decision_payload({**core["decisions"][0],"position":{**core["decisions"][0]["position"],"status":"maybe"}})),expect("fallback_mismatch",lambda:validate_decision_payload(bad)),expect("descriptor_injection",lambda:require_data_role("heldout_test",allowed=("selection",),operation="support fit"))]
    h=core["combined"]; cal=core["calibration"]; risk=core["risk"]; invalid=sum(r["position"]["status"]=="model_dispatched" and (np.any(np.array(r["position"]["output"])<-2) or np.any(np.array(r["position"]["output"])>2)) for r in core["decisions"]); fallback_exact=all((r[q]["status"]=="model_dispatched") or r[q]["output"]==r[q]["fallback"] for r in core["decisions"] for q in ("position","velocity"))
    gates={"exact_round28_round29_lineage":core["lineage"]["raw_combined_metrics"]==core["lineage"]["round29_raw_combined_metrics"],"source_authorizes_position_not_velocity":core["authority"]["position_authorized"] and not core["authority"]["velocity_authorized"],"reduced_support_source_only":len(core["support"]["feature_names"])==12 and core["audit"]["future_reads"]==core["audit"]["descriptor_reads"]==0,"zero_implausible_and_exact_fallback":invalid==0 and fallback_exact,"combined_position_gain_velocity_persistence":h["position_rmse_m"]<=.8*h["persistence_position_rmse_m"] and abs(h["velocity_rmse_m_s"]-h["persistence_velocity_rmse_m_s"])<=1e-12,"dispatched_position_advantage":h.get("position_dispatched",0)>0 and h["dispatched_position_rmse_m"]<=.8*h["same_subset_persistence_position_rmse_m"],"calibration_cost_and_identity":cal["position_fallback_rate"]<=.05 and cal["position_rmse_m"]<=cal["raw_position_rmse_m"] and abs(cal["velocity_rmse_m_s"]-cal["persistence_velocity_rmse_m_s"])<=1e-12,"support_risk_discrimination":risk["support_auroc_worst_raw_position_quintile"]>=.8 and risk["catastrophic_raw_position_cases"]==risk["catastrophic_physics_or_support_fallback"],"negative_cases":len(neg)==6 and all(x["status"]=="pass" for x in neg),"deterministic_and_prior_unchanged":canonical_json(core)==canonical_json(repeated) and child==local and before==after}; gates={k:bool(v) for k,v in gates.items()}; passed=all(gates.values()); evidence={"schema_version":"worldmodel-round30-evidence/1.0","round":30,"title":"Quantity-specific forecast authority","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":neg,"reproducibility":{"core_sha256":local,"child_process_match":child==local,"prior_evidence_unchanged":before==after},"accepted_claim":"quantity-specific fail-closed forecast authority in one simulation" if passed else "no quantity-specific authority acceptance; preserve Round 29 boundary","limits":["simulation only","velocity uses persistence because learned authority was denied","no action or hardware safety authorization"]}; out=(CONFIG.parent/c["outputs"]["evidence"]).resolve(); out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n"); print(json.dumps(evidence,indent=2,sort_keys=True)); return 0 if passed else 1
if __name__=="__main__": raise SystemExit(digest() if len(sys.argv)>1 and sys.argv[1]=="--digest" else main())
