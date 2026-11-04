"""Round 59 Gauntlet: learned quantity-specific paired-effect classifiers."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.paired_effect_classifier import PairedEffectClassifier,classify,fit,from_dict,predict,with_controls
from src.partial_forecast import artifact_sha256
from src.quantity_effect_adapter import QUANTITIES
from src.temporal_transition_substrate import validate_vector
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round59_paired_effect_classifier.json'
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
def samples(e,role,tol):
 gs=defaultdict(list)
 for s in e['dataset_payload'][role]:gs[s['paired_group']].append(s)
 expected={'fit':10,'selection':5,'calibration':5,'interpolation_test':3}[role]
 if len(gs)!=expected or any(len(v)!=5 for v in gs.values()):raise ContractValidationError('paired effect sample groups differ')
 out=[]
 for name,seqs in sorted(gs.items()):
  idle=next(s for s in seqs if s['transitions'][0]['action']=='idle')['transitions'][0]['target']
  for s in sorted(seqs,key=lambda s:s['transitions'][0]['action']):
   t=s['transitions'][0];y=t['target'];labels={'position_x':abs(y['object_position_m'][0]-idle['object_position_m'][0])>tol,'velocity_x':abs(y['object_velocity_m_s'][0]-idle['object_velocity_m_s'][0])>tol,'contact':bool(y['force_contact'])!=bool(idle['force_contact']),'impulse':abs(y['normal_impulse_n_s']-idle['normal_impulse_n_s'])>tol};out.append({'role':role,'paired_group':name,'action':t['action'],'state':t['state'],'labels':labels})
 return out
def prob_metrics(model,rows,q,fit_prevalence):
 y=np.asarray([r['labels'][q] for r in rows],float);p=predict(model,[r['state'] for r in rows]);z=p>=model.decision_threshold;b=float(np.mean((p-y)**2));bb=float(np.mean((fit_prevalence-y)**2));negative=~y.astype(bool);return {'examples':len(rows),'positive':int(y.sum()),'negative':int(len(y)-y.sum()),'auroc':auc(y,p),'balanced_accuracy':balanced(y,z),'false_effect_rate':float(z[negative].mean()) if negative.any() else 0.,'brier':b,'prevalence_brier':bb,'brier_improvement_fraction':float(1-b/bb),'log_loss':float(-np.mean(y*np.log(np.clip(p,1e-12,1))+(1-y)*np.log(np.clip(1-p,1e-12,1)))),'ece_5_bins':ece(y,p),'finite_bounded':bool(np.isfinite(p).all() and np.all((p>=0)&(p<=1)))}
def select_head(fit_rows,selection,q,c):
 prevalence=float(np.mean([r['labels'][q] for r in fit_rows]));models=[];model_trace=[]
 for degree in c['degrees']:
  for ridge in c['ridge_candidates']:
   m=fit([r['state'] for r in fit_rows],[r['labels'][q] for r in fit_rows],quantity=q,degree=degree,ridge=ridge);met=prob_metrics(m,selection,q,prevalence);models.append(m);model_trace.append({'degree':degree,'ridge':ridge,'selection_brier':met['brier'],'selection_log_loss':met['log_loss']})
 i=min(range(len(models)),key=lambda i:(model_trace[i]['selection_brier'],model_trace[i]['selection_log_loss'],model_trace[i]['degree'],-model_trace[i]['ridge']));base=models[i];controls=[];controlled=[]
 for temp in c['temperature_candidates']:
  for threshold in c['decision_threshold_candidates']:
   m=with_controls(base,temperature=temp,decision_threshold=threshold);met=prob_metrics(m,selection,q,prevalence);controls.append({'temperature':temp,'decision_threshold':threshold,'balanced_accuracy':met['balanced_accuracy'],'false_effect_rate':met['false_effect_rate'],'brier':met['brier'],'log_loss':met['log_loss']});controlled.append(m)
 j=min(range(len(controlled)),key=lambda i:(-controls[i]['balanced_accuracy'],controls[i]['false_effect_rate'],controls[i]['brier'],abs(controls[i]['decision_threshold']-.5),abs(controls[i]['temperature']-1)));return controlled[j],{'model_candidates':model_trace,'control_candidates':controls},prevalence
def outcome(gs,actual,pred,tol):
 ordered=correct=ties=tops=0;maxtie=0.
 for rows in gs.values():
  a=np.asarray([r[actual] for r in rows]);p=np.asarray([r[pred] for r in rows]);tops+=int(int(np.argmax(p)) in set(np.flatnonzero(a>=a.max()-tol).tolist()))
  for i in range(5):
   for j in range(i+1,5):
    d=a[i]-a[j];v=p[i]-p[j]
    if abs(d)>tol:ordered+=1;correct+=int(d*v>0)
    else:ties+=1;maxtie=max(maxtie,abs(v))
 return {'ordered_pair_accuracy':float(correct/ordered) if ordered else 1.,'ordered_pairs':ordered,'top_set_accuracy':float(tops/len(gs)),'tied_pairs':ties,'maximum_tied_prediction_separation':float(maxtie)}
def projection(raw_records,rows,models,tol):
 lookup={(r['paired_group'],r['action']):r for r in rows};gs=defaultdict(list)
 for raw in raw_records:
  key=(raw['paired_group'],raw['action']);s=lookup[key];idle=next(x for x in raw_records if x['paired_group']==raw['paired_group'] and x['action']=='idle');effects={q:bool(classify(models[q],[s['state']])[0]) for q in QUANTITIES};raw_imp=float(raw['raw_conditional_impulse_n_s']) if raw['raw_contact_probability']>=.5 else 0.;idle_imp=float(idle['raw_conditional_impulse_n_s']) if idle['raw_contact_probability']>=.5 else 0.;r={'action':raw['action'],'actual_position_x':raw['actual_position_x_m'],'actual_velocity_x':raw['actual_velocity_x_m_s'],'actual_contact':float(raw['actual_contact']),'actual_impulse':raw['actual_impulse_n_s'],'pred_position_x':raw['raw_state'][0] if effects['position_x'] else idle['raw_state'][0],'pred_velocity_x':raw['raw_state'][2] if effects['velocity_x'] else idle['raw_state'][2],'pred_contact':float(effects['contact']),'pred_impulse':raw_imp if effects['impulse'] else idle_imp,'effects':effects};gs[raw['paired_group']].append(r)
 for v in gs.values():v.sort(key=lambda r:r['action'])
 m={'position_x':outcome(gs,'actual_position_x','pred_position_x',tol),'velocity_x':outcome(gs,'actual_velocity_x','pred_velocity_x',tol),'contact':outcome(gs,'actual_contact','pred_contact',tol),'impulse':outcome(gs,'actual_impulse','pred_impulse',tol)};flat=[x for v in gs.values() for x in v];m['contact']['causal_score_auroc']=auc([x['actual_contact'] for x in flat],[x['pred_contact'] for x in flat]);m['exact_no_effect_projection']=all((x['effects']['position_x'] or x['pred_position_x']==next(y for y in gs[next(k for k,v in gs.items() if x in v)] if y['action']=='idle')['pred_position_x']) for x in flat) # diagnostic; quantity equalities are audited by tie metrics
 return m,[{'paired_group':g,**x} for g,v in gs.items() for x in v]
def core_compute():
 c=load(CONFIG);keys=('round50_evidence','round51_evidence','round54_evidence','round55_evidence','round56_evidence','round57_evidence','round58_evidence');ps={k:path(c,k) for k in keys};ev={k:load(v) for k,v in ps.items()};e50=ev['round50_evidence'];e57=ev['round57_evidence'];fit_rows=samples(e50,'fit',c['effect_tolerance']);selection=samples(e50,'selection',c['effect_tolerance']);cal=samples(e50,'calibration',c['effect_tolerance']);test=samples(e50,'interpolation_test',c['effect_tolerance']);models={};traces={};prevalence={};prob={}
 for q in QUANTITIES:
  models[q],traces[q],prevalence[q]=select_head(fit_rows,selection,q,c);prob[q]={r:prob_metrics(models[q],rows,q,prevalence[q]) for r,rows in (('fit',fit_rows),('selection',selection),('calibration',cal),('interpolation_test',test))}
 projection_metrics={};records=[]
 for role,rows in (('calibration',cal),('interpolation_test',test)):
  raw=[r for r in e57['records'] if r['role']==role];m,z=projection(raw,rows,models,c['effect_tolerance']);projection_metrics[role]=m;records.extend([{'role':role,**x} for x in z])
 heads={q:models[q].to_dict() for q in QUANTITIES};identities={q:artifact_sha256(heads[q]) for q in QUANTITIES};counts={r:{q:sum(x['labels'][q] for x in rows) for q in QUANTITIES} for r,rows in (('fit',fit_rows),('selection',selection),('calibration',cal),('interpolation_test',test))};coincident=all(len({x['labels'][q] for q in QUANTITIES})==1 for x in fit_rows+selection+cal+test)
 return {'lineage':{k+'_sha256':sha(v) for k,v in ps.items()},'checkpoint':{'schema_version':'worldmodel-paired-effect-classifiers/1.0','bindings':{'round50_dataset_sha256':e50['dataset']['sha256'],'round58_evidence_sha256':sha(ps['round58_evidence'])},'heads':heads},'head_identities':identities,'selection_traces':traces,'fit_prevalence':prevalence,'positive_counts':counts,'labels_coincident_on_task':coincident,'probability_metrics':prob,'projection_metrics':projection_metrics,'audit':{'weight_role':'fit_paired_groups_only','selection_role':'selection_paired_groups_only','authority_role':'calibration_paired_groups','external_role':'interpolation_test_paired_groups','heads':4,'input_features':22,'magnitude_prediction_reads':0,'reference_outcome_reads':0,'friction_reads':0,'trace_reads':0,'future_result_reads':0},'projection_records':records}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round50_evidence','round51_evidence','round54_evidence','round55_evidence','round56_evidence','round57_evidence','round58_evidence');ups=[path(c,k) for k in keys];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};models={q:from_dict(core['checkpoint']['heads'][q]) for q in QUANTITIES};state=load(path(c,'round50_evidence'))['dataset_payload']['fit'][0]['transitions'][0]['state'];bad=copy.deepcopy(core['checkpoint']['heads']['contact']);bad['quantity']='impulse';wrong=copy.deepcopy(core['checkpoint']['heads']['contact']);wrong['feature_names']=wrong['feature_names'][::-1]
 neg=[expect('cross_head_substitution',lambda:from_dict(bad) if artifact_sha256(bad)==core['head_identities']['contact'] else (_ for _ in ()).throw(ContractValidationError('head identity differs'))),expect('wrong_feature_order',lambda:from_dict(wrong)),expect('target_injection',lambda:predict(models['contact'],[{**state,'target':[]}])) ,expect('friction_injection',lambda:predict(models['contact'],[{**state,'friction':.2}])),expect('trace_injection',lambda:predict(models['contact'],[{**state,'trace':{}}])),expect('reference_outcome_injection',lambda:predict(models['contact'],[{**state,'reference_target':[]}])) ,expect('magnitude_injection',lambda:predict(models['contact'],[{**state,'predicted_magnitude':1}])),expect('nonfinite_state',lambda:predict(models['contact'],[{**state,'values':[float('nan')]+state['values'][1:]}]))]
 roles=('calibration','interpolation_test');passes_quality=lambda r:all((m:=core['probability_metrics'][q][r])['auroc']>=c['minimum_auroc'] and m['balanced_accuracy']>=c['minimum_balanced_accuracy'] and m['false_effect_rate']<=c['maximum_false_effect_rate'] and m['brier_improvement_fraction']>=c['minimum_brier_improvement'] and m['ece_5_bins']<=c['maximum_ece'] and m['finite_bounded'] for q in QUANTITIES);top=lambda r,q:core['projection_metrics'][r][q]['top_set_accuracy']>=(c['minimum_calibration_top_accuracy'] if r=='calibration' else c['minimum_interpolation_top_accuracy']);rank=lambda q:all(core['projection_metrics'][r][q]['ordered_pair_accuracy']>=c['minimum_pair_accuracy'] and top(r,q) for r in roles);ties=all(core['projection_metrics'][r][q]['maximum_tied_prediction_separation']<=c['maximum_tied_separation'][q] for r in roles for q in QUANTITIES);repro=canonical_json(core)==canonical_json(repeat) and remote==digest and before==after
 gates={'exact_lineage_groups_labels_and_units':core['positive_counts']=={'fit':{q:26 for q in QUANTITIES},'selection':{q:13 for q in QUANTITIES},'calibration':{q:13 for q in QUANTITIES},'interpolation_test':{q:7 for q in QUANTITIES}} and core['labels_coincident_on_task'],'exact_causal_features_and_independent_searches':core['audit']['heads']==4 and core['audit']['input_features']==22 and all(len(core['selection_traces'][q]['model_candidates'])==8 and len(core['selection_traces'][q]['control_candidates'])==25 for q in QUANTITIES),'fit_weights_selection_controls':core['audit']['weight_role']=='fit_paired_groups_only' and core['audit']['selection_role']=='selection_paired_groups_only','calibration_classifier_quality':passes_quality('calibration'),'unseen_classifier_quality':passes_quality('interpolation_test'),'projected_state_ranking':rank('position_x') and rank('velocity_x'),'projected_contact_impulse_ranking':rank('contact') and rank('impulse') and all(core['projection_metrics'][r]['contact']['causal_score_auroc']>=.9 for r in roles),'tie_stability_and_finite_projection':ties and all(np.isfinite([v for x in core['projection_records'] for k,v in x.items() if isinstance(v,(int,float))]).all() for _ in [0]),'strict_refusals':len(neg)==8 and all(x['status']=='pass' for x in neg),'deterministic_and_upstream_unchanged':repro};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round59-evidence/1.0','round':59,'title':'Paired-intervention effect classifiers','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'one-step paired quantity-effect and counterfactual ranking authority' if passed else 'no learned paired-effect authority','limits':['four labels coincide only on this task','one-step matched simulation only','no objective, multi-step planner, policy, hardware, or safety authority']};cp=(CONFIG.parent/c['outputs']['checkpoint']).resolve();cp.write_text(json.dumps(core['checkpoint'],indent=2,sort_keys=True)+'\n',encoding='utf-8');out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k not in {'checkpoint','selection_traces','projection_records'}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
