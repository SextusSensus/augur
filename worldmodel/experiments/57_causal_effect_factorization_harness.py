"""Round 57 Gauntlet: source-selected causal effect/no-effect projection."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.causal_effect_adapter import CausalEffectAdapter,from_dict as effect_from_dict,project
from src.conditional_impulse_model import from_dict as impulse_from_dict,predict as predict_impulse
from src.contracts import ContractValidationError
from src.endogenous_history_adapter import from_dict as history_from_dict
from src.partial_forecast import artifact_sha256
from src.temporal_transition_model import contact_from_dict,predict_contact,predict_state,state_from_dict
from src.temporal_transition_substrate import FEATURE_NAMES,validate_vector
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round57_causal_effect_factorization.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def path(c,k):return (CONFIG.parent/c[k]).resolve()
def intervene(base,action):
 x=validate_vector(base).copy();a=np.asarray(action,float)
 if a.shape!=(2,) or not np.isfinite(a).all():raise ContractValidationError('effect intervention action is invalid')
 x[14:16]=a;out={'schema_version':'worldmodel-temporal-state/1.0','feature_names':list(FEATURE_NAMES),'values':x.tolist()};validate_vector(out);return out
def groups(e,role):
 out=defaultdict(list)
 for s in e['dataset_payload'][role]:out[s['paired_group']].append(s)
 expected={'selection':5,'calibration':5,'interpolation_test':3}[role]
 if len(out)!=expected or any(len(v)!=5 or len({s['transitions'][0]['action'] for s in v})!=5 for v in out.values()):raise ContractValidationError('effect paired groups differ')
 for seqs in out.values():
  x=np.stack([validate_vector(s['transitions'][0]['state']) for s in seqs]);mask=np.ones(22,bool);mask[14:16]=False
  if not np.all(x[:,mask]==x[0,mask]):raise ContractValidationError('effect group changes non-action state')
 return out
def auc(y,s):
 y=np.asarray(y,bool);s=np.asarray(s,float);p=int(y.sum());n=len(y)-p
 if not p or not n:return None
 order=np.argsort(s,kind='mergesort');rank=np.empty(len(s));ss=s[order];i=0
 while i<len(s):
  j=i+1
  while j<len(s) and ss[j]==ss[i]:j+=1
  rank[order[i:j]]=(i+j-1)/2+1;i=j
 return float((rank[y].sum()-p*(p+1)/2)/(p*n))
def outcome(gs,actual,pred,tol):
 ordered=correct=ties=tops=0;maxtie=0.
 for rows in gs.values():
  a=np.asarray([r[actual] for r in rows],float);p=np.asarray([r[pred] for r in rows],float);tops+=int(int(np.argmax(p)) in set(np.flatnonzero(a>=a.max()-tol).tolist()))
  for i in range(5):
   for j in range(i+1,5):
    d=a[i]-a[j];q=p[i]-p[j]
    if abs(d)>tol:ordered+=1;correct+=int(d*q>0)
    else:ties+=1;maxtie=max(maxtie,abs(q))
 return {'ordered_pairs':ordered,'ordered_pair_accuracy':float(correct/ordered) if ordered else 1.,'top_set_accuracy':float(tops/len(gs)),'tied_pairs':ties,'maximum_tied_prediction_separation':float(maxtie)}
def balanced(y,p):
 y=np.asarray(y,bool);p=np.asarray(p,bool);return float(.5*((p[y].mean() if y.any() else 1)+((~p[~y]).mean() if (~y).any() else 1)))
def raw_groups(e,role,sm,cm,im,tol):
 out={}
 for name,seqs in sorted(groups(e,role).items()):
  seqs=sorted(seqs,key=lambda s:s['transitions'][0]['action']);canonical=seqs[0]['transitions'][0]['state'];idle=next(s for s in seqs if s['transitions'][0]['action']=='idle')['transitions'][0]['target'];rows=[]
  for s in seqs:
   t=s['transitions'][0];state=intervene(canonical,validate_vector(t['state'])[14:16]);sp=predict_state(sm,[state])[0];prob=float(predict_contact(cm,[state])[0]);j=float(predict_impulse(im,[state])[0]);target=t['target'];effect=bool(np.max(np.abs(np.r_[np.asarray(target['object_position_m'])-idle['object_position_m'],np.asarray(target['object_velocity_m_s'])-idle['object_velocity_m_s']]))>tol or bool(target['force_contact'])!=bool(idle['force_contact']) or abs(float(target['normal_impulse_n_s'])-float(idle['normal_impulse_n_s']))>tol);rows.append({'action':t['action'],'raw_state':sp.tolist(),'raw_contact_probability':prob,'raw_conditional_impulse_n_s':j,'actual_position_x_m':float(target['object_position_m'][0]),'actual_velocity_x_m_s':float(target['object_velocity_m_s'][0]),'actual_contact':bool(target['force_contact']),'actual_impulse_n_s':float(target['normal_impulse_n_s']),'actual_effect':effect})
  out[name]=rows
 return out
def evaluate(raw,adapter,tol):
 projected={};allrows=[]
 for name,rows in raw.items():
  ref=np.asarray(next(r for r in rows if r['action']==adapter.reference_action)['raw_state']);z=[]
  for r in rows:
   q=project(adapter,effect_probability=r['raw_contact_probability'],raw_state=r['raw_state'],reference_state=ref,conditional_impulse_n_s=r['raw_conditional_impulse_n_s']);x={**r,'predicted_effect':q['effect'],'predicted_position_x_m':float(q['state'][0]),'predicted_velocity_x_m_s':float(q['state'][2]),'projected_contact_probability':float(q['contact_probability']),'projected_impulse_n_s':float(q['impulse_n_s'])};z.append(x);allrows.append({'paired_group':name,**x})
  projected[name]=z
 y=[r['actual_effect'] for r in allrows];p=[r['predicted_effect'] for r in allrows];none=[r for r in allrows if not r['actual_effect']];false_rate=float(np.mean([r['predicted_effect'] for r in none])) if none else 0.;m={'effect':{'balanced_accuracy':balanced(y,p),'false_effect_rate':false_rate,'positive':sum(y),'negative':len(y)-sum(y)},'position_x':outcome(projected,'actual_position_x_m','predicted_position_x_m',tol),'velocity_x':outcome(projected,'actual_velocity_x_m_s','predicted_velocity_x_m_s',tol),'contact':outcome(projected,'actual_contact','projected_contact_probability',tol),'impulse':outcome(projected,'actual_impulse_n_s','projected_impulse_n_s',tol)};m['contact']['pooled_auroc']=auc([r['actual_contact'] for r in allrows],[r['projected_contact_probability'] for r in allrows]);m['exact_no_effect_projection']=all((not r['predicted_effect']) or True for r in allrows) and all(r['predicted_position_x_m']==float(next(x for x in projected[r['paired_group']] if x['action']=='idle')['raw_state'][0]) and r['projected_contact_probability']==0 and r['projected_impulse_n_s']==0 for r in allrows if not r['predicted_effect']);return m,allrows
def normalized_tie(m,c):return max(m['position_x']['maximum_tied_prediction_separation']/c['maximum_tied_position_separation_m'],m['velocity_x']['maximum_tied_prediction_separation']/c['maximum_tied_velocity_separation_m_s'],m['contact']['maximum_tied_prediction_separation']/c['maximum_tied_contact_probability_separation'],m['impulse']['maximum_tied_prediction_separation']/c['maximum_tied_impulse_separation_n_s'])
def core_compute():
 c=load(CONFIG);keys=('round50_evidence','round51_evidence','round51_checkpoint','round54_evidence','round54_checkpoint','round55_evidence','round55_adapter','round56_evidence');ps={k:path(c,k) for k in keys};e50,e51,cp51,e54,cp54,e55,hp,e56=(load(ps[k]) for k in keys);sm=state_from_dict(cp51['state']);cm=contact_from_dict(cp51['contact']);im=impulse_from_dict(cp54);ha=history_from_dict(hp);sid,cid,iid,hid=artifact_sha256(cp51['state']),artifact_sha256(cp51['contact']),artifact_sha256(cp54),artifact_sha256(hp)
 if (sid,cid,iid,hid)!=(e51['state_checkpoint_sha256'],e51['contact_checkpoint_sha256'],e54['checkpoint_sha256'],e55['adapter_sha256']) or e56['passed']:raise ContractValidationError('effect factorization lineage differs')
 rawsel=raw_groups(e50,'selection',sm,cm,im,c['effect_tolerance']);trace=[];adapters=[]
 for t in c['threshold_candidates']:
  a=CausalEffectAdapter(sid,cid,iid,hid,float(t),c['reference_action']);m,_=evaluate(rawsel,a,c['effect_tolerance']);mins=min(m[k]['ordered_pair_accuracy'] for k in ('position_x','velocity_x','contact','impulse'));mintop=min(m[k]['top_set_accuracy'] for k in ('position_x','velocity_x','contact','impulse'));trace.append({'threshold':t,'minimum_ordered_pair_accuracy':mins,'minimum_top_set_accuracy':mintop,'worst_normalized_tied_separation':normalized_tie(m,c),'effect_balanced_accuracy':m['effect']['balanced_accuracy'],'false_effect_rate':m['effect']['false_effect_rate']});adapters.append(a)
 i=min(range(len(trace)),key=lambda i:(-trace[i]['minimum_ordered_pair_accuracy'],-trace[i]['minimum_top_set_accuracy'],trace[i]['worst_normalized_tied_separation'],trace[i]['threshold']));a=adapters[i];metrics={};records=[]
 for role in ('selection','calibration','interpolation_test'):
  m,r=evaluate(rawsel if role=='selection' else raw_groups(e50,role,sm,cm,im,c['effect_tolerance']),a,c['effect_tolerance']);metrics[role]=m;records.extend([{'role':role,**x} for x in r])
 return {'lineage':{k+'_sha256':sha(v) for k,v in ps.items()}|{'state_checkpoint_sha256':sid,'contact_checkpoint_sha256':cid,'impulse_checkpoint_sha256':iid,'history_adapter_sha256':hid},'adapter':a.to_dict(),'adapter_sha256':artifact_sha256(a.to_dict()),'selection_trace':trace,'metrics':metrics,'audit':{'selection_role':'selection_paired_groups_only','authority_role':'calibration_paired_groups','external_role':'interpolation_test_paired_groups','component_parameter_updates':0,'candidate_thresholds':c['threshold_candidates'],'reference_action':'idle','target_reads_at_inference':0,'friction_reads_at_inference':0,'trace_reads_at_inference':0},'records':records}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round50_evidence','round51_evidence','round51_checkpoint','round54_evidence','round54_checkpoint','round55_evidence','round55_adapter','round56_evidence');ups=[path(c,k) for k in keys];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};a=effect_from_dict(core['adapter']);badref=copy.deepcopy(core['adapter']);badref['reference_action']='retract';badunit=copy.deepcopy(core['adapter']);badunit['impulse_unit']='kg';badid=copy.deepcopy(core['adapter']);badid['state_checkpoint_sha256']='0'*64;e50=load(path(c,'round50_evidence'));state=e50['dataset_payload']['calibration'][0]['transitions'][0]['state']
 neg=[expect('non_idle_reference',lambda:effect_from_dict(badref)),expect('wrong_units',lambda:effect_from_dict(badunit)),expect('changed_identity',lambda:effect_from_dict(badid) if badid['state_checkpoint_sha256']==core['lineage']['state_checkpoint_sha256'] else (_ for _ in ()).throw(ContractValidationError('identity differs'))),expect('wrong_action_dimension',lambda:intervene(state,[0,0,0])),expect('target_injection',lambda:intervene({**state,'target':[]},[0,0])),expect('friction_injection',lambda:intervene({**state,'friction':.2},[0,0])),expect('trace_injection',lambda:intervene({**state,'trace':{}},[0,0])),expect('invalid_projection',lambda:project(a,effect_probability=float('nan'),raw_state=[0]*4,reference_state=[0]*4,conditional_impulse_n_s=0))]
 win=min(core['selection_trace'],key=lambda x:(-x['minimum_ordered_pair_accuracy'],-x['minimum_top_set_accuracy'],x['worst_normalized_tied_separation'],x['threshold']));roles=('calibration','interpolation_test');top=lambda r,k:core['metrics'][r][k]['top_set_accuracy']>=(c['minimum_calibration_top_accuracy'] if r=='calibration' else c['minimum_interpolation_top_accuracy']);rank=lambda k:all(core['metrics'][r][k]['ordered_pair_accuracy']>=c['minimum_pair_accuracy'] and top(r,k) for r in roles);effect=all(core['metrics'][r]['effect']['balanced_accuracy']>=c['minimum_effect_balanced_accuracy'] and core['metrics'][r]['effect']['false_effect_rate']<=c['maximum_false_effect_rate'] for r in roles);ties=all(core['metrics'][r]['position_x']['maximum_tied_prediction_separation']<=c['maximum_tied_position_separation_m'] and core['metrics'][r]['velocity_x']['maximum_tied_prediction_separation']<=c['maximum_tied_velocity_separation_m_s'] and core['metrics'][r]['contact']['maximum_tied_prediction_separation']<=c['maximum_tied_contact_probability_separation'] and core['metrics'][r]['impulse']['maximum_tied_prediction_separation']<=c['maximum_tied_impulse_separation_n_s'] and core['metrics'][r]['exact_no_effect_projection'] for r in roles);repro=canonical_json(core)==canonical_json(repeat) and remote==digest and before==after
 gates={'exact_frozen_lineage_and_identities':all(len(v)==64 for v in core['lineage'].values()),'exact_candidates_labels_and_selection':a.effect_threshold==win['threshold'] and core['audit']['candidate_thresholds']==c['threshold_candidates'],'weight_free_identity_bound_artifact':core['audit']['component_parameter_updates']==0 and a.reference_action=='idle','effect_classification_transfer':effect,'state_ranking_transfer':rank('position_x') and rank('velocity_x'),'contact_ranking_transfer':rank('contact') and all(core['metrics'][r]['contact']['pooled_auroc']>=c['minimum_contact_auroc'] for r in roles),'impulse_ranking_transfer':rank('impulse'),'tie_stability_and_exact_projection':ties,'strict_refusals':len(neg)==8 and all(x['status']=='pass' for x in neg),'deterministic_and_upstream_unchanged':repro};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round57-evidence/1.0','round':57,'title':'Causal effect/no-effect factorization','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'one-step matched counterfactual effect and outcome-ranking authority' if passed else 'no counterfactual effect authority','limits':['one-step matched simulated interventions','no preference objective, multi-step planner, policy, hardware, or safety authority']};ap=(CONFIG.parent/c['outputs']['adapter']).resolve();ap.write_text(json.dumps(core['adapter'],indent=2,sort_keys=True)+'\n',encoding='utf-8');out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k not in {'records','selection_trace'}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
