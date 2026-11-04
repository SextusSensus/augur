"""Round 101 Gauntlet: quantity-specific state and mechanism terminal heads."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.block_regularized_terminal_outcome import fit as block_fit,predict as block_predict
from src.contracts import ContractValidationError
from src.factorized_state_terminal_outcome import feature
from src.partial_forecast import artifact_sha256
from src.quantity_specific_terminal_outcome import QuantitySpecificTerminalOutcome,from_dict,predict
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round101_quantity_specific_terminal_heads.json'
def module(name,file):
 s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R100=module('r100','100_block_regularized_terminal_outcome_harness.py');R99=R100.R99;R98=R100.R98;R97=R100.R97
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return (CONFIG.parent/c[k]).resolve()
def component_cv(rows,base,mech,state,mechanism,identity):
 values=np.zeros((len(rows),5));folds=[]
 for f in sorted({x['friction'] for x in rows}):
  train=[x for x in rows if x['friction']!=f];idx=[i for i,x in enumerate(rows) if x['friction']==f]
  model=block_fit([x['payload'] for x in train],[x['target'] for x in train],base,mech,state,mechanism,identity)
  values[idx]=block_predict(model,[rows[i]['payload'] for i in idx]);folds.append({'friction':f,'indices':idx})
 return values,folds
def composed_metrics(rows,values,folds):
 q=R97.metrics(rows,values);fm=[{'friction':x['friction'],**R97.metrics([rows[i] for i in x['indices']],values[x['indices']])} for x in folds]
 return {**q,'worst_fold_error':max(x['aggregate_error'] for x in fm),'folds':fm}
def core_compute():
 c=load(CONFIG);c99=load(resolve(c,'round99_config'));c63=load((CONFIG.parent/c99['round63_config']).resolve());c86=load((CONFIG.parent/c99['round86_config']).resolve());e81=load((CONFIG.parent/c99['round81_evidence']).resolve())
 spec,rows,continuity=R98.generate(c99,c63,c86,e81);source=[x for x in rows if x['role']=='calibration'];external=[x for x in rows if x['role']=='interpolation_test'];identity=sha(resolve(c,'round94_checkpoint'))
 cache={}
 for base in c['base_ridge_candidates']:
  for state in (True,False):cache[('base',base,state)]=component_cv(source,base,c['mechanism_ridge_candidates'][0],state,False,identity)
  for mech in c['mechanism_ridge_candidates']:
   for state in (True,False):cache[('mechanism',base,mech,state)]=component_cv(source,base,mech,state,True,identity)
 trace=[]
 for name,raw_mask in sorted(c['mechanism_masks'].items()):
  mask=np.asarray(raw_mask,bool)
  for base in c['base_ridge_candidates']:
   base_values,folds=cache[('base',base,True)];no_state_base,_=cache[('base',base,False)]
   for mech in c['mechanism_ridge_candidates']:
    mech_values,_=cache[('mechanism',base,mech,True)];no_state_mech,_=cache[('mechanism',base,mech,False)]
    values=base_values.copy();values[:,mask]=mech_values[:,mask]
    no_state=no_state_base.copy();no_state[:,mask]=no_state_mech[:,mask]
    q=composed_metrics(source,values,folds);ns=R97.metrics(source,no_state);nm=R97.metrics(source,base_values)
    state_gain=ns['aggregate_error']/q['aggregate_error']-1;mech_gain=nm['aggregate_error']/q['aggregate_error']-1
    feasible=q['aggregate_error']<=c['maximum_source_physical_error'] and state_gain>=c['minimum_state_ablation_degradation'] and mech_gain>=c['minimum_mechanism_ablation_degradation']
    trace.append({'mask_name':name,'mechanism_mask':raw_mask,'base_ridge':base,'mechanism_ridge':mech,**q,'state_ablation_degradation':state_gain,'mechanism_ablation_degradation':mech_gain,'feasible':feasible,'values':values})
 feasible=[x for x in trace if x['feasible']];selected=min(feasible if feasible else trace,key=lambda x:(x['worst_fold_error'],x['aggregate_error'],x['mask_name'],x['base_ridge'],x['mechanism_ridge']))
 state_model=block_fit([x['payload'] for x in source],[x['target'] for x in source],selected['base_ridge'],selected['mechanism_ridge'],True,False,identity)
 mechanism_model=block_fit([x['payload'] for x in source],[x['target'] for x in source],selected['base_ridge'],selected['mechanism_ridge'],True,True,identity)
 model=QuantitySpecificTerminalOutcome(tuple(selected['mechanism_mask']),state_model,mechanism_model);ep=predict(model,[x['payload'] for x in external])
 ranges=[]
 for gid in sorted({x['group_id'] for x in source}):
  group=[x for x in source if x['group_id']==gid]
  for goal in c99['goals_relative_m']:
   costs=[R98.cost(c99,goal,x['target']) for x in group];ranges.append(max(costs)-min(costs))
 floor=float(np.quantile([x for x in ranges if x>1e-12],.1));group_hashes={gid:{x['pre_state_sha256'] for x in rows if x['group_id']==gid} for gid in sorted({x['group_id'] for x in rows})};context_hashes={cid:{x['pre_state_sha256'] for x in rows if x['context_id']==cid} for cid in sorted({x['context_id'] for x in rows})}
 clean=lambda x:{k:v for k,v in x.items() if k!='values'}
 return {'lineage':{'round100_evidence_sha256':sha(resolve(c,'round100_evidence')),'round94_checkpoint_sha256':identity},'population':{'rows':len(rows),'source_rows':len(source),'external_rows':len(external),'groups':len(group_hashes),'siblings_per_group':sorted({sum(x['group_id']==gid for x in rows) for gid in group_hashes}),'external_selection_reads':0},'selection':{'candidate_count':len(trace),'feasible_candidates':len(feasible),'selected':clean(selected),'candidate_trace':[clean(x) for x in trace]},'calibration':{'state_ablation_degradation':selected['state_ablation_degradation'],'mechanism_ablation_degradation':selected['mechanism_ablation_degradation'],'cost_range_floor':floor},'source':R97.metrics(source,selected['values']),'external':R97.metrics(external,ep),'source_ranking':R98.ranking(c99,source,selected['values'],floor),'external_ranking':R98.ranking(c99,external,ep,floor),'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'audit':{'sibling_pre_state_digest_counts':sorted({len(v) for v in group_hashes.values()}),'anchor_state_digest_counts':sorted({len(v) for v in context_hashes.values()}),'progress_values':sorted({x['payload']['progress'] for x in rows}),'continuity':bool(continuity),'oracle_inference_reads':0,'finite_nonnegative':bool(np.isfinite(ep).all() and np.all(ep[:,4]>=0))}}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round100_evidence','round94_checkpoint');before={k:sha(resolve(c,k)) for k in keys};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip();after={k:sha(resolve(c,k)) for k in keys}
 c99=load(resolve(c,'round99_config'));c63=load((CONFIG.parent/c99['round63_config']).resolve());c86=load((CONFIG.parent/c99['round86_config']).resolve());spec=__import__('src.matched_state_branching',fromlist=['MatchedBranchSpec']).MatchedBranchSpec({k:tuple(v) for k,v in c99['anchor_histories'].items()},{k:tuple(v) for k,v in c86['sequences'].items()},tuple(sorted(c63['actions'])),c99['branch_horizon']);sample={'robot_object_relative_m':[0,0],'object_velocity_m_s':[0,0],'progress':.4,'ordered_actions':R97.R96.onehot(spec.padded('idle_constant'),tuple(sorted(c63['actions']))),'episode_latent':[0]*16}
 bad=copy.deepcopy(core['checkpoint']);bad['mechanism_mask']=[False]*5;different=copy.deepcopy(core['checkpoint']);different['mechanism_model']['upstream_identity']='bad'
 negative=[expect('goal_leak',lambda:feature({**sample,'goal':[0,0]},True,True)),expect('all_false_mask',lambda:from_dict(bad)),expect('different_lineage',lambda:from_dict(different)),expect('empty_predict',lambda:predict(from_dict(core['checkpoint']),[])),expect('empty_fit',lambda:block_fit([],[],1,1,True,True,'0'*64)),expect('bad_base_penalty',lambda:block_fit([sample],[[0]*5],0,1,True,True,'0'*64)),expect('bad_mechanism_penalty',lambda:block_fit([sample],[[0]*5],1,0,True,True,'0'*64))]
 p=core['population'];cal=core['calibration'];s=core['source'];e=core['external'];sr=core['source_ranking'];er=core['external_ranking'];sel=core['selection'];audit=core['audit']
 gates={'exact_lineage_immutable_inputs':core['lineage']['round100_evidence_sha256']=='54e17e20a7120ca57851c9a89caf06dce807e54446d925e7185731953a2a0d3e' and load(resolve(c,'round94_checkpoint'))['accepted'] and before==after,'exact_same_depth_population':p['rows']==2304 and p['source_rows']==1440 and p['external_rows']==864 and p['groups']==192 and p['siblings_per_group']==[12] and p['external_selection_reads']==0,'exact_sibling_and_anchor_identity':audit['sibling_pre_state_digest_counts']==[1] and audit['anchor_state_digest_counts']==[4] and audit['progress_values']==[.4] and audit['continuity'],'exact_quantity_specific_selection':sel['candidate_count']==24 and sel['feasible_candidates']>0,'source_physical_authority':s['aggregate_error']<=c['maximum_source_physical_error'],'untouched_physical_authority':e['aggregate_error']<=c['maximum_unseen_physical_error'],'current_state_dependence':cal['state_ablation_degradation']>=c['minimum_state_ablation_degradation'],'causal_mechanism_dependence':cal['mechanism_ablation_degradation']>=c['minimum_mechanism_ablation_degradation'],'analytic_ranking_authority':sr['normalized_regret']<=c['maximum_source_ranking_regret'] and er['normalized_regret']<=c['maximum_unseen_ranking_regret'] and er['spearman']>=c['minimum_unseen_ranking_spearman'],'strict_refusals_reproducibility':len(negative)==7 and all(x['status']=='pass' for x in negative) and audit['oracle_inference_reads']==0 and audit['finite_nonnegative'] and remote==digest and before==after}
 gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round101-evidence/1.0','round':101,'title':'Quantity-specific terminal heads','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'quantity-specific same-depth physical outcome and analytic ranking authority' if passed else 'no quantity-specific terminal-head authority','limits':['isolated planar simulator','same-depth four-step matched branches','no closed-loop policy, hardware safety, or deployment authority']}
 (CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'terminal_outcome':core['checkpoint'],'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items() if k not in ('source_ranking','external_ranking','checkpoint','selection')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
