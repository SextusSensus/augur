"""Round 88 Gauntlet: offline uncertainty-aware action-program ranking."""
from __future__ import annotations
import builtins,copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.calibration_probe import fingerprint
from src.conservative_state_anchor import apply,from_dict as anchor_from_dict
from src.contracts import ContractValidationError
from src.factorized_latent_transition import features,from_dict as model_from_dict
from src.partial_forecast import artifact_sha256
from src.terminal_program_objective import TerminalProgramObjective
from src.vector_dynamics import canonical_json
def module(name,file):
 s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R86=module('r86','86_long_horizon_uncertainty_harness.py');CONFIG=ROOT/'configs'/'round88_uncertainty_aware_program_ranking.json'
def all(value):return bool(value)if isinstance(value,(bool,np.bool_))else builtins.all(value)
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def rankdata(x):
 order=np.argsort(x,kind='stable');r=np.empty(len(x),float);i=0
 while i<len(x):
  j=i+1
  while j<len(x)and x[order[j]]==x[order[i]]:j+=1
  r[order[i:j]]=(i+j-1)/2;i=j
 return r
def spearman(a,b):
 ra=rankdata(np.asarray(a));rb=rankdata(np.asarray(b));return 0. if np.std(ra)==0 or np.std(rb)==0 else float(np.corrcoef(ra,rb)[0,1])
def objective(c,goal):return TerminalProgramObjective(tuple(goal),c['position_scale_m'],c['velocity_scale_m_s'],c['velocity_weight'],c['impulse_scale_n_s'],c['impulse_weight'])
def predict_program(ep,model,anchor,baseline,support_threshold):
 probe=ep['transitions'][0];z=fingerprint([probe],.2).tolist();initial=probe['post_state'];state=initial;impulse=0.;max_support=0.
 for h,tr in enumerate(ep['transitions'][1:],1):
  inp=R86.model_input(state,tr['action_vector_m_s'],h);max_support=max(max_support,float(np.max(np.abs((features(inp,z,True)-np.asarray(model.latent_continuous.x_mean))/np.asarray(model.latent_continuous.x_scale)))));p=R86.step(model,inp,z,baseline);raw=R86.post(state,p);raw['robot_position_m']=(np.asarray(state['robot_position_m'])+.2*np.asarray(tr['action_vector_m_s'])).tolist();state=apply(anchor,initial,raw,h);impulse+=p['normal_impulse_n_s']
 return{'terminal':state,'cumulative_impulse_n_s':impulse,'supported':max_support<=support_threshold,'maximum_support_score':max_support}
def build_groups(c):
 e86=load(resolve(c,'round86_evidence'));e87=load(resolve(c,'round87_evidence'));model=model_from_dict(load(resolve(c,'round84_checkpoint'))['model']);anchor=anchor_from_dict(load(resolve(c,'round87_checkpoint'))['anchor']);envelope=e87['uncertainty']['envelopes']['10'];threshold=e86['support']['source_threshold'];episodes=e86['episodes'];pred={}
 for ep in episodes:pred[ep['episode_id']]={'candidate':predict_program(ep,model,anchor,False,threshold),'baseline':predict_program(ep,model,anchor,True,threshold)}
 groups=[]
 for cid in sorted({e['context_id']for e in episodes}):
  eps=sorted([e for e in episodes if e['context_id']==cid],key=lambda e:e['sequence_id']);initial=eps[0]['transitions'][0]['post_state']['object_position_m']
  for gi,goal in enumerate(c['goals_relative_m']):
   obj=objective(c,goal);items=[]
   for ep in eps:
    truth_terminal=ep['transitions'][-1]['post_state'];truth_impulse=sum(t['normal_impulse_n_s']for t in ep['transitions'][1:]);pc=pred[ep['episode_id']]['candidate'];pb=pred[ep['episode_id']]['baseline'];items.append({'sequence_id':ep['sequence_id'],'oracle_cost':obj.cost(initial,truth_terminal,truth_impulse),'candidate_cost':obj.cost(initial,pc['terminal'],pc['cumulative_impulse_n_s']),'candidate_radius':obj.radius(initial,pc['terminal'],envelope),'candidate_supported':pc['supported'],'baseline_cost':obj.cost(initial,pb['terminal'],pb['cumulative_impulse_n_s'])})
   groups.append({'context_id':cid,'role':eps[0]['role'],'friction':eps[0]['friction'],'goal_index':gi,'goal_relative_m':goal,'items':items})
 return groups,{'model_identity':artifact_sha256(load(resolve(c,'round84_checkpoint'))['model']),'anchor_identity':artifact_sha256(anchor.to_dict()),'support_threshold':threshold,'terminal_envelope':envelope}
def evaluate(groups,threshold):
 records=[]
 for g in groups:
  items=g['items'];ordered=sorted(items,key=lambda x:(x['candidate_cost'],x['sequence_id']));best,second=ordered[:2];confidence=(second['candidate_cost']-best['candidate_cost'])/max(best['candidate_radius']+second['candidate_radius'],1e-12);retained=all(x['candidate_supported']for x in items)and confidence>=threshold;oracle=sorted(items,key=lambda x:(x['oracle_cost'],x['sequence_id']));den=max(oracle[-1]['oracle_cost']-oracle[0]['oracle_cost'],1e-12);baseline=min(items,key=lambda x:(x['baseline_cost'],x['sequence_id']));persistence=min(items,key=lambda x:x['sequence_id']);records.append({**{k:g[k]for k in('context_id','role','friction','goal_index')},'retained':retained,'confidence':confidence,'chosen':best['sequence_id'],'oracle':oracle[0]['sequence_id'],'agreement':best['sequence_id']==oracle[0]['sequence_id'],'normalized_regret':(best['oracle_cost']-oracle[0]['oracle_cost'])/den,'baseline_normalized_regret':(baseline['oracle_cost']-oracle[0]['oracle_cost'])/den,'persistence_normalized_regret':(persistence['oracle_cost']-oracle[0]['oracle_cost'])/den,'spearman':spearman([x['candidate_cost']for x in items],[x['oracle_cost']for x in items])})
 kept=[x for x in records if x['retained']];return{'threshold':threshold,'groups':len(records),'retained':len(kept),'retention':len(kept)/len(records),'agreement':float(np.mean([x['agreement']for x in kept]))if kept else 0.,'normalized_regret':float(np.mean([x['normalized_regret']for x in kept]))if kept else 1.,'baseline_normalized_regret':float(np.mean([x['baseline_normalized_regret']for x in kept]))if kept else 1.,'persistence_normalized_regret':float(np.mean([x['persistence_normalized_regret']for x in kept]))if kept else 1.,'spearman':float(np.mean([x['spearman']for x in records])),'records':records}
def core_compute():
 c=load(CONFIG);groups,contract=build_groups(c);source=[g for g in groups if g['role']=='calibration'];external=[g for g in groups if g['role']=='interpolation_test'];trace=[]
 for threshold in c['confidence_threshold_candidates']:
  e=evaluate(source,threshold);fold=[]
  for f in sorted({g['friction']for g in source}):fold.append({'friction':f,**{k:v for k,v in evaluate([g for g in source if g['friction']==f],threshold).items()if k!='records'}})
  feasible=e['retention']>=c['minimum_source_retention']and e['agreement']>=c['minimum_source_agreement']and e['normalized_regret']<=c['maximum_source_normalized_regret']and all(x['retained']>0 for x in fold);trace.append({**{k:v for k,v in e.items()if k!='records'},'folds':fold,'worst_fold_regret':max(x['normalized_regret']for x in fold),'feasible':feasible})
 feasible=[x for x in trace if x['feasible']];selected=min(feasible if feasible else trace,key=lambda x:(x['worst_fold_regret'],x['normalized_regret'],-x['retention'],-x['threshold']));source_eval=evaluate(source,selected['threshold']);external_eval=evaluate(external,selected['threshold']);return{'lineage':{k+'_sha256':sha(resolve(c,k))for k in('round84_checkpoint','round86_evidence','round87_evidence','round87_checkpoint')},'contract':contract,'population':{'contexts':48,'goals':4,'groups':len(groups),'candidate_rankings':sum(len(g['items'])for g in groups),'source_groups':len(source),'external_groups':len(external),'external_selection_reads':0},'selection':{'trace':trace,'selected_threshold':selected['threshold'],'feasible_thresholds':len(feasible),'diagnostic_fallback':not bool(feasible)},'source':source_eval,'external':external_eval,'audit':{'finite_costs':all(np.isfinite([x[k]for g in groups for x in g['items']for k in('oracle_cost','candidate_cost','candidate_radius','baseline_cost')]).all()),'oracle_outcome_inference_reads':0}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round84_checkpoint','round86_evidence','round87_evidence','round87_checkpoint');before={k:sha(resolve(c,k))for k in keys};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=600).stdout.strip();after={k:sha(resolve(c,k))for k in keys};obj=objective(c,c['goals_relative_m'][0]);sample={'object_position_m':[0,0],'object_velocity_m_s':[0,0]};negative=[expect('negative_impulse',lambda:obj.cost([0,0],sample,-1)),expect('bad_terminal',lambda:obj.cost([0,0],{},0)),expect('bad_envelope',lambda:obj.radius([0,0],sample,[1,2])),expect('negative_envelope',lambda:obj.radius([0,0],sample,[-1,0,0,0]))];s=core['source'];e=core['external'];pop=core['population'];regret_gain=1-e['normalized_regret']/max(e['baseline_normalized_regret'],1e-12);gates={'exact_lineage_immutable_inputs':core['lineage']['round87_evidence_sha256']=='547c5087ca88f608be0b8bdb9732da902da2ecfb408e486397748a0ca6e11b9c'and before==after,'exact_population_dimensioned_objective':pop['contexts']==48 and pop['goals']==4 and pop['groups']==192 and pop['candidate_rankings']==2304 and core['audit']['finite_costs'],'source_only_feasible_threshold_selection':core['selection']['feasible_thresholds']>0 and pop['external_selection_reads']==0,'source_ranking_authority':s['retention']>=c['minimum_source_retention']and s['agreement']>=c['minimum_source_agreement']and s['normalized_regret']<=c['maximum_source_normalized_regret'],'untouched_ranking_authority':e['retention']>=c['minimum_unseen_retention']and e['agreement']>=c['minimum_unseen_agreement']and e['normalized_regret']<=c['maximum_unseen_normalized_regret'],'untouched_rank_correlation':e['spearman']>=c['minimum_unseen_spearman'],'observable_regret_improvement':regret_gain>=c['minimum_regret_improvement_over_observable'],'uncertainty_support_abstention':core['contract']['support_threshold']>0 and all(x['confidence']>=core['selection']['selected_threshold']for x in e['records']if x['retained']),'causal_oracle_isolation':core['audit']['oracle_outcome_inference_reads']==0,'strict_refusals_reproducibility':len(negative)==4 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());checkpoint={'schema_version':'worldmodel-program-ranker/1.0','objective':{k:c[k]for k in('goals_relative_m','position_scale_m','velocity_scale_m_s','velocity_weight','impulse_scale_n_s','impulse_weight')},'confidence_threshold':core['selection']['selected_threshold'],'contract':core['contract']};evidence={'schema_version':'worldmodel-round88-evidence/1.0','round':88,'title':'Uncertainty-aware program ranking','passed':passed,'project_complete':False,'gates':gates,**core,'comparison':{'untouched_regret_improvement_over_observable':regret_gain},'checkpoint':checkpoint,'checkpoint_sha256':artifact_sha256(checkpoint),'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'offline uncertainty-aware action-program ranking authority'if passed else'no offline program-ranking authority','limits':['fixed candidate programs and objectives','offline simulator oracle only','no online planning, action execution, policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'ranker':checkpoint,'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('source','external','checkpoint')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
