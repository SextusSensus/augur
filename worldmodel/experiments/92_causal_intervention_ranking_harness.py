"""Round 92 Gauntlet: causal dynamics-intervention program ranking."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,re,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.causal_intervention_ranker import difference,fit,from_dict,program_feature,score
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round92_causal_intervention_ranking.json'
def module(name,file):
 s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R91=module('r91','91_antisymmetric_pairwise_ranking_harness.py')
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def merged(c):
 c91=load(resolve(c,'round91_config'));c88=load((CONFIG.parent/c91['round88_config']).resolve());return{**c88,**c91,**c}
def build(c):
 groups=R91.build(merged(c))
 for g in groups:
  for x in g['items']:
   p=x['payload'];x['payload']={'ordered_actions':p['ordered_actions'],'goal_relative_m':p['goal_relative_m'],'episode_latent':p['episode_latent']}
 return groups
def pairs(groups,floor,tie):return R91.pairs(groups,floor,tie)
def evaluate(groups,scores,threshold,tie,residual,floor):return R91.evaluate(groups,scores,threshold,tie,residual,floor)
def score_groups(model,groups):
 out={}
 for g in groups:
  values=score(model,[x['payload']for x in g['items']])
  for x,v in zip(g['items'],values):out[(g['context_id'],g['goal_index'],x['sequence_id'])]=float(v)
 return out
def cv(groups,pair_rows,ridges,conditioned,identity,floor,tie):
 trace=[];frictions=sorted({g['friction']for g in groups})
 for ridge in ridges:
  scores={};residuals=[];folds=[]
  for f in frictions:
   train=[p for p in pair_rows if p['friction']!=f and not p['near_tie']];test=[p for p in pair_rows if p['friction']==f and not p['near_tie']];held=[g for g in groups if g['friction']==f];m=fit([p['left']for p in train],[p['right']for p in train],[p['target']for p in train],ridge,conditioned,identity);scores.update(score_groups(m,held));residuals.extend(abs(difference(m,p['left'],p['right'])-p['target'])for p in test);ev=evaluate(held,scores,0.,tie,1.,floor);folds.append({'friction':f,'regret':ev['normalized_regret'],'spearman':ev['spearman']})
  rmse=float(np.sqrt(np.mean(np.square(residuals))));trace.append({'ridge':ridge,'scores':scores,'pair_rmse':rmse,'pair_residual_q90':float(np.quantile(residuals,.9)),'worst_fold_regret':max(x['regret']for x in folds),'mean_fold_regret':float(np.mean([x['regret']for x in folds])),'folds':folds})
 winner=min(trace,key=lambda x:(x['worst_fold_regret'],x['mean_fold_regret'],x['pair_rmse'],x['ridge']));return winner,[{k:v for k,v in x.items()if k!='scores'}for x in trace]
def optimum_variation(groups):
 sets={}
 for g in groups:
  geometry=re.sub(r'-f[^-]+','',g['context_id']);sets.setdefault((geometry,g['goal_index']),[]).append(min(g['items'],key=lambda x:(x['oracle_cost'],x['sequence_id']))['sequence_id'])
 varied=sum(len(set(v))>1 for v in sets.values());return{'matched_sets':len(sets),'varied_sets':varied,'fraction':varied/len(sets)}
def observable_invariance(groups):
 seen={};error=0.
 for g in groups:
  for x in g['items']:
   key=(g['goal_index'],x['sequence_id']);v=program_feature(x['payload'],False)
   if key in seen:error=max(error,float(np.max(np.abs(v-seen[key]))))
   else:seen[key]=v
 return error
def core_compute():
 c=load(CONFIG);groups=build(c);source=[g for g in groups if g['role']=='calibration'];external=[g for g in groups if g['role']=='interpolation_test'];r91=load(resolve(c,'round91_evidence'));floor=r91['calibration']['cost_range_floor'];tie=r91['calibration']['near_tie_margin'];pr=pairs(source,floor,tie);identity=sha(resolve(c,'round90_checkpoint'));cond,ct=cv(source,pr,c['ridge_candidates'],True,identity,floor,tie);obs,ot=cv(source,pr,c['ridge_candidates'],False,identity,floor,tie);thresholds=[]
 for threshold in c['confidence_threshold_candidates']:
  ev=evaluate(source,cond['scores'],threshold,tie,cond['pair_residual_q90'],floor);fold=[]
  for f in sorted({g['friction']for g in source}):fold.append({'friction':f,**{k:v for k,v in evaluate([g for g in source if g['friction']==f],cond['scores'],threshold,tie,cond['pair_residual_q90'],floor).items()if k!='records'}})
  feasible=ev['retention']>=c['minimum_source_retention']and ev['tie_aware_agreement']>=c['minimum_source_tie_aware_agreement']and ev['normalized_regret']<=c['maximum_source_normalized_regret']and all(x['retained']>0 for x in fold);thresholds.append({**{k:v for k,v in ev.items()if k!='records'},'folds':fold,'worst_fold_regret':max(x['normalized_regret']for x in fold),'feasible':feasible})
 feasible=[x for x in thresholds if x['feasible']];sel=min(feasible if feasible else thresholds,key=lambda x:(x['worst_fold_regret'],x['normalized_regret'],-x['retention'],-x['threshold']));train=[p for p in pr if not p['near_tie']];cm=fit([p['left']for p in train],[p['right']for p in train],[p['target']for p in train],cond['ridge'],True,identity);om=fit([p['left']for p in train],[p['right']for p in train],[p['target']for p in train],obs['ridge'],False,identity);cs=score_groups(cm,external);os=score_groups(om,external)
 return{'lineage':{'round91_evidence_sha256':sha(resolve(c,'round91_evidence')),'round90_checkpoint_sha256':identity},'population':{'groups':len(groups),'source_groups':len(source),'external_groups':len(external),'source_pairs_before_ties':len(pr),'source_pairs_after_ties':sum(not p['near_tie']for p in pr),'external_selection_reads':0,'source_optimum_variation':optimum_variation(source),'external_optimum_variation':optimum_variation(external)},'calibration':{'cost_range_floor':floor,'near_tie_margin':tie,'conditioned':{k:v for k,v in cond.items()if k!='scores'},'observable':{k:v for k,v in obs.items()if k!='scores'},'conditioned_trace':ct,'observable_trace':ot,'pair_error_ablation_degradation':obs['pair_rmse']/cond['pair_rmse']-1,'threshold_trace':thresholds,'selected_threshold':sel['threshold'],'feasible_thresholds':len(feasible)},'source':evaluate(source,cond['scores'],sel['threshold'],tie,cond['pair_residual_q90'],floor),'source_observable':evaluate(source,obs['scores'],sel['threshold'],tie,obs['pair_residual_q90'],floor),'external':evaluate(external,cs,sel['threshold'],tie,cond['pair_residual_q90'],floor),'external_observable':evaluate(external,os,sel['threshold'],tie,obs['pair_residual_q90'],floor),'checkpoint':cm.to_dict(),'checkpoint_sha256':artifact_sha256(cm.to_dict()),'audit':{'observable_intervention_max_error':observable_invariance(groups),'antisymmetry_max_error':max(abs(difference(cm,p['left'],p['right'])+difference(cm,p['right'],p['left']))for p in pr[:100]),'self_difference_max':max(abs(difference(cm,p['left'],p['left']))for p in pr[:100]),'oracle_inference_reads':0,'finite_scores':bool(np.isfinite(list(cs.values())+list(os.values())).all())}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);paths=('round91_evidence','round90_checkpoint');before={k:sha(resolve(c,k))for k in paths};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=900).stdout.strip();after={k:sha(resolve(c,k))for k in paths};sample=build(c)[0]['items'][0]['payload'];bad=copy.deepcopy(core['checkpoint']);bad['upstream_identity']='bad';negative=[expect('extra',lambda:program_feature({**sample,'friction':.5},True)),expect('bad_actions',lambda:program_feature({**sample,'ordered_actions':[[0]*7]*10},True)),expect('bad_latent',lambda:program_feature({**sample,'episode_latent':[0]*15},True)),expect('empty_fit',lambda:fit([],[],[],1,True,'0'*64)),expect('bad_checkpoint',lambda:from_dict(bad)),expect('empty_score',lambda:score(from_dict(core['checkpoint']),[]))];s=core['source'];so=core['source_observable'];e=core['external'];eo=core['external_observable'];p=core['population'];source_gain=so['normalized_regret']/max(s['normalized_regret'],1e-12)-1;external_gain=eo['normalized_regret']/max(e['normalized_regret'],1e-12)-1;gates={'exact_lineage_immutable_inputs':core['lineage']['round91_evidence_sha256']=='81d73bb4f8d09efed79292bd4a1d0f02c091a6a2a6a6f97efde790f2ecb8e41c'and before==after,'exact_population_isolation':p['groups']==192 and p['source_pairs_before_ties']==7920 and 0<p['source_pairs_after_ties']<7920 and p['external_selection_reads']==0,'matched_mechanism_interventions':p['source_optimum_variation']['fraction']>=c['minimum_source_optimum_variation']and p['external_optimum_variation']['fraction']>=c['minimum_unseen_optimum_variation'],'observable_intervention_invariance':core['audit']['observable_intervention_max_error']<=1e-12,'exact_antisymmetry':core['audit']['antisymmetry_max_error']<=1e-12 and core['audit']['self_difference_max']<=1e-12,'whole_friction_source_selection':len(core['calibration']['conditioned']['folds'])==5,'feasible_source_ranking':core['calibration']['feasible_thresholds']>0 and s['retention']>=c['minimum_source_retention']and s['tie_aware_agreement']>=c['minimum_source_tie_aware_agreement']and s['normalized_regret']<=c['maximum_source_normalized_regret'],'untouched_ranking_authority':e['retention']>=c['minimum_unseen_retention']and e['tie_aware_agreement']>=c['minimum_unseen_tie_aware_agreement']and e['normalized_regret']<=c['maximum_unseen_normalized_regret']and e['spearman']>=c['minimum_unseen_spearman'],'causal_pair_error_dependence':core['calibration']['pair_error_ablation_degradation']>=c['minimum_pair_error_ablation_degradation'],'causal_decision_dependence':source_gain>=c['minimum_source_regret_ablation_degradation']and external_gain>=c['minimum_unseen_regret_ablation_degradation'],'strict_refusals_reproducibility':len(negative)==6 and all(x['status']=='pass'for x in negative)and core['audit']['oracle_inference_reads']==0 and core['audit']['finite_scores']and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());runtime={'model':core['checkpoint'],'cost_range_floor':core['calibration']['cost_range_floor'],'near_tie_margin':core['calibration']['near_tie_margin'],'pair_residual_q90':core['calibration']['conditioned']['pair_residual_q90'],'confidence_threshold':core['calibration']['selected_threshold']};evidence={'schema_version':'worldmodel-round92-evidence/1.0','round':92,'title':'Causal intervention ranking','passed':passed,'project_complete':False,'gates':gates,**core,'comparison':{'source_regret_ablation_degradation':source_gain,'external_regret_ablation_degradation':external_gain},'runtime_checkpoint':runtime,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'offline causal-latent-dependent fixed-program ranking'if passed else'no causal intervention ranking authority','limits':['fixed simulated programs and goals','offline decisions only','no online planning, execution, policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'ranker':runtime,'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('source','source_observable','external','external_observable','checkpoint','runtime_checkpoint')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
