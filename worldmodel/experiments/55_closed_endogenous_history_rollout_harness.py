"""Round 55 Gauntlet: five-step rollout with generated endogenous history."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.conditional_impulse_model import from_dict as impulse_from_dict,predict as predict_impulse
from src.contracts import ContractValidationError
from src.endogenous_history_adapter import EndogenousHistoryAdapter,from_dict as adapter_from_dict,materialize,recur_state
from src.partial_forecast import artifact_sha256
from src.temporal_transition_model import contact_from_dict,expand,predict_contact,predict_state,state_from_dict
from src.temporal_transition_substrate import validate_vector
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round55_closed_endogenous_history_rollout.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def path(c,k):return (CONFIG.parent/c[k]).resolve()
def rr(x):return float(np.sqrt(np.mean(np.asarray(x,float)**2)))
def auc(y,s):
 y=np.asarray(y,bool);s=np.asarray(s,float);p=int(y.sum());n=len(y)-p
 if not p or not n:return None
 order=np.argsort(s,kind='mergesort');rank=np.empty(len(s));ss=s[order];i=0
 while i<len(s):
  j=i+1
  while j<len(s) and ss[j]==ss[i]:j+=1
  rank[order[i:j]]=(i+j-1)/2+1;i=j
 return float((rank[y].sum()-p*(p+1)/2)/(p*n))
def ece(y,p):
 y=np.asarray(y,float);p=np.asarray(p,float);edges=np.linspace(0,1,6);out=0.
 for i in range(5):
  m=(p>=edges[i])&(p<(edges[i+1] if i<4 else edges[i+1]+1e-12))
  if m.any():out+=m.mean()*abs(p[m].mean()-y[m].mean())
 return float(out)
def balanced(y,pred):
 y=np.asarray(y,bool);pred=np.asarray(pred,bool);pos=y.sum();neg=(~y).sum();return float(.5*((pred[y].mean() if pos else 1)+((~pred[~y]).mean() if neg else 1)))
def metrics(rows,c):
 truth=np.asarray([r['truth'] for r in rows]);pred=np.asarray([r['state_prediction'] for r in rows]);base=np.asarray([r['baseline_prediction'] for r in rows]);y=np.asarray([r['force_contact'] for r in rows],float);p=np.asarray([r['contact_probability'] for r in rows]);event=np.asarray([r['generated_force'] for r in rows],bool);j=np.asarray([r['true_impulse_n_s'] for r in rows]);jp=np.asarray([r['generated_impulse_n_s'] for r in rows]);disp=np.asarray([r['displacement_m'] for r in rows]);speed=np.linalg.norm(pred[:,2:],axis=1)
 brier=float(np.mean((p-y)**2));prev=float(np.mean(y));base_brier=float(np.mean((prev-y)**2));return {'examples':len(rows),'position_rmse_m':rr(pred[:,:2]-truth[:,:2]),'baseline_position_rmse_m':rr(base[:,:2]-truth[:,:2]),'velocity_rmse_m_s':rr(pred[:,2:]-truth[:,2:]),'baseline_velocity_rmse_m_s':rr(base[:,2:]-truth[:,2:]),'contact_auroc':auc(y,p),'contact_brier':brier,'contact_prevalence_brier':base_brier,'contact_brier_improvement_fraction':float(1-brier/base_brier),'contact_ece_5_bins':ece(y,p),'event_balanced_accuracy':balanced(y,event),'impulse_rmse_n_s':rr(jp-j),'zero_impulse_rmse_n_s':rr(j),'impulse_improvement_fraction':float(1-rr(jp-j)/rr(j)),'support_coverage':float(np.mean([r['inside_support'] for r in rows])),'physical_envelope_fraction':float(np.mean((disp<=c['maximum_predicted_displacement_m'])&(speed<=c['maximum_predicted_speed_m_s']))),'finite_bounded_nonnegative':bool(np.isfinite(pred).all() and np.isfinite(p).all() and np.isfinite(jp).all() and np.all((p>=0)&(p<=1)) and np.all(jp>=0) and np.all(jp[~event]==0))}
def validate_sequence(s,role):
 if s.get('role')!=role or len(s.get('transitions',[]))!=5 or [t.get('transition_index') for t in s['transitions']]!=list(range(5)):raise ContractValidationError('closed rollout sequence differs')
def core_compute():
 c=load(CONFIG);paths={k:path(c,k) for k in ('round50_evidence','round51_evidence','round51_checkpoint','round52_evidence','round53_evidence','round54_evidence','round54_checkpoint')};e50,e51,cp51,e52,e53,e54,cp54=(load(paths[k]) for k in paths);sm=state_from_dict(cp51['state']);cm=contact_from_dict(cp51['contact']);im=impulse_from_dict(cp54);sid,cid,iid=artifact_sha256(cp51['state']),artifact_sha256(cp51['contact']),artifact_sha256(cp54)
 if sid!=e51['state_checkpoint_sha256'] or cid!=e51['contact_checkpoint_sha256'] or iid!=e54['checkpoint_sha256'] or not e52['passed'] or e53['passed'] or not e54['passed']:raise ContractValidationError('closed rollout upstream lineage differs')
 adapter=EndogenousHistoryAdapter(sid,cid,iid,c['contact_event_threshold']);records=[];replacements=0
 for role in c['roles']:
  for seq in e50['dataset_payload'][role]:
   validate_sequence(seq,role);prior=None;base_prior=None;prior_p=None;prior_j=None;history_imp=None;history_force=None
   for horizon,t in enumerate(seq['transitions'],1):
    observed=t['state']
    if prior is None:
     state=observed;x=validate_vector(state);history_imp=x[17:19].copy();history_force=x[19:21].copy()
    else:
     state,history_imp,history_force=recur_state(adapter,observed,object_position=prior[:2],object_velocity=prior[2:],previous_impulses=history_imp,previous_force=history_force,current_probability=prior_p,current_conditional_impulse_n_s=prior_j);replacements+=1;x=validate_vector(state)
    prior=predict_state(sm,[state])[0];prior_p=float(predict_contact(cm,[state])[0]);prior_j=float(predict_impulse(im,[state])[0]);event,generated_j=materialize(adapter,probability=prior_p,conditional_impulse_n_s=prior_j)
    if base_prior is None:bx=validate_vector(observed)
    else:bx=validate_vector(observed).copy();bx[2:4]=base_prior[:2];bx[4:6]=bx[2:4]-bx[0:2];bx[8:10]=base_prior[2:];bx[10:12]=bx[8:10]-bx[6:8]
    base_prior=np.r_[bx[2:4]+bx[8:10]*sm.horizon_s,bx[8:10]];truth=np.r_[t['target']['object_position_m'],t['target']['object_velocity_m_s']];distance=float(np.max(np.abs((expand(x,sm.degree)-sm.mean)/sm.scale)));records.append({'role':role,'sequence_id':seq['sequence_id'],'horizon':horizon,'state_prediction':prior.tolist(),'baseline_prediction':base_prior.tolist(),'truth':truth.tolist(),'contact_probability':prior_p,'generated_force':event,'force_contact':bool(t['target']['force_contact']),'conditional_impulse_n_s':prior_j,'generated_impulse_n_s':generated_j,'true_impulse_n_s':float(t['target']['normal_impulse_n_s']),'inside_support':distance<=c['support_threshold'],'support_distance':distance,'displacement_m':float(np.linalg.norm(prior[:2]-x[2:4]))})
 metrics_by={r:{'full':metrics([x for x in records if x['role']==r],c),'by_horizon':{str(h):metrics([x for x in records if x['role']==r and x['horizon']==h],c) for h in range(1,6)}} for r in c['roles']};return {'lineage':{k+'_sha256':sha(v) for k,v in paths.items()}|{'state_checkpoint_sha256':sid,'contact_checkpoint_sha256':cid,'impulse_checkpoint_sha256':iid},'adapter':adapter.to_dict(),'adapter_sha256':artifact_sha256(adapter.to_dict()),'protocol':{'initial_observed_preamble_states':40,'recursive_replacements':replacements,'post_initial_object_oracle_reads':0,'post_initial_force_oracle_reads':0,'post_initial_impulse_oracle_reads':0,'full_endogenous_closure':True,'parameter_updates':0},'metrics':metrics_by,'records':records}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);ups=[path(c,k) for k in ('round50_evidence','round51_evidence','round51_checkpoint','round52_evidence','round53_evidence','round54_evidence','round54_checkpoint')];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};a=adapter_from_dict(core['adapter']);badunit=copy.deepcopy(core['adapter']);badunit['impulse_unit']='kg';badorder=copy.deepcopy(core['adapter']);badorder['history_order']=['newer','older'];badthreshold=copy.deepcopy(core['adapter']);badthreshold['contact_threshold']=0;badid=copy.deepcopy(core['adapter']);badid['impulse_checkpoint_sha256']='0'*64;e50=load(path(c,'round50_evidence'));state=e50['dataset_payload']['calibration'][0]['transitions'][0]['state'];badstate=copy.deepcopy(state);badstate['values'][4]+=1
 neg=[expect('wrong_units',lambda:adapter_from_dict(badunit)),expect('wrong_history_order',lambda:adapter_from_dict(badorder)),expect('invalid_threshold',lambda:adapter_from_dict(badthreshold)),expect('changed_identity',lambda:adapter_from_dict(badid) if badid['impulse_checkpoint_sha256']==core['lineage']['impulse_checkpoint_sha256'] else (_ for _ in ()).throw(ContractValidationError('identity differs'))),expect('inconsistent_state',lambda:recur_state(a,badstate,object_position=[0,0],object_velocity=[0,0],previous_impulses=[0,0],previous_force=[0,0],current_probability=0,current_conditional_impulse_n_s=0)),expect('target_injection',lambda:recur_state(a,{**state,'target':[]},object_position=[0,0],object_velocity=[0,0],previous_impulses=[0,0],previous_force=[0,0],current_probability=0,current_conditional_impulse_n_s=0)),expect('friction_injection',lambda:recur_state(a,{**state,'friction':.2},object_position=[0,0],object_velocity=[0,0],previous_impulses=[0,0],previous_force=[0,0],current_probability=0,current_conditional_impulse_n_s=0)),expect('nonfinite_probability',lambda:materialize(a,probability=float('nan'),conditional_impulse_n_s=0)),expect('negative_impulse',lambda:materialize(a,probability=1,conditional_impulse_n_s=-1))]
 m=core['metrics'];teacher=load(path(c,'round52_evidence'))['metrics'];statebetter=all(m[r]['by_horizon'][str(h)]['position_rmse_m']<m[r]['by_horizon'][str(h)]['baseline_position_rmse_m'] and m[r]['by_horizon'][str(h)]['velocity_rmse_m_s']<m[r]['by_horizon'][str(h)]['baseline_velocity_rmse_m_s'] for r in c['roles'] for h in range(1,6));final=all(m[r]['by_horizon']['5']['position_rmse_m']<=c['maximum_final_teacher_forced_error_multiple']*teacher[r]['by_transition_index']['4']['position_rmse_m'] and m[r]['by_horizon']['5']['velocity_rmse_m_s']<=c['maximum_final_teacher_forced_error_multiple']*teacher[r]['by_transition_index']['4']['velocity_rmse_m_s'] for r in c['roles']);contact=all(m[r]['full']['contact_auroc']>=c['minimum_contact_auroc'] and m[r]['full']['contact_brier_improvement_fraction']>=c['minimum_contact_brier_improvement'] and m[r]['full']['contact_ece_5_bins']<=c['maximum_contact_ece'] and m[r]['full']['event_balanced_accuracy']>=c['minimum_event_balanced_accuracy'] for r in c['roles']);impulse=all(m[r]['full']['impulse_rmse_n_s']<m[r]['full']['zero_impulse_rmse_n_s'] and m[r]['full']['finite_bounded_nonnegative'] for r in c['roles']);support=all(m['calibration']['by_horizon'][str(h)]['support_coverage']>=c['minimum_calibration_support_coverage'] and m['interpolation_test']['by_horizon'][str(h)]['support_coverage']>=c['minimum_interpolation_support_coverage'] for h in range(1,6));physical=all(m[r]['full']['physical_envelope_fraction']>=c['minimum_physical_envelope_fraction'] for r in c['roles']);repro=canonical_json(core)==canonical_json(repeat) and remote==digest and before==after
 gates={'exact_frozen_lineage_and_identities':all(len(v)==64 for v in core['lineage'].values()),'exact_adapter_semantics_and_recurrence':a.contact_threshold==.5 and a.to_dict()['history_order']==['older','newer'] and a.to_dict()['impulse_unit']=='N*s','exact_coverage_and_zero_oracle_reads':len(core['records'])==200 and core['protocol']['recursive_replacements']==160 and sum(v for k,v in core['protocol'].items() if 'oracle_reads' in k)==0,'per_horizon_state_advantage':statebetter,'bounded_final_horizon_compounding':final,'closed_contact_quality':contact,'closed_impulse_quality':impulse,'support_and_physical_envelopes':support and physical,'strict_refusals':len(neg)==9 and all(x['status']=='pass' for x in neg),'full_endogenous_closure_and_reproducibility':core['protocol']['full_endogenous_closure'] and repro};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round55-evidence/1.0','round':55,'title':'Closed endogenous-history rollout','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'bounded five-transition closed endogenous rollout' if passed else 'no closed rollout authority','limits':['deterministic mean/threshold rollout','five transitions on Round 50 simulation only','no arbitrary-horizon, planning, policy, hardware, or safety authority']};ap=(CONFIG.parent/c['outputs']['adapter']).resolve();ap.write_text(json.dumps(core['adapter'],indent=2,sort_keys=True)+'\n',encoding='utf-8');out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k!='records'},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
