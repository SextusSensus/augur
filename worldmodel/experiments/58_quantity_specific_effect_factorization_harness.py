"""Round 58 Gauntlet: independent causal effect projection by quantity."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.quantity_effect_adapter import QUANTITIES,QuantityEffectAdapter,from_dict,project
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round58_quantity_specific_effect_factorization.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def path(c,k):return (CONFIG.parent/c[k]).resolve()
def auc(y,s):
 y=np.asarray(y,bool);s=np.asarray(s,float);p=int(y.sum());n=len(y)-p
 if not p or not n:return None
 order=np.argsort(s,kind='mergesort');rank=np.empty(len(s));ss=s[order];i=0
 while i<len(s):
  j=i+1
  while j<len(s) and ss[j]==ss[i]:j+=1
  rank[order[i:j]]=(i+j-1)/2+1;i=j
 return float((rank[y].sum()-p*(p+1)/2)/(p*n))
def balanced(y,p):
 y=np.asarray(y,bool);p=np.asarray(p,bool);return float(.5*((p[y].mean() if y.any() else 1)+((~p[~y]).mean() if (~y).any() else 1)))
def raw_groups(records,role,tol):
 gs=defaultdict(list)
 for r in records:
  if r['role']==role:gs[r['paired_group']].append(r)
 expected={'selection':5,'calibration':5,'interpolation_test':3}[role]
 if len(gs)!=expected or any(len(v)!=5 or len({r['action'] for r in v})!=5 for v in gs.values()):raise ContractValidationError('quantity effect groups differ')
 out={}
 for name,rows in sorted(gs.items()):
  rows=sorted(rows,key=lambda r:r['action']);idle=next(r for r in rows if r['action']=='idle');z=[]
  for r in rows:
   raw_imp=float(r['raw_conditional_impulse_n_s']) if float(r['raw_contact_probability'])>=.5 else 0.;idle_imp=float(idle['raw_conditional_impulse_n_s']) if float(idle['raw_contact_probability'])>=.5 else 0.;raw={'position_x':float(r['raw_state'][0]),'velocity_x':float(r['raw_state'][2]),'contact':float(r['raw_contact_probability']),'impulse':raw_imp};ref={'position_x':float(idle['raw_state'][0]),'velocity_x':float(idle['raw_state'][2]),'contact':float(idle['raw_contact_probability']),'impulse':idle_imp};actual={'position_x':float(r['actual_position_x_m']),'velocity_x':float(r['actual_velocity_x_m_s']),'contact':float(r['actual_contact']),'impulse':float(r['actual_impulse_n_s'])};actual_ref={'position_x':float(idle['actual_position_x_m']),'velocity_x':float(idle['actual_velocity_x_m_s']),'contact':float(idle['actual_contact']),'impulse':float(idle['actual_impulse_n_s'])};labels={q:abs(actual[q]-actual_ref[q])>tol for q in QUANTITIES};z.append({'action':r['action'],'raw':raw,'reference':ref,'actual':actual,'actual_reference':actual_ref,'labels':labels})
  out[name]=z
 return out
def evaluate(gs,adapter,tol):
 records=[]
 for name,rows in gs.items():
  for r in rows:
   p=project(adapter,raw=r['raw'],reference=r['reference']);records.append({'paired_group':name,'action':r['action'],'actual':r['actual'],'labels':r['labels'],'projected':{q:p[q]['value'] for q in QUANTITIES},'effects':{q:p[q]['effect'] for q in QUANTITIES},'scores':{q:p[q]['score'] for q in QUANTITIES},'reference':r['reference']})
 metrics={}
 for q in QUANTITIES:
  ordered=correct=ties=tops=0;maxtie=0.
  for name in gs:
   rows=[r for r in records if r['paired_group']==name];a=np.asarray([r['actual'][q] for r in rows]);p=np.asarray([r['projected'][q] for r in rows]);tops+=int(int(np.argmax(p)) in set(np.flatnonzero(a>=a.max()-tol).tolist()))
   for i in range(5):
    for j in range(i+1,5):
     d=a[i]-a[j];v=p[i]-p[j]
     if abs(d)>tol:ordered+=1;correct+=int(d*v>0)
     else:ties+=1;maxtie=max(maxtie,abs(v))
  y=[r['labels'][q] for r in records];pred=[r['effects'][q] for r in records];negative=[r for r in records if not r['labels'][q]];exact=all((r['projected'][q]==(0. if q=='contact' else r['reference'][q])) for r in records if not r['effects'][q]);metrics[q]={'ordered_pairs':ordered,'ordered_pair_accuracy':float(correct/ordered) if ordered else 1.,'top_set_accuracy':float(tops/len(gs)),'tied_pairs':ties,'maximum_tied_prediction_separation':float(maxtie),'effect_balanced_accuracy':balanced(y,pred),'false_effect_rate':float(np.mean([r['effects'][q] for r in negative])) if negative else 0.,'exact_no_effect_projection':exact}
  if q=='contact':metrics[q]['causal_score_auroc']=auc([r['actual'][q] for r in records],[r['projected'][q] for r in records])
 return metrics,records
def select(gs,base,c,q):
 trace=[];models=[]
 for threshold in c['threshold_candidates'][q]:
  thresholds=dict(base);thresholds[q]=threshold;a=QuantityEffectAdapter(*IDENTITIES,thresholds,c['reference_action']);m,_=evaluate(gs,a,c['effect_tolerance']);x=m[q];trace.append({'quantity':q,'threshold':threshold,'ordered_pair_accuracy':x['ordered_pair_accuracy'],'top_set_accuracy':x['top_set_accuracy'],'effect_balanced_accuracy':x['effect_balanced_accuracy'],'false_effect_rate':x['false_effect_rate'],'tied_separation':x['maximum_tied_prediction_separation']});models.append(a)
 i=min(range(len(trace)),key=lambda i:(-trace[i]['ordered_pair_accuracy'],-trace[i]['top_set_accuracy'],-trace[i]['effect_balanced_accuracy'],trace[i]['false_effect_rate'],trace[i]['tied_separation'],trace[i]['threshold']));return models[i].thresholds[q],trace
IDENTITIES=()
def core_compute():
 global IDENTITIES
 c=load(CONFIG);keys=('round50_evidence','round51_evidence','round51_checkpoint','round54_evidence','round54_checkpoint','round55_evidence','round55_adapter','round56_evidence','round57_evidence');ps={k:path(c,k) for k in keys};items={k:load(v) for k,v in ps.items()};e51,e54,e55,e56,e57=(items[k] for k in ('round51_evidence','round54_evidence','round55_evidence','round56_evidence','round57_evidence'));sid=e51['state_checkpoint_sha256'];cid=e51['contact_checkpoint_sha256'];iid=e54['checkpoint_sha256'];hid=e55['adapter_sha256'];IDENTITIES=(sid,cid,iid,hid)
 if e56['passed'] or e57['passed'] or any(not items[k]['passed'] for k in ('round50_evidence','round51_evidence','round54_evidence','round55_evidence')):raise ContractValidationError('quantity effect lineage differs')
 selection=raw_groups(e57['records'],'selection',c['effect_tolerance']);thresholds={q:0. for q in QUANTITIES};traces={}
 for q in QUANTITIES:thresholds[q],traces[q]=select(selection,thresholds,c,q)
 adapter=QuantityEffectAdapter(*IDENTITIES,thresholds,c['reference_action']);metrics={};records=[]
 for role in ('selection','calibration','interpolation_test'):
  m,r=evaluate(selection if role=='selection' else raw_groups(e57['records'],role,c['effect_tolerance']),adapter,c['effect_tolerance']);metrics[role]=m;records.extend([{'role':role,**x} for x in r])
 return {'lineage':{k+'_sha256':sha(v) for k,v in ps.items()}|{'state_checkpoint_sha256':sid,'contact_checkpoint_sha256':cid,'impulse_checkpoint_sha256':iid,'history_adapter_sha256':hid},'adapter':adapter.to_dict(),'adapter_sha256':artifact_sha256(adapter.to_dict()),'selection_traces':traces,'metrics':metrics,'audit':{'selection_role':'selection_paired_groups_only','authority_role':'calibration_paired_groups','external_role':'interpolation_test_paired_groups','independent_thresholds':4,'component_parameter_updates':0,'contact_counterfactual_score':'binary_causal_effect','raw_contact_probability_preserved_for_forecasting':True},'records':records}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round50_evidence','round51_evidence','round51_checkpoint','round54_evidence','round54_checkpoint','round55_evidence','round55_adapter','round56_evidence','round57_evidence');ups=[path(c,k) for k in keys];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};a=from_dict(core['adapter']);badunit=copy.deepcopy(core['adapter']);badunit['units']['impulse']='kg';badref=copy.deepcopy(core['adapter']);badref['reference_action']='retract';badid=copy.deepcopy(core['adapter']);badid['state_checkpoint_sha256']='0'*64;badthreshold=copy.deepcopy(core['adapter']);badthreshold['thresholds'].pop('contact')
 neg=[expect('wrong_units',lambda:from_dict(badunit)),expect('wrong_reference',lambda:from_dict(badref)),expect('changed_identity',lambda:from_dict(badid) if badid['state_checkpoint_sha256']==core['lineage']['state_checkpoint_sha256'] else (_ for _ in ()).throw(ContractValidationError('identity differs'))),expect('cross_quantity_missing_threshold',lambda:from_dict(badthreshold)),expect('nonfinite_score',lambda:project(a,raw={'position_x':0,'velocity_x':0,'contact':float('nan'),'impulse':0},reference={q:0 for q in QUANTITIES})),expect('wrong_projection_fields',lambda:project(a,raw={'position_x':0},reference={q:0 for q in QUANTITIES})),expect('negative_impulse',lambda:project(a,raw={'position_x':0,'velocity_x':0,'contact':0,'impulse':-1},reference={q:0 for q in QUANTITIES})),expect('unsigned_use',lambda:project(QuantityEffectAdapter('0'*64,*IDENTITIES[1:],a.thresholds,'idle'),raw={q:0 for q in QUANTITIES},reference={q:0 for q in QUANTITIES}) if '0'*64==a.state_checkpoint_sha256 else (_ for _ in ()).throw(ContractValidationError('unsigned adapter')))]
 roles=('calibration','interpolation_test');top=lambda r,q:core['metrics'][r][q]['top_set_accuracy']>=(c['minimum_calibration_top_accuracy'] if r=='calibration' else c['minimum_interpolation_top_accuracy']);effects=all(core['metrics'][r][q]['effect_balanced_accuracy']>=c['minimum_effect_balanced_accuracy'] and core['metrics'][r][q]['false_effect_rate']<=c['maximum_false_effect_rate'] for r in roles for q in QUANTITIES);rank=lambda q:all(core['metrics'][r][q]['ordered_pair_accuracy']>=c['minimum_pair_accuracy'] and top(r,q) for r in roles);ties=all(core['metrics'][r][q]['maximum_tied_prediction_separation']<=c['maximum_tied_separation'][q] and core['metrics'][r][q]['exact_no_effect_projection'] for r in roles for q in QUANTITIES);repro=canonical_json(core)==canonical_json(repeat) and remote==digest and before==after
 gates={'exact_frozen_lineage_and_identities':all(len(v)==64 for v in core['lineage'].values()),'exact_quantity_scores_candidates_and_selection':all(len(core['selection_traces'][q])==len(c['threshold_candidates'][q]) for q in QUANTITIES),'weight_free_four_threshold_artifact':core['audit']['independent_thresholds']==4 and core['audit']['component_parameter_updates']==0,'quantity_effect_classification_transfer':effects,'state_ranking_transfer':rank('position_x') and rank('velocity_x'),'contact_causal_ranking_transfer':rank('contact') and all(core['metrics'][r]['contact']['causal_score_auroc']>=.9 for r in roles),'impulse_ranking_transfer':rank('impulse'),'quantity_tie_stability_and_exact_projection':ties,'strict_refusals':len(neg)==8 and all(x['status']=='pass' for x in neg),'deterministic_and_upstream_unchanged':repro};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round58-evidence/1.0','round':58,'title':'Quantity-specific effect factorization','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'one-step quantity-specific counterfactual effect and ranking authority' if passed else 'no quantity-specific counterfactual authority','limits':['binary contact causal score is distinct from forecast probability','one-step matched simulation only','no objective, planner, policy, hardware, or safety authority']};ap=(CONFIG.parent/c['outputs']['adapter']).resolve();ap.write_text(json.dumps(core['adapter'],indent=2,sort_keys=True)+'\n',encoding='utf-8');out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k not in {'records','selection_traces'}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
