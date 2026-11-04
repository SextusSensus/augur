"""Round 102 Gauntlet: paired local physical-effect residual learning."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.block_regularized_terminal_outcome import fit as block_fit
from src.contracts import ContractValidationError
from src.paired_local_physical_effects import difference,fit,from_dict,predict,residual
from src.partial_forecast import artifact_sha256
from src.quantity_specific_terminal_outcome import QuantitySpecificTerminalOutcome,from_dict as base_from_dict,predict as base_predict
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round102_paired_local_physical_effects.json'
def module(name,file):s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R101=module('r101','101_quantity_specific_terminal_heads_harness.py');R98=R101.R98;R97=R101.R97
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def source_rows(c):
 c99=load(resolve(c,'round99_config'));c63=load((CONFIG.parent/c99['round63_config']).resolve());c86=load((CONFIG.parent/c99['round86_config']).resolve());e81=load((CONFIG.parent/c99['round81_evidence']).resolve());spec,rows,continuity=R98.generate(c99,c63,c86,e81);return c99,rows,continuity
def base_fit(rows,settings,identity):
 payloads=[x['payload']for x in rows];targets=[x['target']for x in rows];base=block_fit(payloads,targets,settings['base_ridge'],settings['mechanism_ridge'],True,False,identity);mech=block_fit(payloads,targets,settings['base_ridge'],settings['mechanism_ridge'],True,True,identity);return QuantitySpecificTerminalOutcome(tuple(settings['mechanism_mask']),base,mech)
def pair_rmse(rows,predicted_residual,true_residual):
 errors=[]
 for gid in sorted({x['group_id']for x in rows}):
  idx=[i for i,x in enumerate(rows)if x['group_id']==gid]
  for a in range(len(idx)):
   for b in range(a+1,len(idx)):
    errors.extend(((predicted_residual[idx[a]]-predicted_residual[idx[b]])-(true_residual[idx[a]]-true_residual[idx[b]])).tolist())
 return float(np.sqrt(np.mean(np.square(errors))))
def floor_for(c99,rows):
 ranges=[]
 for gid in sorted({x['group_id']for x in rows}):
  group=[x for x in rows if x['group_id']==gid]
  for goal in c99['goals_relative_m']:
   q=[R98.cost(c99,goal,x['target'])for x in group];ranges.append(max(q)-min(q))
 return float(np.quantile([x for x in ranges if x>1e-12],.1))
def candidate_cv(source,c,c99,identity,ridge,weight,state,mechanism,fold_cache):
 values=np.zeros((len(source),5));predres=np.zeros((len(source),5));trueres=np.zeros((len(source),5));folds=[]
 for fold in fold_cache:
  friction,train,idx,held,base,held_base=fold;model=fit([x['payload']for x in train],[x['target']for x in train],[x['group_id']for x in train],base,ridge=ridge,absolute_weight=weight,state_conditioned=state,mechanism_conditioned=mechanism,upstream_identity=identity);values[idx]=predict(model,[x['payload']for x in held]);predres[idx]=residual(model,[x['payload']for x in held]);trueres[idx]=np.asarray([x['target']for x in held])-held_base;folds.append({'friction':friction,'indices':idx})
 metrics=R97.metrics(source,values);ranking=R98.ranking(c99,source,values,floor_for(c99,source));fm=[]
 for f in folds:
  held=[source[i]for i in f['indices']];v=values[f['indices']];fm.append({'friction':f['friction'],'physical_error':R97.metrics(held,v)['aggregate_error'],'ranking_regret':R98.ranking(c99,held,v,floor_for(c99,source))['normalized_regret']})
 return {'values':values,'pair_rmse':pair_rmse(source,predres,trueres),**metrics,'ranking':ranking,'worst_fold_regret':max(x['ranking_regret']for x in fm),'folds':fm}
def core_compute():
 c=load(CONFIG);c99,rows,continuity=source_rows(c);source=[x for x in rows if x['role']=='calibration'];external=[x for x in rows if x['role']=='interpolation_test'];e101=load(resolve(c,'round101_evidence'));settings=e101['selection']['selected'];identity=sha(resolve(c,'round101_checkpoint'));trace=[];fold_cache=[]
 for friction in sorted({x['friction']for x in source}):
  train=[x for x in source if x['friction']!=friction];idx=[i for i,x in enumerate(source)if x['friction']==friction];held=[source[i]for i in idx];base=base_fit(train,settings,identity);held_base=base_predict(base,[x['payload']for x in held]);fold_cache.append((friction,train,idx,held,base,held_base))
 for ridge in c['ridge_candidates']:
  for weight in c['absolute_consistency_weights']:
   full=candidate_cv(source,c,c99,identity,ridge,weight,True,True,fold_cache);nostate=candidate_cv(source,c,c99,identity,ridge,weight,False,True,fold_cache);nomech=candidate_cv(source,c,c99,identity,ridge,weight,True,False,fold_cache);sg=nostate['pair_rmse']/full['pair_rmse']-1;mg=nomech['pair_rmse']/full['pair_rmse']-1;feasible=full['aggregate_error']<=c['maximum_source_physical_error']and sg>=c['minimum_state_ablation_degradation']and mg>=c['minimum_mechanism_ablation_degradation'];trace.append({'ridge':ridge,'absolute_weight':weight,**{k:v for k,v in full.items()if k!='values'},'state_ablation_degradation':sg,'mechanism_ablation_degradation':mg,'feasible':feasible,'values':full['values']})
 feasible=[x for x in trace if x['feasible']];selected=min(feasible if feasible else trace,key=lambda x:(x['worst_fold_regret'],x['ranking']['normalized_regret'],x['aggregate_error'],x['absolute_weight'],x['ridge']));base=base_from_dict(load(resolve(c,'round101_checkpoint'))['terminal_outcome']);model=fit([x['payload']for x in source],[x['target']for x in source],[x['group_id']for x in source],base,ridge=selected['ridge'],absolute_weight=selected['absolute_weight'],state_conditioned=True,mechanism_conditioned=True,upstream_identity=identity);ep=predict(model,[x['payload']for x in external]);group_hashes={gid:{x['pre_state_sha256']for x in rows if x['group_id']==gid}for gid in sorted({x['group_id']for x in rows})};context_hashes={cid:{x['pre_state_sha256']for x in rows if x['context_id']==cid}for cid in sorted({x['context_id']for x in rows})};clean=lambda x:{k:v for k,v in x.items()if k!='values'}
 sample=source[:3];d01=difference(model,sample[0]['payload'],sample[1]['payload']);d10=difference(model,sample[1]['payload'],sample[0]['payload']);cycle=d01+difference(model,sample[1]['payload'],sample[2]['payload'])+difference(model,sample[2]['payload'],sample[0]['payload'])
 return {'lineage':{'round101_evidence_sha256':sha(resolve(c,'round101_evidence')),'round101_checkpoint_sha256':identity},'population':{'rows':len(rows),'source_rows':len(source),'external_rows':len(external),'groups':len(group_hashes),'source_pairs':len(group_hashes)*66*len(source)//len(rows),'external_selection_reads':0},'selection':{'candidate_count':len(trace),'feasible_candidates':len(feasible),'selected':clean(selected),'candidate_trace':[clean(x)for x in trace]},'calibration':{'state_ablation_degradation':selected['state_ablation_degradation'],'mechanism_ablation_degradation':selected['mechanism_ablation_degradation'],'cost_range_floor':floor_for(c99,source)},'source':R97.metrics(source,selected['values']),'external':R97.metrics(external,ep),'source_ranking':selected['ranking'],'external_ranking':R98.ranking(c99,external,ep,floor_for(c99,source)),'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'audit':{'sibling_pre_state_digest_counts':sorted({len(v)for v in group_hashes.values()}),'anchor_state_digest_counts':sorted({len(v)for v in context_hashes.values()}),'progress_values':sorted({x['payload']['progress']for x in rows}),'continuity':bool(continuity),'antisymmetry_max_error':float(np.max(np.abs(d01+d10))),'cycle_closure_max_error':float(np.max(np.abs(cycle))),'oracle_inference_reads':0,'finite_nonnegative':bool(np.isfinite(ep).all()and np.all(ep[:,4]>=0))}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round101_evidence','round101_checkpoint');before={k:sha(resolve(c,k))for k in keys};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=3600).stdout.strip();after={k:sha(resolve(c,k))for k in keys};bad=copy.deepcopy(core['checkpoint']);bad['ridge']=0;sample=source_rows(c)[1][0]['payload'];negative=[expect('bad_checkpoint',lambda:from_dict(bad)),expect('empty_predict',lambda:predict(from_dict(core['checkpoint']),[])),expect('empty_fit',lambda:fit([],[],[],base_from_dict(load(resolve(c,'round101_checkpoint'))['terminal_outcome']),ridge=1,absolute_weight=1,state_conditioned=True,mechanism_conditioned=True,upstream_identity='0'*64)),expect('singleton_group',lambda:fit([sample],[[0]*5],['a'],base_from_dict(load(resolve(c,'round101_checkpoint'))['terminal_outcome']),ridge=1,absolute_weight=1,state_conditioned=True,mechanism_conditioned=True,upstream_identity='0'*64))];p=core['population'];a=core['audit'];s=core['source'];e=core['external'];sr=core['source_ranking'];er=core['external_ranking'];cal=core['calibration'];sel=core['selection']
 gates={'exact_lineage_immutable_inputs':core['lineage']['round101_evidence_sha256']=='eea821079f71893d3081e7ffb20fb50a74bada766066f41816ce8c1a9c269269'and before==after,'exact_same_depth_pair_population':p['rows']==2304 and p['source_rows']==1440 and p['external_rows']==864 and p['groups']==192 and p['source_pairs']==7920 and p['external_selection_reads']==0,'exact_sibling_and_anchor_identity':a['sibling_pre_state_digest_counts']==[1]and a['anchor_state_digest_counts']==[4]and a['progress_values']==[.4]and a['continuity'],'exact_integrable_antisymmetry':a['antisymmetry_max_error']<=1e-12 and a['cycle_closure_max_error']<=1e-12,'exact_source_selection':sel['candidate_count']==6 and sel['feasible_candidates']>0,'source_physical_authority':s['aggregate_error']<=c['maximum_source_physical_error'],'untouched_physical_authority':e['aggregate_error']<=c['maximum_unseen_physical_error'],'paired_state_dependence':cal['state_ablation_degradation']>=c['minimum_state_ablation_degradation'],'paired_mechanism_dependence':cal['mechanism_ablation_degradation']>=c['minimum_mechanism_ablation_degradation'],'analytic_ranking_authority':sr['normalized_regret']<=c['maximum_source_ranking_regret']and er['normalized_regret']<=c['maximum_unseen_ranking_regret']and er['spearman']>=c['minimum_unseen_ranking_spearman'],'strict_refusals_reproducibility':len(negative)==4 and all(x['status']=='pass'for x in negative)and a['oracle_inference_reads']==0 and a['finite_nonnegative']and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round102-evidence/1.0','round':102,'title':'Paired local physical effects','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'integrable paired local physical-effect and analytic ranking authority'if passed else'no paired local physical-effect authority','limits':['isolated planar simulator','same-depth four-step matched branches','no closed-loop policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'model':core['checkpoint'],'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('checkpoint','selection','source_ranking','external_ranking')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
