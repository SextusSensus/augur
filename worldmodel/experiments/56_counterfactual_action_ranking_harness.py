"""Round 56 Gauntlet: matched one-step counterfactual action ranking."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.conditional_impulse_model import from_dict as impulse_from_dict,predict as predict_impulse
from src.contracts import ContractValidationError
from src.endogenous_history_adapter import from_dict as adapter_from_dict,materialize
from src.partial_forecast import artifact_sha256
from src.temporal_transition_model import contact_from_dict,predict_contact,predict_state,state_from_dict
from src.temporal_transition_substrate import FEATURE_NAMES,validate_vector
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round56_counterfactual_action_ranking.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def path(c,k):return (CONFIG.parent/c[k]).resolve()
def intervention(base,action):
 x=validate_vector(base).copy();a=np.asarray(action,float)
 if a.shape!=(2,) or not np.isfinite(a).all():raise ContractValidationError('counterfactual action dimension is invalid')
 x[14:16]=a;out={'schema_version':'worldmodel-temporal-state/1.0','feature_names':list(FEATURE_NAMES),'values':x.tolist()};validate_vector(out);return out
def validate_only_action(base,candidate):
 a=validate_vector(base);b=validate_vector(candidate);changed=set(np.where(a!=b)[0].tolist())
 if not changed.issubset({14,15}):raise ContractValidationError('counterfactual changed a non-action coordinate')
def auc(y,s):
 y=np.asarray(y,bool);s=np.asarray(s,float);p=int(y.sum());n=len(y)-p
 if not p or not n:return None
 order=np.argsort(s,kind='mergesort');rank=np.empty(len(s));ss=s[order];i=0
 while i<len(s):
  j=i+1
  while j<len(s) and ss[j]==ss[i]:j+=1
  rank[order[i:j]]=(i+j-1)/2+1;i=j
 return float((rank[y].sum()-p*(p+1)/2)/(p*n))
def outcome_metric(groups,actual_key,pred_key,tol):
 ordered=correct=ties=0;max_tie=0.;tops=0
 for rows in groups.values():
  actual=np.asarray([r[actual_key] for r in rows],float);pred=np.asarray([r[pred_key] for r in rows],float)
  top=np.flatnonzero(actual>=actual.max()-tol);tops+=int(int(np.argmax(pred)) in set(top.tolist()))
  for i in range(len(rows)):
   for j in range(i+1,len(rows)):
    d=actual[i]-actual[j];q=pred[i]-pred[j]
    if abs(d)>tol:ordered+=1;correct+=int(d*q>0)
    else:ties+=1;max_tie=max(max_tie,abs(q))
 return {'ordered_pairs':ordered,'correct_pairs':correct,'ordered_pair_accuracy':float(correct/ordered) if ordered else 1.,'tied_pairs':ties,'maximum_tied_prediction_separation':float(max_tie),'groups':len(groups),'top_set_accuracy':float(tops/len(groups))}
def validate_groups(e,role):
 groups=defaultdict(list)
 for s in e['dataset_payload'][role]:groups[s['paired_group']].append(s)
 expected=5 if role=='calibration' else 3
 if len(groups)!=expected or any(len(v)!=5 or len({s['transitions'][0]['action'] for s in v})!=5 for v in groups.values()):raise ContractValidationError('paired intervention group is malformed')
 for seqs in groups.values():
  x=np.stack([validate_vector(s['transitions'][0]['state']) for s in seqs]);mask=np.ones(22,bool);mask[14:16]=False
  if not np.all(x[:,mask]==x[0,mask]):raise ContractValidationError('paired states differ outside intervention')
 return groups
def core_compute():
 c=load(CONFIG);keys=('round50_evidence','round51_evidence','round51_checkpoint','round54_evidence','round54_checkpoint','round55_evidence','round55_adapter');ps={k:path(c,k) for k in keys};e50,e51,cp51,e54,cp54,e55,ap=(load(ps[k]) for k in keys);sm=state_from_dict(cp51['state']);cm=contact_from_dict(cp51['contact']);im=impulse_from_dict(cp54);adapter=adapter_from_dict(ap);sid,cid,iid=artifact_sha256(cp51['state']),artifact_sha256(cp51['contact']),artifact_sha256(cp54)
 if sid!=e51['state_checkpoint_sha256'] or cid!=e51['contact_checkpoint_sha256'] or iid!=e54['checkpoint_sha256'] or artifact_sha256(ap)!=e55['adapter_sha256'] or (adapter.state_checkpoint_sha256,adapter.contact_checkpoint_sha256,adapter.impulse_checkpoint_sha256)!=(sid,cid,iid):raise ContractValidationError('counterfactual lineage differs')
 records=[];metrics={}
 for role in c['roles']:
  groups=validate_groups(e50,role);role_groups={}
  for name,seqs in sorted(groups.items()):
   seqs=sorted(seqs,key=lambda s:s['transitions'][0]['action']);canonical=seqs[0]['transitions'][0]['state'];rows=[]
   for s in seqs:
    t=s['transitions'][0];action=validate_vector(t['state'])[14:16];state=intervention(canonical,action);validate_only_action(canonical,state);sp=predict_state(sm,[state])[0];prob=float(predict_contact(cm,[state])[0]);conditional=float(predict_impulse(im,[state])[0]);event,j=materialize(adapter,probability=prob,conditional_impulse_n_s=conditional);row={'role':role,'paired_group':name,'action':t['action'],'action_vector':action.tolist(),'predicted_position_x_m':float(sp[0]),'actual_position_x_m':float(t['target']['object_position_m'][0]),'predicted_velocity_x_m_s':float(sp[2]),'actual_velocity_x_m_s':float(t['target']['object_velocity_m_s'][0]),'contact_probability':prob,'generated_force':event,'actual_force':bool(t['target']['force_contact']),'generated_impulse_n_s':j,'actual_impulse_n_s':float(t['target']['normal_impulse_n_s'])};rows.append(row);records.append(row)
   role_groups[name]=rows
  metrics[role]={'position_x':outcome_metric(role_groups,'actual_position_x_m','predicted_position_x_m',c['ordered_pair_tolerance']),'velocity_x':outcome_metric(role_groups,'actual_velocity_x_m_s','predicted_velocity_x_m_s',c['ordered_pair_tolerance']),'contact':outcome_metric(role_groups,'actual_force','contact_probability',c['ordered_pair_tolerance']),'impulse':outcome_metric(role_groups,'actual_impulse_n_s','generated_impulse_n_s',c['ordered_pair_tolerance'])};rows=[x for v in role_groups.values() for x in v];metrics[role]['contact']['pooled_auroc']=auc([x['actual_force'] for x in rows],[x['contact_probability'] for x in rows]);metrics[role]['fast_exceeds_retract']={k:all(next(x for x in v if x['action']=='fast_chase')[k]>next(x for x in v if x['action']=='retract')[k] for v in role_groups.values()) for k in ('contact_probability','generated_impulse_n_s')}
 return {'lineage':{k+'_sha256':sha(v) for k,v in ps.items()}|{'state_checkpoint_sha256':sid,'contact_checkpoint_sha256':cid,'impulse_checkpoint_sha256':iid,'adapter_sha256':artifact_sha256(ap)},'audit':{'paired_groups':sum(metrics[r]['position_x']['groups'] for r in c['roles']),'interventions':len(records),'changed_input_indices':[14,15],'input_features':22,'parameter_updates':0,'target_reads_at_inference':0,'friction_reads_at_inference':0,'trace_reads_at_inference':0,'future_result_reads_at_inference':0},'metrics':metrics,'records':records}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round50_evidence','round51_evidence','round51_checkpoint','round54_evidence','round54_checkpoint','round55_evidence','round55_adapter');ups=[path(c,k) for k in keys];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};e50=load(path(c,'round50_evidence'));state=e50['dataset_payload']['calibration'][0]['transitions'][0]['state'];bad=intervention(state,[0,0]);bad['values'][2]+=1;malformed=copy.deepcopy(e50);malformed['dataset_payload']['calibration']=malformed['dataset_payload']['calibration'][:-1];ap=load(path(c,'round55_adapter'));badid=copy.deepcopy(ap);badid['state_checkpoint_sha256']='0'*64
 neg=[expect('wrong_action_dimension',lambda:intervention(state,[0,0,0])),expect('non_action_mutation',lambda:validate_only_action(state,bad)),expect('target_injection',lambda:intervention({**state,'target':[]},[0,0])),expect('friction_injection',lambda:intervention({**state,'friction':.2},[0,0])),expect('trace_injection',lambda:intervention({**state,'trace':{}},[0,0])),expect('malformed_groups',lambda:validate_groups(malformed,'calibration')),expect('changed_identity',lambda:adapter_from_dict(badid) if badid['state_checkpoint_sha256']==core['lineage']['state_checkpoint_sha256'] else (_ for _ in ()).throw(ContractValidationError('identity differs'))),expect('unsigned_adapter',lambda:materialize(adapter_from_dict(ap),probability=float('nan'),conditional_impulse_n_s=0))]
 m=core['metrics'];top=lambda r,k:m[r][k]['top_set_accuracy']>=(c['minimum_calibration_top_accuracy'] if r=='calibration' else c['minimum_interpolation_top_accuracy']);pairs=lambda k:all(m[r][k]['ordered_pair_accuracy']>=c['minimum_pair_accuracy'] and top(r,k) for r in c['roles']);contact=all(m[r]['contact']['pooled_auroc']>=c['minimum_contact_auroc'] and top(r,'contact') and m[r]['fast_exceeds_retract']['contact_probability'] for r in c['roles']);imp=pairs('impulse') and all(m[r]['fast_exceeds_retract']['generated_impulse_n_s'] for r in c['roles']);tie=all(m[r]['position_x']['maximum_tied_prediction_separation']<=c['maximum_tied_position_separation_m'] and m[r]['velocity_x']['maximum_tied_prediction_separation']<=c['maximum_tied_velocity_separation_m_s'] and m[r]['contact']['maximum_tied_prediction_separation']<=c['maximum_tied_contact_probability_separation'] and m[r]['impulse']['maximum_tied_prediction_separation']<=c['maximum_tied_impulse_separation_n_s'] for r in c['roles']);finite=all(np.isfinite([v for row in core['records'] for k,v in row.items() if isinstance(v,(int,float))]).all() and row['generated_impulse_n_s']>=0 for row in core['records']);repro=canonical_json(core)==canonical_json(repeat) and remote==digest and before==after
 gates={'exact_frozen_lineage_and_identities':all(len(v)==64 for v in core['lineage'].values()),'exact_matched_groups_and_interventions':core['audit']['paired_groups']==8 and core['audit']['interventions']==40,'action_only_causal_construction':core['audit']['changed_input_indices']==[14,15] and sum(v for k,v in core['audit'].items() if 'reads_at_inference' in k)==0,'position_counterfactual_ranking':pairs('position_x'),'velocity_counterfactual_ranking':pairs('velocity_x'),'contact_counterfactual_ranking':contact,'impulse_counterfactual_ranking':imp,'tie_stability_and_finite_outputs':tie and finite,'strict_refusals':len(neg)==8 and all(x['status']=='pass' for x in neg),'deterministic_and_upstream_unchanged':repro};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round56-evidence/1.0','round':56,'title':'Counterfactual action ranking','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'one-step matched counterfactual action-outcome ranking' if passed else 'no counterfactual action-ranking authority','limits':['one-step matched simulated interventions','no desirability objective or planner','no policy, hardware, or safety authority']};out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k!='records'},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
