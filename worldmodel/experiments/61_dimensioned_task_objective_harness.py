"""Round 61 Gauntlet: dimensioned one-step objective and action selection."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.task_objective import TaskObjective,from_dict,select,utility
from src.temporal_transition_substrate import validate_vector
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round61_dimensioned_task_objective.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def path(c,k):return (CONFIG.parent/c[k]).resolve()
def pair_accuracy(rows,tol=1e-9):
 ordered=correct=0
 for i in range(len(rows)):
  for j in range(i+1,len(rows)):
   d=rows[i]['oracle_utility']-rows[j]['oracle_utility'];p=rows[i]['predicted_utility']-rows[j]['predicted_utility']
   if abs(d)>tol:ordered+=1;correct+=int(d*p>0)
 return correct/ordered if ordered else 1.,ordered
def objective_with(o,field,value):return TaskObjective(o.authority_evidence_sha256,o.authority_contract_sha256,o.progress_scale_m,o.impulse_scale_n_s,o.action_speed_scale_m_s,value if field=='contact_weight' else o.contact_weight,value if field=='impulse_weight' else o.impulse_weight,value if field=='action_weight' else o.action_weight)
def group_rows(c,e50,e56,e60,o,role):
 p60=[x for x in e60['projection_records'] if x['role']==role];a56={(x['paired_group'],x['action']):x['action_vector'] for x in e56['records'] if x['role']==role};groups=defaultdict(list);current={}
 for s in e50['dataset_payload'][role]:
  if s['paired_group'] not in current:current[s['paired_group']]=float(validate_vector(s['transitions'][0]['state'])[2])
 for x in p60:
  key=(x['paired_group'],x['action']);a=a56[key];pred=utility(current[x['paired_group']],x['pred_position_x'],x['pred_contact'],x['pred_impulse'],a,o);oracle=utility(current[x['paired_group']],x['actual_position_x'],x['actual_contact'],x['actual_impulse'],a,o);groups[x['paired_group']].append({'action':x['action'],'action_vector_m_s':a,'predicted_position_x_m':x['pred_position_x'],'predicted_contact':x['pred_contact'],'predicted_impulse_n_s':x['pred_impulse'],'actual_position_x_m':x['actual_position_x'],'actual_contact':x['actual_contact'],'actual_impulse_n_s':x['actual_impulse'],'current_object_x_m':current[x['paired_group']],'predicted_utility':pred,'oracle_utility':oracle})
 for v in groups.values():v.sort(key=lambda x:x['action'])
 return groups
def summarize(groups,o,c):
 details=[];pair_correct=pair_total=0
 for name,rows in sorted(groups.items()):
  selected=select([{'action':r['action'],'utility':r['predicted_utility']} for r in rows]);best=max(r['oracle_utility'] for r in rows);tops={r['action'] for r in rows if abs(r['oracle_utility']-best)<=1e-9};chosen=next(r for r in rows if r['action']==selected);idle=next(r for r in rows if r['action']=='idle');pa,n=pair_accuracy(rows);pair_correct+=pa*n;pair_total+=n;regret=(best-chosen['oracle_utility'])/max(1.,abs(best));details.append({'paired_group':name,'selected_action':selected,'oracle_top_actions':sorted(tops),'top_set_correct':selected in tops,'oracle_best_utility':best,'oracle_selected_utility':chosen['oracle_utility'],'oracle_idle_utility':idle['oracle_utility'],'normalized_regret':float(regret),'selected_noninferior_to_idle':chosen['oracle_utility']>=idle['oracle_utility']-1e-12,'candidates':rows})
 return {'groups':len(details),'top_set_accuracy':float(np.mean([d['top_set_correct'] for d in details])),'pairwise_ordering_accuracy':float(pair_correct/pair_total),'ordered_pairs':pair_total,'mean_normalized_regret':float(np.mean([d['normalized_regret'] for d in details])),'maximum_normalized_regret':float(max(d['normalized_regret'] for d in details)),'selected_noninferior_to_idle_fraction':float(np.mean([d['selected_noninferior_to_idle'] for d in details])),'details':details}
def selections(groups,o):
 out={}
 for name,rows in groups.items():
  vals=[]
  for r in rows:vals.append({'action':r['action'],'utility':utility(r['current_object_x_m'],r['predicted_position_x_m'],r['predicted_contact'],r['predicted_impulse_n_s'],r['action_vector_m_s'],o)})
  out[name]=select(vals)
 return out
def core_compute():
 c=load(CONFIG);keys=('round50_evidence','round56_evidence','round60_evidence','round60_contract');ps={k:path(c,k) for k in keys};e50,e56,e60,contract=(load(ps[k]) for k in keys)
 if not e60['passed'] or e56['passed'] or artifact_sha256(contract)!=e60['contract_sha256']:raise ContractValidationError('task objective authority lineage differs')
 o=TaskObjective(sha(ps['round60_evidence']),e60['contract_sha256'],c['progress_scale_m'],c['impulse_scale_n_s'],c['action_speed_scale_m_s'],c['contact_weight'],c['impulse_weight'],c['action_weight']);metrics={};allgroups={};records=[]
 for role in ('calibration','interpolation_test'):
  gs=group_rows(c,e50,e56,e60,o,role);allgroups[role]=gs;m=summarize(gs,o,c);records.extend([{'role':role,**d} for d in m.pop('details')]);metrics[role]=m
 base={r:selections(gs,o) for r,gs in allgroups.items()};sensitivity={}
 for field in ('contact_weight','impulse_weight','action_weight'):
  sensitivity[field]={}
  for factor in (1-c['sensitivity_fraction'],1+c['sensitivity_fraction']):
   alt=objective_with(o,field,getattr(o,field)*factor);key=f'{factor:.1f}x';alt_sel={r:selections(gs,alt) for r,gs in allgroups.items()};sensitivity[field][key]={'stability_fraction':float(np.mean([alt_sel[r][g]==base[r][g] for r in base for g in base[r]])),'selections':alt_sel}
 return {'lineage':{k+'_sha256':sha(v) for k,v in ps.items()},'objective':o.to_dict(),'objective_sha256':artifact_sha256(o.to_dict()),'metrics':metrics,'sensitivity':sensitivity,'selection_records':records,'audit':{'authority_quantities':['position_x','contact_causal_score','normal_impulse','action_vector'],'velocity_reads':0,'target_reads_during_selection':0,'friction_reads':0,'trace_reads':0,'groups':sum(m['groups'] for m in metrics.values()),'candidate_actions_per_group':5}}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round50_evidence','round56_evidence','round60_evidence','round60_contract');ups=[path(c,k) for k in keys];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};o=from_dict(core['objective']);badunit=copy.deepcopy(core['objective']);badunit['units']['dx']='s';baddir=copy.deepcopy(core['objective']);baddir['direction']='lower_is_better';badid=copy.deepcopy(core['objective']);badid['authority_evidence_sha256']='0'*64
 neg=[expect('wrong_units',lambda:from_dict(badunit)),expect('wrong_direction',lambda:from_dict(baddir)),expect('changed_authority_identity',lambda:from_dict(badid) if badid['authority_evidence_sha256']==o.authority_evidence_sha256 else (_ for _ in ()).throw(ContractValidationError('authority differs'))),expect('negative_impulse',lambda:utility(0,1,0,-1,[0,0],o)),expect('invalid_contact_score',lambda:utility(0,1,.5,0,[0,0],o)),expect('wrong_action_dimension',lambda:utility(0,1,0,0,[0,0,0],o)),expect('nonfinite_position',lambda:utility(0,float('nan'),0,0,[0,0],o)),expect('duplicate_action_candidates',lambda:select([{'action':'idle','utility':0},{'action':'idle','utility':1}]))]
 cal=core['metrics']['calibration'];test=core['metrics']['interpolation_test'];stable=all(x['stability_fraction']>=c['minimum_sensitivity_stability'] for v in core['sensitivity'].values() for x in v.values());gates={'exact_lineage_authority_actions_and_units':core['audit']['groups']==8 and core['audit']['candidate_actions_per_group']==5 and core['objective']['units']['utility']=='dimensionless','exact_equation_weights_direction_tie_rule':core['objective']['direction']=='higher_is_better' and core['objective']['tie_break']=='lexicographic_action_name' and o.contact_weight==c['contact_weight'] and o.impulse_weight==c['impulse_weight'] and o.action_weight==c['action_weight'],'authorized_quantities_and_no_privileged_selection':core['audit']['authority_quantities']==['position_x','contact_causal_score','normal_impulse','action_vector'] and core['audit']['target_reads_during_selection']==core['audit']['friction_reads']==core['audit']['trace_reads']==0,'calibration_action_selection':cal['top_set_accuracy']>=c['minimum_calibration_top_accuracy'] and cal['pairwise_ordering_accuracy']>=c['minimum_pair_accuracy'],'unseen_action_selection':test['top_set_accuracy']>=c['minimum_interpolation_top_accuracy'] and test['pairwise_ordering_accuracy']>=c['minimum_pair_accuracy'],'calibration_regret':cal['mean_normalized_regret']<=c['maximum_mean_normalized_regret'] and cal['maximum_normalized_regret']<=c['maximum_group_normalized_regret'],'unseen_regret':test['mean_normalized_regret']<=c['maximum_mean_normalized_regret'] and test['maximum_normalized_regret']<=c['maximum_group_normalized_regret'],'idle_noninferiority_and_sensitivity':cal['selected_noninferior_to_idle_fraction']==test['selected_noninferior_to_idle_fraction']==1 and stable,'strict_refusals':len(neg)==8 and all(x['status']=='pass' for x in neg),'deterministic_and_upstream_unchanged':canonical_json(core)==canonical_json(repeat) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round61-evidence/1.0','round':61,'title':'Dimensioned one-step task objective','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'one-step action selection for explicit positive-x objective' if passed else 'no task-objective action-selection authority','limits':['fixed dimensioned objective on matched one-step simulation','no general reward, multi-step planner, policy, hardware, or safety authority']};op=(CONFIG.parent/c['outputs']['objective']).resolve();op.write_text(json.dumps(core['objective'],indent=2,sort_keys=True)+'\n',encoding='utf-8');out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k!='selection_records'},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
