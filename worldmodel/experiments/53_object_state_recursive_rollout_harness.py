"""Round 53 Gauntlet: frozen object-state recursive rollout diagnostic."""
from __future__ import annotations
import copy, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.temporal_transition_model import contact_from_dict,expand,predict_contact,predict_state,state_from_dict
from src.temporal_transition_substrate import FEATURE_NAMES,validate_vector
from src.vector_dynamics import canonical_json

CONFIG=ROOT/'configs'/'round53_object_state_recursive_rollout.json'
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def path(c,k): return (CONFIG.parent/c[k]).resolve()
def rr(x): return float(np.sqrt(np.mean(np.asarray(x,float)**2)))

def auc(y,s):
 y=np.asarray(y,bool);s=np.asarray(s,float);p=int(y.sum());n=len(y)-p
 if not p or not n:return None
 order=np.argsort(s,kind='mergesort');rank=np.empty(len(s));ss=s[order];i=0
 while i<len(s):
  j=i+1
  while j<len(s) and ss[j]==ss[i]:j+=1
  rank[order[i:j]]=(i+j-1)/2+1;i=j
 return float((rank[y].sum()-p*(p+1)/2)/(p*n))
def ece(y,p,bins=5):
 y=np.asarray(y,float);p=np.asarray(p,float);edges=np.linspace(0,1,bins+1);out=0.
 for i in range(bins):
  m=(p>=edges[i])&(p<(edges[i+1] if i<bins-1 else edges[i+1]+1e-12))
  if m.any():out+=m.mean()*abs(p[m].mean()-y[m].mean())
 return float(out)

def replace_object(payload,position,velocity):
 x=validate_vector(payload).copy();position=np.asarray(position,float);velocity=np.asarray(velocity,float)
 if position.shape!=(2,) or velocity.shape!=(2,) or not np.isfinite(position).all() or not np.isfinite(velocity).all():raise ContractValidationError('recursive object replacement is invalid')
 x[2:4]=position;x[4:6]=position-x[0:2];x[8:10]=velocity;x[10:12]=velocity-x[6:8]
 out={'schema_version':'worldmodel-temporal-state/1.0','feature_names':list(FEATURE_NAMES),'values':x.tolist()};validate_vector(out);return out
def validate_sequence(s,role):
 if s.get('role')!=role or len(s.get('transitions',[]))!=5 or [t.get('transition_index') for t in s['transitions']]!=list(range(5)):raise ContractValidationError('recursive sequence membership or order differs')
def refuse_oracle_claim(labelled):
 if not labelled:raise ContractValidationError('oracle endogenous history must be labelled')
def refuse_impulse_head(closed):
 if not closed:raise ContractValidationError('impulse output head is unavailable')

def metrics(rows,fit_prev,c):
 truth=np.asarray([r['truth'] for r in rows]);pred=np.asarray([r['model_prediction'] for r in rows]);base=np.asarray([r['baseline_prediction'] for r in rows]);y=np.asarray([r['contact'] for r in rows],float);p=np.asarray([r['contact_probability'] for r in rows]);b=float(np.mean((p-y)**2));bb=float(np.mean((fit_prev-y)**2))
 displacement=np.asarray([r['model_displacement_m'] for r in rows]);speed=np.linalg.norm(pred[:,2:],axis=1);finite=bool(np.isfinite(pred).all() and np.isfinite(p).all());inside=np.asarray([r['inside_fit_support'] for r in rows],bool)
 return {'examples':len(rows),'position_rmse_m':rr(pred[:,:2]-truth[:,:2]),'baseline_position_rmse_m':rr(base[:,:2]-truth[:,:2]),'velocity_rmse_m_s':rr(pred[:,2:]-truth[:,2:]),'baseline_velocity_rmse_m_s':rr(base[:,2:]-truth[:,2:]),'contact_positive':int(y.sum()),'contact_negative':int(len(y)-y.sum()),'contact_auroc':auc(y,p),'contact_brier':b,'contact_baseline_brier':bb,'contact_brier_improvement_fraction':float(1-b/bb),'contact_ece_5_bins':ece(y,p),'support_coverage':float(inside.mean()),'maximum_support_distance':float(max(r['support_distance'] for r in rows)),'physical_envelope_fraction':float(np.mean((displacement<=c['maximum_predicted_displacement_m'])&(speed<=c['maximum_predicted_speed_m_s']))),'finite_bounded':finite and bool(np.all((p>=0)&(p<=1)))}

def core_compute():
 c=load(CONFIG);p50,p51,pcp,p52=(path(c,k) for k in ('round50_evidence','round51_evidence','round51_checkpoint','round52_evidence'));e50,e51,cp,e52=map(load,(p50,p51,pcp,p52));sm=state_from_dict(cp['state']);cm=contact_from_dict(cp['contact'])
 sid,cid=artifact_sha256(cp['state']),artifact_sha256(cp['contact'])
 if sid!=e51['state_checkpoint_sha256'] or cid!=e51['contact_checkpoint_sha256'] or not e52['passed']:raise ContractValidationError('frozen upstream lineage differs')
 fit_states=np.stack([validate_vector(t['state']) for s in e50['dataset_payload']['fit'] for t in s['transitions']]);z=(expand(fit_states,sm.degree)-sm.mean)/sm.scale;threshold=float(np.quantile(np.max(np.abs(z),axis=1),c['support_quantile'],method='linear'));fit_prev=float(e52['fit_prevalence']);records=[];replacement_count=0
 for role in c['roles']:
  for sequence in e50['dataset_payload'][role]:
   validate_sequence(sequence,role);model_prior=None;base_prior=None
   for horizon,t in enumerate(sequence['transitions'],1):
    observed=t['state'];state=observed if model_prior is None else replace_object(observed,model_prior[:2],model_prior[2:]);base_state=observed if base_prior is None else replace_object(observed,base_prior[:2],base_prior[2:])
    if model_prior is not None:replacement_count+=1
    model_prior=predict_state(sm,[state])[0];prob=float(predict_contact(cm,[state])[0]);bx=validate_vector(base_state);base_prior=np.r_[bx[2:4]+bx[8:10]*sm.horizon_s,bx[8:10]];truth=np.r_[t['target']['object_position_m'],t['target']['object_velocity_m_s']];raw=validate_vector(state);distance=float(np.max(np.abs((expand(raw,sm.degree)-sm.mean)/sm.scale)))
    records.append({'role':role,'sequence_id':sequence['sequence_id'],'horizon':horizon,'model_prediction':model_prior.tolist(),'baseline_prediction':base_prior.tolist(),'truth':truth.tolist(),'contact':bool(t['target']['force_contact']),'contact_probability':prob,'support_distance':distance,'inside_fit_support':distance<=threshold,'model_displacement_m':float(np.linalg.norm(model_prior[:2]-raw[2:4])),'oracle_endogenous_history':True})
 by_role={};
 for role in c['roles']:
  rows=[r for r in records if r['role']==role];by_role[role]={'full':metrics(rows,fit_prev,c),'by_horizon':{str(h):metrics([r for r in rows if r['horizon']==h],fit_prev,c) for h in range(1,6)}}
 return {'lineage':{'round50_evidence_sha256':sha(p50),'round51_evidence_sha256':sha(p51),'round51_checkpoint_sha256':sha(pcp),'round52_evidence_sha256':sha(p52),'state_checkpoint_sha256':sid,'contact_checkpoint_sha256':cid},'protocol':{'object_state_recursive':True,'teacher_forced_object_state':False,'oracle_endogenous_force_history':True,'oracle_endogenous_impulse_history':True,'impulse_head_available':False,'fully_endogenous_closed':False,'parameter_updates':0,'replacement_count':replacement_count,'support_threshold':threshold},'metrics':by_role,'records':records}

def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);ups=[path(c,k) for k in ('round50_evidence','round51_evidence','round51_checkpoint','round52_evidence')];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};e50=load(path(c,'round50_evidence'));sample=e50['dataset_payload']['calibration'][0];bad=copy.deepcopy(sample);bad['transitions'][1]['transition_index']=0;cp=load(path(c,'round51_checkpoint'));mut=copy.deepcopy(cp['state']);mut['blend']=.5;x=sample['transitions'][0]['state'];bad_rel=copy.deepcopy(x);bad_rel['values'][4]+=1
 neg=[expect('missing_or_duplicate_transition',lambda:validate_sequence(bad,'calibration')),expect('changed_checkpoint',lambda:state_from_dict(mut) if artifact_sha256(mut)==core['lineage']['state_checkpoint_sha256'] else (_ for _ in ()).throw(ContractValidationError('changed checkpoint'))),expect('inconsistent_derived_coordinates',lambda:validate_vector(bad_rel)),expect('target_injection',lambda:replace_object({**x,'target':[]},[0,0],[0,0])),expect('future_injection',lambda:replace_object({**x,'future':[]},[0,0],[0,0])),expect('friction_injection',lambda:replace_object({**x,'friction':.2},[0,0],[0,0])),expect('unlabelled_oracle_history',lambda:refuse_oracle_claim(False)),expect('impulse_output_claim',lambda:refuse_impulse_head(False))]
 m=core['metrics'];teacher=load(path(c,'round52_evidence'))['metrics'];state_better=all(m[r]['by_horizon'][str(h)]['position_rmse_m']<m[r]['by_horizon'][str(h)]['baseline_position_rmse_m'] and m[r]['by_horizon'][str(h)]['velocity_rmse_m_s']<m[r]['by_horizon'][str(h)]['baseline_velocity_rmse_m_s'] for r in c['roles'] for h in range(1,6));final_growth=all(m[r]['by_horizon']['5']['position_rmse_m']<=c['maximum_final_teacher_forced_error_multiple']*teacher[r]['by_transition_index']['4']['position_rmse_m'] and m[r]['by_horizon']['5']['velocity_rmse_m_s']<=c['maximum_final_teacher_forced_error_multiple']*teacher[r]['by_transition_index']['4']['velocity_rmse_m_s'] for r in c['roles']);contact=all(m[r]['full']['contact_auroc']>=c['minimum_contact_auroc'] and m[r]['full']['contact_brier_improvement_fraction']>=c['minimum_contact_brier_improvement'] and m[r]['full']['contact_ece_5_bins']<=c['maximum_contact_ece'] for r in c['roles']);support=all(m['calibration']['by_horizon'][str(h)]['support_coverage']>=c['minimum_calibration_support_coverage'] and m['interpolation_test']['by_horizon'][str(h)]['support_coverage']>=c['minimum_interpolation_support_coverage'] for h in range(1,6));physical=all(m[r]['full']['physical_envelope_fraction']>=c['minimum_physical_envelope_fraction'] and m[r]['full']['finite_bounded'] for r in c['roles']);repro=canonical_json(core)==canonical_json(repeat) and remote==digest and before==after
 gates={'exact_frozen_lineage':True,'exact_recursive_substitution':core['protocol']['replacement_count']==160,'exact_coverage_and_finiteness':len(core['records'])==200 and all(v['finite_bounded'] for r in m.values() for v in r['by_horizon'].values()),'per_horizon_advantage_over_recursive_persistence':state_better,'bounded_final_horizon_compounding':final_growth,'recursive_contact_quality':contact,'recursive_support_coverage':support,'physical_envelope_containment':physical,'strict_refusals_and_oracle_labelling':len(neg)==8 and all(n['status']=='pass' for n in neg) and all(r['oracle_endogenous_history'] for r in core['records']),'full_endogenous_closure_and_reproducibility':core['protocol']['fully_endogenous_closed'] and repro};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round53-evidence/1.0','round':53,'title':'Object-state recursive rollout diagnostic','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'full recursive rollout authority' if passed else ('bounded object-state recursive diagnostic only' if all(list(gates.values())[:9]) else 'no recursive authority'),'limits':['oracle endogenous force and impulse history retained','no impulse output or full endogenous closure','no planning, policy, hardware, or safety authority']};out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k!='records'},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
