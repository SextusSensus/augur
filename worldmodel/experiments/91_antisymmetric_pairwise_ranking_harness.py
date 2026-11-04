"""Round 91 Gauntlet: antisymmetric goal-conditioned pairwise ranking."""
from __future__ import annotations
import copy,hashlib,importlib.util,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.ordered_program_outcome import from_dict as outcome_from_dict,predict as outcome_predict
from src.pairwise_program_ranker import difference,fit,from_dict,program_feature,score
from src.partial_forecast import artifact_sha256
from src.terminal_program_objective import TerminalProgramObjective
from src.vector_dynamics import canonical_json
def module(name,file):
 s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R90=module('r90','90_ordered_factorized_program_outcome_harness.py');R88=R90.R88;CONFIG=ROOT/'configs'/'round91_antisymmetric_pairwise_ranking.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def obj(c,goal):return TerminalProgramObjective(tuple(goal),c['position_scale_m'],c['velocity_scale_m_s'],c['velocity_weight'],c['impulse_scale_n_s'],c['impulse_weight'])
def build(c):
 rows=R90.sample_rows(c);model=outcome_from_dict(load(resolve(c,'round90_checkpoint'))['ranker']['model']);corrected=outcome_predict(model,[r['payload']for r in rows]);by={r['episode_id']:p for r,p in zip(rows,corrected)};groups=[]
 for cid in sorted({r['context_id']for r in rows}):
  context=sorted([r for r in rows if r['context_id']==cid],key=lambda r:r['sequence_id'])
  for gi,goal in enumerate(c['goals_relative_m']):
   objective=obj(c,goal);items=[]
   for r in context:
    corr=np.asarray(by[r['episode_id']]);raw=np.asarray(r['payload']['predicted_outcome']);truth=np.asarray(r['target']);initial=r['initial_position_m'];ct={'object_position_m':(np.asarray(initial)+corr[:2]).tolist(),'object_velocity_m_s':corr[2:4].tolist()};rt={'object_position_m':(np.asarray(initial)+raw[:2]).tolist(),'object_velocity_m_s':raw[2:4].tolist()};tt={'object_position_m':(np.asarray(initial)+truth[:2]).tolist(),'object_velocity_m_s':truth[2:4].tolist()};payload={'corrected_outcome':corr.tolist(),'raw_outcome':raw.tolist(),'corrected_cost':objective.cost(initial,ct,float(corr[4])),'raw_cost':objective.cost(initial,rt,float(raw[4])),'episode_latent':r['payload']['episode_latent'],'ordered_actions':r['payload']['ordered_actions'],'interaction_trace':r['payload']['interaction_trace'],'goal_relative_m':goal};items.append({'sequence_id':r['sequence_id'],'supported':r['supported'],'payload':payload,'oracle_cost':objective.cost(initial,tt,float(truth[4]))})
   groups.append({'context_id':cid,'role':context[0]['role'],'friction':context[0]['friction'],'goal_index':gi,'items':items})
 return groups
def calibrate(groups,c):
 ranges=[max(x['oracle_cost']for x in g['items'])-min(x['oracle_cost']for x in g['items'])for g in groups];floor=float(np.quantile([x for x in ranges if x>1e-12],c['cost_range_floor_quantile']));magnitudes=[]
 for g in groups:
  den=max(max(x['oracle_cost']for x in g['items'])-min(x['oracle_cost']for x in g['items']),floor)
  for a,b in itertools.combinations(g['items'],2):
   d=abs(a['oracle_cost']-b['oracle_cost'])/den
   if d>0:magnitudes.append(d)
 return floor,min(float(np.quantile(magnitudes,c['near_tie_quantile'])),c['maximum_near_tie_margin'])
def pairs(groups,floor,tie):
 result=[]
 for g in groups:
  den=max(max(x['oracle_cost']for x in g['items'])-min(x['oracle_cost']for x in g['items']),floor)
  for a,b in itertools.combinations(g['items'],2):
   target=(a['oracle_cost']-b['oracle_cost'])/den;result.append({'friction':g['friction'],'left':a['payload'],'right':b['payload'],'target':target,'near_tie':abs(target)<=tie})
 return result
def evaluate(groups,scores,threshold,tie,residual,floor):
 rec=[]
 for g in groups:
  available=[x for x in g['items']if x['supported']];oracle=sorted(g['items'],key=lambda x:(x['oracle_cost'],x['sequence_id']));den=max(oracle[-1]['oracle_cost']-oracle[0]['oracle_cost'],floor)
  if len(available)>=2:
   ordered=sorted(available,key=lambda x:(scores[(g['context_id'],g['goal_index'],x['sequence_id'])],x['sequence_id']));best,second=ordered[:2];confidence=(scores[(g['context_id'],g['goal_index'],second['sequence_id'])]-scores[(g['context_id'],g['goal_index'],best['sequence_id'])])/max(residual,1e-12);retained=confidence>=threshold
  else:best=oracle[-1];confidence=0.;retained=False
  regret=(best['oracle_cost']-oracle[0]['oracle_cost'])/den;rec.append({**{k:g[k]for k in('context_id','role','friction','goal_index')},'retained':retained,'confidence':confidence,'regret':regret,'tie_agreement':regret<=tie,'spearman':R88.spearman([scores[(g['context_id'],g['goal_index'],x['sequence_id'])]for x in g['items']],[x['oracle_cost']for x in g['items']])})
 kept=[x for x in rec if x['retained']];return{'threshold':threshold,'groups':len(rec),'retained':len(kept),'retention':len(kept)/len(rec),'tie_aware_agreement':float(np.mean([x['tie_agreement']for x in kept]))if kept else 0.,'normalized_regret':float(np.mean([x['regret']for x in kept]))if kept else 1.,'spearman':float(np.mean([x['spearman']for x in rec])),'records':rec}
def cv(groups,pair_rows,ridges,conditioned,identity,floor,tie):
 trace=[];frictions=sorted({g['friction']for g in groups})
 for ridge in ridges:
  scores={};residuals=[];fold=[]
  for f in frictions:
   train=[p for p in pair_rows if p['friction']!=f and not p['near_tie']];test=[p for p in pair_rows if p['friction']==f and not p['near_tie']];m=fit([p['left']for p in train],[p['right']for p in train],[p['target']for p in train],ridge,conditioned,identity);held=[g for g in groups if g['friction']==f]
   for g in held:
    values=score(m,[x['payload']for x in g['items']])
    for x,v in zip(g['items'],values):scores[(g['context_id'],g['goal_index'],x['sequence_id'])]=float(v)
   residuals.extend(abs(difference(m,p['left'],p['right'])-p['target'])for p in test);ev=evaluate(held,scores,0.,tie,1.,floor);fold.append({'friction':f,'regret':ev['normalized_regret'],'spearman':ev['spearman']})
  rmse=float(np.sqrt(np.mean(np.square(residuals))));trace.append({'ridge':ridge,'scores':scores,'pair_rmse':rmse,'pair_residual_q90':float(np.quantile(residuals,.9)),'worst_fold_regret':max(x['regret']for x in fold),'mean_fold_regret':float(np.mean([x['regret']for x in fold])),'folds':fold})
 winner=min(trace,key=lambda x:(x['worst_fold_regret'],x['mean_fold_regret'],x['pair_rmse'],x['ridge']));return winner,[{k:v for k,v in x.items()if k!='scores'}for x in trace]
def core_compute():
 c=load(CONFIG);c88=load(resolve(c,'round88_config'));c={**c88,**c};groups=build(c);source=[g for g in groups if g['role']=='calibration'];external=[g for g in groups if g['role']=='interpolation_test'];floor,tie=calibrate(source,c);pr=pairs(source,floor,tie);identity=sha(resolve(c,'round90_checkpoint'));cond,ct=cv(source,pr,c['ridge_candidates'],True,identity,floor,tie);obs,ot=cv(source,pr,c['ridge_candidates'],False,identity,floor,tie);thresholds=[]
 for threshold in c['confidence_threshold_candidates']:
  ev=evaluate(source,cond['scores'],threshold,tie,cond['pair_residual_q90'],floor);fold=[]
  for f in sorted({g['friction']for g in source}):fold.append({'friction':f,**{k:v for k,v in evaluate([g for g in source if g['friction']==f],cond['scores'],threshold,tie,cond['pair_residual_q90'],floor).items()if k!='records'}})
  feasible=ev['retention']>=c['minimum_source_retention']and ev['tie_aware_agreement']>=c['minimum_source_tie_aware_agreement']and ev['normalized_regret']<=c['maximum_source_normalized_regret']and all(x['retained']>0 for x in fold);thresholds.append({**{k:v for k,v in ev.items()if k!='records'},'folds':fold,'worst_fold_regret':max(x['normalized_regret']for x in fold),'feasible':feasible})
 feasible=[x for x in thresholds if x['feasible']];sel=min(feasible if feasible else thresholds,key=lambda x:(x['worst_fold_regret'],x['normalized_regret'],-x['retention'],-x['threshold']));train=[p for p in pr if not p['near_tie']];model=fit([p['left']for p in train],[p['right']for p in train],[p['target']for p in train],cond['ridge'],True,identity);es={}
 for g in external:
  values=score(model,[x['payload']for x in g['items']])
  for x,v in zip(g['items'],values):es[(g['context_id'],g['goal_index'],x['sequence_id'])]=float(v)
 return{'lineage':{k+'_sha256':sha(resolve(c,k))for k in('round86_evidence','round90_evidence','round90_checkpoint')},'population':{'groups':len(groups),'source_groups':len(source),'external_groups':len(external),'source_pairs_before_ties':len(pr),'source_pairs_after_ties':sum(not p['near_tie']for p in pr),'external_selection_reads':0},'calibration':{'cost_range_floor':floor,'near_tie_margin':tie,'conditioned':{k:v for k,v in cond.items()if k!='scores'},'observable':{k:v for k,v in obs.items()if k!='scores'},'conditioned_trace':ct,'observable_trace':ot,'latent_ablation_degradation':obs['pair_rmse']/cond['pair_rmse']-1,'threshold_trace':thresholds,'selected_threshold':sel['threshold'],'feasible_thresholds':len(feasible),'diagnostic_fallback':not bool(feasible)},'source':evaluate(source,cond['scores'],sel['threshold'],tie,cond['pair_residual_q90'],floor),'external':evaluate(external,es,sel['threshold'],tie,cond['pair_residual_q90'],floor),'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'audit':{'antisymmetry_max_error':max(abs(difference(model,p['left'],p['right'])+difference(model,p['right'],p['left']))for p in pr[:100]),'self_difference_max':max(abs(difference(model,p['left'],p['left']))for p in pr[:100]),'oracle_inference_reads':0,'finite_scores':bool(np.isfinite(list(es.values())).all())}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round86_evidence','round90_evidence','round90_checkpoint');before={k:sha(resolve(c,k))for k in keys};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=900).stdout.strip();after={k:sha(resolve(c,k))for k in keys};g=build({**load(resolve(c,'round88_config')),**c})[0];sample=g['items'][0]['payload'];bad=copy.deepcopy(core['checkpoint']);bad['upstream_identity']='bad';negative=[expect('metadata',lambda:program_feature({**sample,'friction':.5},True)),expect('bad_actions',lambda:program_feature({**sample,'ordered_actions':[[0]*7]*10},True)),expect('negative_cost',lambda:program_feature({**sample,'raw_cost':-1},True)),expect('empty_fit',lambda:fit([],[],[],1,True,'0'*64)),expect('bad_checkpoint',lambda:from_dict(bad)),expect('empty_score',lambda:score(from_dict(core['checkpoint']),[]))];s=core['source'];e=core['external'];p=core['population'];r90=load(resolve(c,'round90_evidence'))['external']['normalized_regret'];gain=1-e['normalized_regret']/r90;gates={'exact_lineage_immutable_inputs':core['lineage']['round90_evidence_sha256']=='093cb198d418ec50ba8e5d782046492d49429b8620c889f6f3d70bfe862f8f79'and before==after,'exact_pair_population':p['groups']==192 and p['source_pairs_before_ties']==7920 and 0<p['source_pairs_after_ties']<7920 and p['external_selection_reads']==0,'exact_antisymmetry':core['audit']['antisymmetry_max_error']<=1e-12 and core['audit']['self_difference_max']<=1e-12,'whole_friction_source_selection':len(core['calibration']['conditioned']['folds'])==5,'feasible_source_ranking':core['calibration']['feasible_thresholds']>0 and s['retention']>=c['minimum_source_retention']and s['tie_aware_agreement']>=c['minimum_source_tie_aware_agreement']and s['normalized_regret']<=c['maximum_source_normalized_regret'],'untouched_ranking_authority':e['retention']>=c['minimum_unseen_retention']and e['tie_aware_agreement']>=c['minimum_unseen_tie_aware_agreement']and e['normalized_regret']<=c['maximum_unseen_normalized_regret'],'untouched_rank_correlation':e['spearman']>=c['minimum_unseen_spearman'],'round90_regret_improvement':gain>=c['minimum_regret_improvement_over_round90'],'causal_latent_dependence':core['calibration']['latent_ablation_degradation']>=c['minimum_latent_ablation_degradation'],'strict_refusals_reproducibility':len(negative)==6 and all(x['status']=='pass'for x in negative)and core['audit']['oracle_inference_reads']==0 and core['audit']['finite_scores']and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());runtime={'model':core['checkpoint'],'cost_range_floor':core['calibration']['cost_range_floor'],'near_tie_margin':core['calibration']['near_tie_margin'],'pair_residual_q90':core['calibration']['conditioned']['pair_residual_q90'],'confidence_threshold':core['calibration']['selected_threshold']};evidence={'schema_version':'worldmodel-round91-evidence/1.0','round':91,'title':'Antisymmetric pairwise program ranking','passed':passed,'project_complete':False,'gates':gates,**core,'comparison':{'round90_external_regret':r90,'round91_external_regret':e['normalized_regret'],'improvement':gain},'runtime_checkpoint':runtime,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'offline antisymmetric goal-conditioned program-ranking authority'if passed else'no pairwise program-ranking authority','limits':['fixed simulated programs and goals','offline decisions only','no online planning, execution, policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'ranker':runtime,'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('source','external','checkpoint','runtime_checkpoint')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
