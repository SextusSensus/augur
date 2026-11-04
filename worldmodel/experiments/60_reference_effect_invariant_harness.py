"""Round 60 Gauntlet: reference-self no-effect invariant over frozen heads."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.paired_effect_classifier import from_dict as head_from_dict,predict
from src.partial_forecast import artifact_sha256
from src.quantity_effect_adapter import QUANTITIES
from src.reference_effect_contract import ReferenceEffectContract,from_dict,infer
from src.temporal_transition_substrate import validate_vector
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round60_reference_effect_invariant.json'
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
def ece(y,p):
 y=np.asarray(y,float);p=np.asarray(p,float);edges=np.linspace(0,1,6);out=0.
 for i in range(5):
  m=(p>=edges[i])&(p<(edges[i+1] if i<4 else edges[i+1]+1e-12))
  if m.any():out+=m.mean()*abs(p[m].mean()-y[m].mean())
 return float(out)
def balanced(y,z):
 y=np.asarray(y,bool);z=np.asarray(z,bool);return float(.5*((z[y].mean() if y.any() else 1)+((~z[~y]).mean() if (~y).any() else 1)))
def rows(e,role,tol):
 gs=defaultdict(list)
 for s in e['dataset_payload'][role]:gs[s['paired_group']].append(s)
 out=[]
 for name,seqs in sorted(gs.items()):
  idle=next(s for s in seqs if s['transitions'][0]['action']=='idle')['transitions'][0]['target']
  for s in sorted(seqs,key=lambda s:s['transitions'][0]['action']):
   t=s['transitions'][0];y=t['target'];labels={'position_x':abs(y['object_position_m'][0]-idle['object_position_m'][0])>tol,'velocity_x':abs(y['object_velocity_m_s'][0]-idle['object_velocity_m_s'][0])>tol,'contact':bool(y['force_contact'])!=bool(idle['force_contact']),'impulse':abs(y['normal_impulse_n_s']-idle['normal_impulse_n_s'])>tol};out.append({'paired_group':name,'action':t['action'],'state':t['state'],'labels':labels})
 return out
def probability_metrics(contract,model,data,q,fit_prev):
 values=[infer(contract,model,action_name=r['action'],state=r['state']) for r in data];p=np.asarray([x[0] for x in values]);z=np.asarray([x[1] for x in values]);y=np.asarray([r['labels'][q] for r in data],float);b=float(np.mean((p-y)**2));bb=float(np.mean((fit_prev-y)**2));neg=~y.astype(bool);return {'examples':len(data),'auroc':auc(y,p),'balanced_accuracy':balanced(y,z),'false_effect_rate':float(z[neg].mean()),'brier':b,'prevalence_brier':bb,'brier_improvement_fraction':float(1-b/bb),'ece_5_bins':ece(y,p),'reference_exact_zero':all(p[i]==0 and not z[i] for i,r in enumerate(data) if r['action']=='idle'),'finite_bounded':bool(np.isfinite(p).all() and np.all((p>=0)&(p<=1))),'probabilities':p.tolist(),'events':z.tolist()}
def outcome(gs,actual,pred,tol):
 ordered=correct=ties=tops=0;maxtie=0.
 for v in gs.values():
  a=np.asarray([r[actual] for r in v]);p=np.asarray([r[pred] for r in v]);tops+=int(int(np.argmax(p)) in set(np.flatnonzero(a>=a.max()-tol).tolist()))
  for i in range(5):
   for j in range(i+1,5):
    d=a[i]-a[j];q=p[i]-p[j]
    if abs(d)>tol:ordered+=1;correct+=int(d*q>0)
    else:ties+=1;maxtie=max(maxtie,abs(q))
 return {'ordered_pair_accuracy':float(correct/ordered) if ordered else 1.,'top_set_accuracy':float(tops/len(gs)),'maximum_tied_prediction_separation':float(maxtie),'ordered_pairs':ordered,'tied_pairs':ties}
def project_role(contract,models,data,raw,tol):
 lookup={(r['paired_group'],r['action']):r for r in data};gs=defaultdict(list)
 for x in raw:
  s=lookup[(x['paired_group'],x['action'])];idle=next(v for v in raw if v['paired_group']==x['paired_group'] and v['action']=='idle');effects={q:infer(contract,models[q],action_name=x['action'],state=s['state'])[1] for q in QUANTITIES};rawimp=x['raw_conditional_impulse_n_s'] if x['raw_contact_probability']>=.5 else 0.;idleimp=idle['raw_conditional_impulse_n_s'] if idle['raw_contact_probability']>=.5 else 0.;gs[x['paired_group']].append({'action':x['action'],'actual_position_x':x['actual_position_x_m'],'actual_velocity_x':x['actual_velocity_x_m_s'],'actual_contact':float(x['actual_contact']),'actual_impulse':x['actual_impulse_n_s'],'pred_position_x':x['raw_state'][0] if effects['position_x'] else idle['raw_state'][0],'pred_velocity_x':x['raw_state'][2] if effects['velocity_x'] else idle['raw_state'][2],'pred_contact':float(effects['contact']),'pred_impulse':rawimp if effects['impulse'] else idleimp,'effects':effects})
 for v in gs.values():v.sort(key=lambda r:r['action'])
 m={'position_x':outcome(gs,'actual_position_x','pred_position_x',tol),'velocity_x':outcome(gs,'actual_velocity_x','pred_velocity_x',tol),'contact':outcome(gs,'actual_contact','pred_contact',tol),'impulse':outcome(gs,'actual_impulse','pred_impulse',tol)};flat=[x for v in gs.values() for x in v];m['contact']['causal_score_auroc']=auc([x['actual_contact'] for x in flat],[x['pred_contact'] for x in flat]);m['reference_exact']=all(not any(x['effects'].values()) for x in flat if x['action']=='idle');return m,[{'paired_group':g,**x} for g,v in gs.items() for x in v]
def core_compute():
 c=load(CONFIG);keys=('round50_evidence','round57_evidence','round58_evidence','round59_evidence','round59_checkpoint');ps={k:path(c,k) for k in keys};e50,e57,e58,e59,cp=(load(ps[k]) for k in keys);models={q:head_from_dict(cp['heads'][q]) for q in QUANTITIES};ids={q:artifact_sha256(cp['heads'][q]) for q in QUANTITIES}
 if ids!=e59['head_identities'] or e59['passed'] or e58['passed']:raise ContractValidationError('reference invariant lineage differs')
 contract=ReferenceEffectContract(sha(ps['round59_checkpoint']),ids,c['reference_action'],tuple(c['reference_action_vector_m_s']));datasets={r:rows(e50,r,1e-9) for r in ('fit','selection','calibration','interpolation_test')};prob={q:{} for q in QUANTITIES};nonref_match=True
 for q in QUANTITIES:
  for role,data in datasets.items():
   met=probability_metrics(contract,models[q],data,q,e59['fit_prevalence'][q]);prob[q][role]=met
   raw=np.asarray([predict(models[q],[r['state']])[0] for r in data]);nonref_match&=all(met['probabilities'][i]==float(raw[i]) and met['events'][i]==bool(raw[i]>=models[q].decision_threshold) for i,r in enumerate(data) if r['action']!='idle')
 projections={};records=[]
 for role in ('calibration','interpolation_test'):
  m,z=project_role(contract,models,datasets[role],[x for x in e57['records'] if x['role']==role],1e-9);projections[role]=m;records.extend([{'role':role,**x} for x in z])
 for q in prob:
  for role in prob[q]:prob[q][role].pop('probabilities');prob[q][role].pop('events')
 return {'lineage':{k+'_sha256':sha(v) for k,v in ps.items()},'contract':contract.to_dict(),'contract_sha256':artifact_sha256(contract.to_dict()),'head_identities':ids,'probability_metrics':prob,'projection_metrics':projections,'projection_records':records,'audit':{'head_parameter_updates':0,'head_control_updates':0,'nonreference_outputs_identical':bool(nonref_match),'reference_rows':{r:sum(x['action']=='idle' for x in v) for r,v in datasets.items()},'alternate_action_overrides':0}}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round50_evidence','round57_evidence','round58_evidence','round59_evidence','round59_checkpoint');ups=[path(c,k) for k in keys];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};contract=from_dict(core['contract']);cp=load(path(c,'round59_checkpoint'));model=head_from_dict(cp['heads']['contact']);e50=load(path(c,'round50_evidence'));idle=next(s['transitions'][0] for s in e50['dataset_payload']['fit'] if s['transitions'][0]['action']=='idle');nonidle=next(s['transitions'][0] for s in e50['dataset_payload']['fit'] if s['transitions'][0]['action']!='idle');bad=copy.deepcopy(core['contract']);bad['reference_action']='retract';changed=copy.deepcopy(cp['heads']['contact']);changed['ridge']*=2
 neg=[expect('reference_name_vector_mismatch',lambda:infer(contract,model,action_name='idle',state=nonidle['state'])),expect('zero_vector_nonreference_name',lambda:infer(contract,model,action_name='chase',state=idle['state'])),expect('alternate_reference',lambda:from_dict(bad)),expect('changed_head_identity',lambda:infer(contract,head_from_dict(changed),action_name=nonidle['action'],state=nonidle['state'])),expect('target_injection',lambda:infer(contract,model,action_name='idle',state={**idle['state'],'target':[]})),expect('friction_injection',lambda:infer(contract,model,action_name='idle',state={**idle['state'],'friction':.2})),expect('trace_injection',lambda:infer(contract,model,action_name='idle',state={**idle['state'],'trace':{}})),expect('nonfinite_state',lambda:infer(contract,model,action_name='idle',state={**idle['state'],'values':[float('nan')]+idle['state']['values'][1:]}))]
 roles=('calibration','interpolation_test');quality=lambda r:all((m:=core['probability_metrics'][q][r])['auroc']>=c['minimum_auroc'] and m['balanced_accuracy']>=c['minimum_balanced_accuracy'] and m['false_effect_rate']<=c['maximum_false_effect_rate'] and m['brier_improvement_fraction']>=c['minimum_brier_improvement'] and m['ece_5_bins']<=c['maximum_ece'] and m['reference_exact_zero'] and m['finite_bounded'] for q in QUANTITIES);top=lambda r,q:core['projection_metrics'][r][q]['top_set_accuracy']>=(c['minimum_calibration_top_accuracy'] if r=='calibration' else c['minimum_interpolation_top_accuracy']);rank=lambda q:all(core['projection_metrics'][r][q]['ordered_pair_accuracy']>=c['minimum_pair_accuracy'] and top(r,q) for r in roles);ties=all(core['projection_metrics'][r][q]['maximum_tied_prediction_separation']<=c['maximum_tied_separation'][q] for r in roles for q in QUANTITIES);repro=canonical_json(core)==canonical_json(repeat) and remote==digest and before==after
 gates={'exact_lineage_heads_reference_and_units':all(len(v)==64 for v in core['lineage'].values()) and core['contract']['reference_action_vector_m_s']==[0.,0.],'unchanged_nonreference_head_behavior':core['audit']['head_parameter_updates']==core['audit']['head_control_updates']==0 and core['audit']['nonreference_outputs_identical'],'exact_reference_zero_all_roles':core['audit']['reference_rows']=={'fit':10,'selection':5,'calibration':5,'interpolation_test':3} and all(core['probability_metrics'][q][r]['reference_exact_zero'] for q in QUANTITIES for r in core['probability_metrics'][q]),'calibration_classifier_quality':quality('calibration'),'unseen_classifier_quality':quality('interpolation_test'),'projected_state_ranking':rank('position_x') and rank('velocity_x'),'projected_contact_impulse_ranking':rank('contact') and rank('impulse') and all(core['projection_metrics'][r]['contact']['causal_score_auroc']>=.9 for r in roles),'tie_stability_reference_projection_finiteness':ties and all(core['projection_metrics'][r]['reference_exact'] for r in roles),'strict_refusals':len(neg)==8 and all(x['status']=='pass' for x in neg),'deterministic_and_upstream_unchanged':repro};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round60-evidence/1.0','round':60,'title':'Reference-effect invariant','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'one-step paired quantity-effect and counterfactual ranking authority' if passed else 'no invariant-bound counterfactual authority','limits':['reference-self invariant plus frozen learned nonreference heads','one-step matched simulation only','no objective, planner, policy, hardware, or safety authority']};cpout=(CONFIG.parent/c['outputs']['contract']).resolve();cpout.write_text(json.dumps(core['contract'],indent=2,sort_keys=True)+'\n',encoding='utf-8');out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k!='projection_records'},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
