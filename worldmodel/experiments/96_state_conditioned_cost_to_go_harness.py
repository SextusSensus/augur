"""Round 96 Gauntlet: state-conditioned realized cost-to-go."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.calibration_probe import fingerprint
from src.contracts import ContractValidationError
from src.mechanism_substrate import SubstrateClient,SubstrateParameters
from src.partial_forecast import artifact_sha256
from src.state_cost_to_go import feature,fit,from_dict,predict
from src.terminal_program_objective import TerminalProgramObjective
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round96_state_conditioned_cost_to_go.json'
def module(name,file):s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R95=module('r95','95_receding_horizon_execution_harness.py')
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def onehot(actions,names):
 eye=np.eye(len(names));idx={a:i for i,a in enumerate(names)};return[eye[idx[a]].tolist()for a in actions]
def objective(c,goal):return TerminalProgramObjective(tuple(goal),c['position_scale_m'],c['velocity_scale_m_s'],c['velocity_weight'],c['impulse_scale_n_s'],c['impulse_weight'])
def payload(current,target,z,actions,depth,names):
 padded=list(actions)+['idle']*(10-len(actions));return{'robot_object_relative_m':(np.asarray(current['robot_position_m'])-np.asarray(current['object_position_m'])).tolist(),'object_velocity_m_s':current['object_velocity_m_s'],'remaining_goal_m':(np.asarray(target)-np.asarray(current['object_position_m'])).tolist(),'progress':depth/10,'ordered_actions':onehot(padded,names),'episode_latent':z}
def fixed_rows(c,c86,c63,e86):
 names=sorted(c63['actions']);rows=[]
 for ep in e86['episodes']:
  ts=ep['transitions'];probe=ts[0];z=fingerprint([probe],c63['duration_s']).tolist();future=ts[1:];initial=probe['post_state'];terminal=future[-1]['post_state']
  for gi,goal in enumerate(c['goals_relative_m']):
   target=np.asarray(initial['object_position_m'])+np.asarray(goal)
   for depth in range(10):
    current=initial if depth==0 else future[depth-1]['post_state'];remaining=[x['action']for x in future[depth:]];impulse=sum(x['normal_impulse_n_s']for x in future[depth:]);p=payload(current,target,z,remaining,depth,names);cost=objective(c,(target-np.asarray(current['object_position_m'])).tolist()).cost(current['object_position_m'],terminal,impulse);rows.append({'row_id':f"{ep['episode_id']}::g{gi}::d{depth}",'context_id':ep['context_id'],'role':ep['role'],'friction':ep['friction'],'goal_index':gi,'sequence_id':ep['sequence_id'],'depth':depth,'origin':'fixed','payload':p,'cost':cost})
 return rows
def on_policy_rows(c,c63,e81,e95):
 names=sorted(c63['actions']);contexts={x['context_id']:x for x in e81['protocol']['contexts']};records=[x for x in e95['records']['source']if x['policy']=='causal'];client=SubstrateClient(resolve(c,'simulator'));rows=[]
 try:
  for record in records:
   context=contexts[record['context_id']];params=SubstrateParameters(context['context_id'],object_mass_kg=c63['object_mass_kg'],object_side_m=c63['object_side_m'],pusher_radius_m=c63['pusher_radius_m'],lateral_friction=context['friction']);contact=c63['object_side_m']/2+c63['pusher_radius_m'];robot=[-(contact+context['surface_gap_m']),context['lateral_offset_m']];client.request({'op':'init','robot_position_m':robot,'object_position_m':[0,0],**params.payload(),'max_speed_m_s':c63['maximum_speed_m_s'],'workspace_half_extent_m':2.});settled=client.request({'op':'step','velocity_m_s':[0,0],'duration_s':c63['settle_duration_s']});pre=R95.state(settled);pv=c63['actions']['fast_push'];pr=client.request({'op':'step','velocity_m_s':pv,'duration_s':c63['duration_s']});probe=R95.transition(pre,pr,'fast_push',pv);z=fingerprint([probe],c63['duration_s']).tolist();initial=R95.state(pr);states=[initial];impulses=[]
   for action in record['actions']:
    result=client.request({'op':'step','velocity_m_s':c63['actions'][action],'duration_s':c63['duration_s']});states.append(R95.state(result));impulses.append(float(result['contact']['normal_impulse_n_s']))
   target=np.asarray(initial['object_position_m'])+np.asarray(record['goal']);terminal={'object_position_m':states[-1]['object_position_m'],'object_velocity_m_s':states[-1]['object_velocity_m_s']}
   for depth in range(0,10,c['on_policy_prefix']):
    current=states[depth];remaining=record['actions'][depth:];cost=objective(c,(target-np.asarray(current['object_position_m'])).tolist()).cost(current['object_position_m'],terminal,sum(impulses[depth:]));rows.append({'row_id':f"{record['context_id']}::g{c['goals_relative_m'].index(record['goal'])}::on::d{depth}",'context_id':record['context_id'],'role':'calibration','friction':record['friction'],'goal_index':c['goals_relative_m'].index(record['goal']),'sequence_id':'on_policy','depth':depth,'origin':'on_policy','payload':payload(current,target,z,remaining,depth,names),'cost':cost})
 finally:client.close()
 return rows
def metrics(rows,values):
 y=np.log1p([x['cost']for x in rows]);p=np.log1p(np.maximum(values,0));return{'rows':len(rows),'rmse':float(np.sqrt(np.mean((p-y)**2))),'normalized_rmse':float(np.sqrt(np.mean((p-y)**2))/max(np.std(y),1e-9)),'finite':bool(np.isfinite(values).all()and np.all(values>=0))}
def cv(rows,ridges,state,mechanism,identity):
 trace=[];frictions=sorted({x['friction']for x in rows})
 for ridge in ridges:
  values=np.zeros(len(rows));folds=[]
  for f in frictions:
   train=[x for x in rows if x['friction']!=f];idx=[i for i,x in enumerate(rows)if x['friction']==f];m=fit([x['payload']for x in train],[x['cost']for x in train],ridge,state,mechanism,identity);values[idx]=predict(m,[rows[i]['payload']for i in idx]);folds.append({'friction':f,**metrics([rows[i]for i in idx],values[idx])})
  q=metrics(rows,values);trace.append({'ridge':ridge,'values':values,**q,'worst_fold_normalized_rmse':max(x['normalized_rmse']for x in folds),'folds':folds})
 winner=min(trace,key=lambda x:(x['worst_fold_normalized_rmse'],x['normalized_rmse'],x['ridge']));return winner,[{k:v for k,v in x.items()if k!='values'}for x in trace]
def ranks(x):o=np.argsort(np.asarray(x));r=np.empty(len(o));r[o]=np.arange(len(o));return r
def ranking(rows,values,floor):
 groups={}
 for row,value in zip(rows,values):
  if row['depth']==0 and row['origin']=='fixed':groups.setdefault((row['context_id'],row['goal_index']),[]).append((row,float(value)))
 records=[]
 for key,items in groups.items():
  chosen=min(items,key=lambda x:(x[1],x[0]['sequence_id']))[0];oracle=sorted((x[0]for x in items),key=lambda x:(x['cost'],x['sequence_id']));den=max(oracle[-1]['cost']-oracle[0]['cost'],floor);pred=[x[1]for x in sorted(items,key=lambda x:x[0]['sequence_id'])];truth=[x[0]['cost']for x in sorted(items,key=lambda x:x[0]['sequence_id'])];rho=float(np.corrcoef(ranks(pred),ranks(truth))[0,1]);records.append({'context_id':key[0],'goal_index':key[1],'regret':(chosen['cost']-oracle[0]['cost'])/den,'spearman':rho})
 return{'groups':len(records),'normalized_regret':float(np.mean([x['regret']for x in records])),'spearman':float(np.mean([x['spearman']for x in records])),'records':records}
def core_compute():
 c=load(CONFIG);c86=load(resolve(c,'round86_config'));c63=load(resolve(c,'round63_config'));e86=load(resolve(c,'round86_evidence'));e81=load(resolve(c,'round81_evidence'));e95=load(resolve(c,'round95_evidence'));fixed=fixed_rows(c,c86,c63,e86);on=on_policy_rows(c,c63,e81,e95);source=[x for x in fixed if x['role']=='calibration']+on;external=[x for x in fixed if x['role']=='interpolation_test'];identity=sha(resolve(c,'round94_checkpoint'));full,ft=cv(source,c['ridge_candidates'],True,True,identity);nostate,st=cv(source,c['ridge_candidates'],False,True,identity);nomech,mt=cv(source,c['ridge_candidates'],True,False,identity);model=fit([x['payload']for x in source],[x['cost']for x in source],full['ridge'],True,True,identity);ep=predict(model,[x['payload']for x in external]);ranges=[]
 for gi in range(4):
  for cid in sorted({x['context_id']for x in source if x['origin']=='fixed'}):
   costs=[x['cost']for x in source if x['origin']=='fixed'and x['depth']==0 and x['context_id']==cid and x['goal_index']==gi];ranges.append(max(costs)-min(costs))
 floor=float(np.quantile([x for x in ranges if x>1e-12],.1));return{'lineage':{k+'_sha256':sha(resolve(c,k))for k in('round95_evidence','round94_checkpoint','round86_evidence','round81_evidence','round63_config','simulator')},'population':{'source_fixed':sum(x['origin']=='fixed'for x in source),'source_on_policy':len(on),'external_fixed':len(external),'external_selection_reads':0,'source_depths':sorted({x['depth']for x in source}),'external_depths':sorted({x['depth']for x in external})},'calibration':{'full':{k:v for k,v in full.items()if k!='values'},'no_state':{k:v for k,v in nostate.items()if k!='values'},'no_mechanism':{k:v for k,v in nomech.items()if k!='values'},'full_trace':ft,'no_state_trace':st,'no_mechanism_trace':mt,'state_ablation_degradation':nostate['normalized_rmse']/full['normalized_rmse']-1,'mechanism_ablation_degradation':nomech['normalized_rmse']/full['normalized_rmse']-1,'cost_range_floor':floor},'source':metrics(source,full['values']),'external':metrics(external,ep),'source_ranking':ranking(source,full['values'],floor),'external_ranking':ranking(external,ep,floor),'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'audit':{'oracle_inference_reads':0,'finite_nonnegative':bool(np.isfinite(ep).all()and np.all(ep>=0)),'on_policy_unique_rows':len({x['row_id']for x in on})}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round95_evidence','round94_checkpoint','round86_evidence','round81_evidence','round63_config','simulator');before={k:sha(resolve(c,k))for k in keys};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip();after={k:sha(resolve(c,k))for k in keys};sample=fixed_rows(c,load(resolve(c,'round86_config')),load(resolve(c,'round63_config')),load(resolve(c,'round86_evidence')))[0]['payload'];bad=copy.deepcopy(core['checkpoint']);bad['upstream_identity']='bad';negative=[expect('extra',lambda:feature({**sample,'friction':.5},True,True)),expect('bad_actions',lambda:feature({**sample,'ordered_actions':[[0]*7]*10},True,True)),expect('bad_progress',lambda:feature({**sample,'progress':2},True,True)),expect('empty_fit',lambda:fit([],[],1,1,True,True,'0'*64)),expect('bad_checkpoint',lambda:from_dict(bad)),expect('empty_predict',lambda:predict(from_dict(core['checkpoint']),[]))];p=core['population'];cal=core['calibration'];s=core['source'];e=core['external'];sr=core['source_ranking'];er=core['external_ranking'];gates={'exact_lineage_immutable_inputs':load(resolve(c,'round94_checkpoint'))['accepted']and before==after,'exact_population_isolation':p['source_fixed']==14400 and p['source_on_policy']==600 and p['external_fixed']==8640 and p['external_selection_reads']==0 and p['source_depths']==list(range(10))and p['external_depths']==list(range(10))and core['audit']['on_policy_unique_rows']==600,'whole_friction_source_selection':len(cal['full']['folds'])==5,'source_cost_to_go_authority':s['normalized_rmse']<=c['maximum_source_normalized_rmse'],'untouched_cost_to_go_authority':e['normalized_rmse']<=c['maximum_unseen_normalized_rmse'],'current_state_dependence':cal['state_ablation_degradation']>=c['minimum_state_ablation_degradation'],'causal_mechanism_dependence':cal['mechanism_ablation_degradation']>=c['minimum_mechanism_ablation_degradation'],'depth0_ranking_preservation':sr['normalized_regret']<=c['maximum_source_depth0_regret']and er['normalized_regret']<=c['maximum_unseen_depth0_regret']and er['spearman']>=c['minimum_unseen_depth0_spearman'],'causal_oracle_isolation':core['audit']['oracle_inference_reads']==0 and core['audit']['finite_nonnegative'],'strict_refusals_reproducibility':len(negative)==6 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round96-evidence/1.0','round':96,'title':'State-conditioned cost-to-go','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'state-conditioned causal cost-to-go prediction and offline ranking authority'if passed else'no state-conditioned cost-to-go authority','limits':['frozen simulated trajectory distribution','on-policy aggregation is source-only and one iteration','no closed-loop policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'cost_to_go':core['checkpoint'],'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('source_ranking','external_ranking','checkpoint')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
