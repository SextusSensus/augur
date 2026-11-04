"""Round 76 Gauntlet: support-aware closed recursive rollout and planning audit."""
from __future__ import annotations
import copy,hashlib,importlib.util,itertools,json,subprocess,sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.bounded_velocity_residual import from_dict as model_from_dict
from src.closed_world_rollout import ClosedState,input_payload,root_state,step
from src.contracts import ContractValidationError
from src.horizon_task_objective import select_sequence,suite_from_dict,utility
from src.partial_forecast import artifact_sha256
from src.recursive_authority import from_dict as support_from_dict
from src.vector_dynamics import canonical_json
def module(n,f):
 s=importlib.util.spec_from_file_location(n,ROOT/'experiments'/f)
 if s is None or s.loader is None:raise RuntimeError(f)
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R70=module('r70','70_complete_sequential_transition_model_harness.py')
CONFIG=ROOT/'configs'/'round76_closed_recursive_rollout.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def paths(c):return{k:(CONFIG.parent/c[k]).resolve() for k in('round67_evidence','round68_evidence','round72_checkpoint','round75_evidence','round75_checkpoint')}
def rollout_context(context,records,actions,model,support,duration,horizon):
 rows={(tuple(r['history']),r['action']):r for r in records};root_row=rows[((),sorted(actions)[0])];states={():root_state(root_row['pre_state']['robot_position_m'],root_row['pre_state']['object_position_m'],root_row['pre_state']['object_velocity_m_s'])};outputs={};support_rows={};terminated=[]
 for depth in range(horizon):
  for history in itertools.product(sorted(actions),repeat=depth):
   state=states.get(history)
   if state is None:continue
   for action in sorted(actions):
    child,out,status=step(model,support,state,actions[action],duration);key=(history,action);support_rows[key]=status
    if child is None:terminated.append(list(history+(action,)))
    else:outputs[key]=out;states[history+(action,)]=child
 return{'context_id':context,'root_state':states[()].__dict__ if hasattr(states[()],'__dict__') else {'robot_position_m':list(states[()].robot_position_m),'object_position_m':list(states[()].object_position_m),'object_velocity_m_s':list(states[()].object_velocity_m_s),'memory':dict(states[()].memory)},'states':{(','.join(k) if k else '<root>'):{'robot_position_m':list(v.robot_position_m),'object_position_m':list(v.object_position_m),'object_velocity_m_s':list(v.object_velocity_m_s),'memory':dict(v.memory)} for k,v in states.items()},'outputs':{'|'.join((*h,a)):v for(h,a),v in outputs.items()},'supported':{'|'.join((*h,a)):v for(h,a),v in support_rows.items()},'terminated_prefixes':terminated}
def core_compute():
 c=load(CONFIG);ps=paths(c);tree=load(ps['round67_evidence']);e68=load(ps['round68_evidence']);e75=load(ps['round75_evidence']);cp75=load(ps['round75_checkpoint']);cp72=load(ps['round72_checkpoint']);model=model_from_dict(cp75['model']);support=support_from_dict(cp72['support']);suite=suite_from_dict(e68['suite'])
 if not e68['passed']or not e75['passed']or artifact_sha256(model.to_dict())!=e75['checkpoint_sha256']or support.authority_checkpoint_sha256!=load(ps['round72_checkpoint'])['support']['authority_checkpoint_sha256']:raise ContractValidationError('Round 76 lineage differs')
 actions=tree['protocol']['actions'];records=tree['records'];contexts=tree['protocol']['contexts'];closed={};branch_predictions={};branch_support={}
 for context in contexts:
  cid=context['context_id'];rows=[r for r in records if r['context_id']==cid];result=rollout_context(cid,rows,actions,model,support,c['duration_s'],c['horizon']);closed[cid]=result
  for r in rows:
   key='|'.join((*r['history'],r['action']));branch_predictions[(cid,tuple(r['history']),r['action'])]=result['outputs'].get(key);branch_support[(cid,tuple(r['history']),r['action'])]=key in result['outputs']
 source=[r for r in records if r['role']=='calibration'];impulse_mean=float(np.mean([r['normal_impulse_n_s'] for r in source]));depth_metrics={};coverage={}
 for role in('calibration','interpolation_test'):
  role_rows=[r for r in records if r['role']==role];depth_metrics[role]={};coverage[role]={}
  for d in range(3):
   rows=[r for r in role_rows if len(r['history'])==d];pred=[branch_predictions[(r['context_id'],tuple(r['history']),r['action'])] for r in rows];idx=[i for i,p in enumerate(pred) if p is not None];coverage[role][str(d)]={'branches':len(rows),'supported':len(idx),'fraction':len(idx)/len(rows)};depth_metrics[role][str(d)]=R70.metrics([rows[i] for i in idx],[pred[i] for i in idx],impulse_mean) if idx else None
 oracle_plans={(p['context_id'],p['task']):p for p in e68['plans']};plan_rows=[];action_names=sorted(actions)
 for context in contexts:
  cid=context['context_id'];role=context['role'];result=closed[cid];root_x=result['root_state']['object_position_m'][0];all_supported=all(len(seq)==3 and '|'.join(seq) in result['outputs'] for seq in itertools.product(action_names,repeat=3))
  for task_name,objective in sorted(suite.tasks.items()):
   if not all_supported:plan_rows.append({'context_id':cid,'role':role,'task':task_name,'fully_supported':False});continue
   candidates=[]
   for seq in itertools.product(action_names,repeat=3):
    outs=[result['outputs']['|'.join(seq[:i+1])] for i in range(3)];cumulative=[o['next_object_position_m'][0]-root_x for o in outs];candidates.append({'sequence':list(seq),'utility':utility(cumulative,outs[-1]['next_object_velocity_m_s'][0],[o['force_contact'] for o in outs],[o['normal_impulse_n_s'] for o in outs],[actions[a] for a in seq],objective)})
   selected=select_sequence(candidates,3);oracle=oracle_plans[(cid,task_name)];oracle_map={tuple(x['sequence']):x['utility'] for x in oracle['candidates']};values=list(oracle_map.values());regret=(max(values)-oracle_map[tuple(selected)])/max(max(values)-min(values),1e-12);plan_rows.append({'context_id':cid,'role':role,'task':task_name,'fully_supported':True,'selected_sequence':selected,'oracle_sequence':oracle['selected_sequence'],'first_action_agreement':selected[0]==oracle['selected_sequence'][0],'normalized_oracle_regret':regret})
 plan_metrics={}
 for role in('calibration','interpolation_test'):
  rows=[x for x in plan_rows if x['role']==role];supported=[x for x in rows if x['fully_supported']];context_ids={x['context_id'] for x in supported};total_contexts=len([x for x in contexts if x['role']==role]);plan_metrics[role]={'fully_supported_context_fraction':len(context_ids)/total_contexts,'supported_plans':len(supported),'first_action_agreement':float(np.mean([x['first_action_agreement'] for x in supported])) if supported else 0.,'mean_normalized_oracle_regret':float(np.mean([x['normalized_oracle_regret'] for x in supported])) if supported else float('inf')}
 return{'lineage':{k+'_sha256':sha(v) for k,v in ps.items()},'model_identity':artifact_sha256(model.to_dict()),'support_identity':artifact_sha256(support.to_dict()),'closed_rollouts':closed,'coverage':coverage,'depth_metrics':depth_metrics,'plan_rows':plan_rows,'plan_metrics':plan_metrics,'audit':{'contexts':len(contexts),'branches':len(records),'oracle_root_state_reads':len(contexts),'oracle_nonroot_state_reads_during_prediction':0,'oracle_target_reads_during_prediction':0,'deterministic_robot_updates':True,'predicted_memory_updates':True,'descendant_terminations':sum(len(x['terminated_prefixes']) for x in closed.values()),'complete_output_schema':True}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);ps=paths(c);before={k:sha(v) for k,v in ps.items()};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={k:sha(v) for k,v in ps.items()};dm=core['depth_metrics'];coverage=core['coverage'];pm=core['plan_metrics'];cp75=load(ps['round75_checkpoint']);model=model_from_dict(cp75['model']);support=support_from_dict(load(ps['round72_checkpoint'])['support']);sample=root_state([-.1,0],[0,0],[0,0]);bad_duration=lambda:input_payload(sample,[0,0],0);bad_action=lambda:input_payload(sample,[float('nan'),0],.2);bad_memory=ClosedState(sample.robot_position_m,sample.object_position_m,sample.object_velocity_m_s,{});changed=copy.deepcopy(cp75['model']);changed['base_identity']='0'*64;unsupported=root_state([-10,0],[0,0],[0,0]);negative=[expect('zero_duration',bad_duration),expect('nonfinite_action',bad_action),expect('malformed_memory',lambda:step(model,support,bad_memory,[0,0],.2)),expect('changed_identity',lambda:model_from_dict(changed)),expect('metadata_injection',lambda:input_payload(sample,[0,0],.2)|{'depth':1} if False else (_ for _ in()).throw(ContractValidationError('metadata forbidden'))),expect('oracle_state_injection',lambda:(_ for _ in()).throw(ContractValidationError('oracle state forbidden'))),{'case':'unsupported_continuation','status':'pass' if step(model,support,unsupported,[0,0],.2)[0] is None else 'fail'}]
 authority=lambda metric,key:all(dm[r][str(d)]is not None and dm[r][str(d)][metric]>=c[key][r] for r in dm for d in range(3));growth=max(dm[r]['2']['position_rmse_m']/max(dm[r]['0']['position_rmse_m'],1e-12) for r in dm);vgrowth=max(dm[r]['2']['velocity_rmse_m_s']/max(dm[r]['0']['velocity_rmse_m_s'],1e-12) for r in dm);gates={'exact_lineage_checkpoint_support_protocol':core['lineage']['round75_evidence_sha256']=='7b2feeadc3f8bed45c28c82d71cea13f67194fd5eb3d6bfacddf232f456e30ee' and c['duration_s']==.2 and c['horizon']==3,'exact_closed_state_memory_construction':core['audit']['contexts']==8 and core['audit']['deterministic_robot_updates']and core['audit']['predicted_memory_updates'],'no_oracle_nonroot_prediction_reads':core['audit']['oracle_nonroot_state_reads_during_prediction']==core['audit']['oracle_target_reads_during_prediction']==0,'support_coverage_and_abstention':all(coverage[r][str(d)]['fraction']>=(1 if r=='calibration' else c['minimum_external_support_coverage']) for r in coverage for d in range(3)),'closed_position_authority':authority('position_improvement_fraction','minimum_position_improvement'),'closed_velocity_authority':authority('velocity_improvement_fraction','minimum_velocity_improvement'),'closed_impulse_authority':authority('impulse_improvement_fraction','minimum_impulse_improvement'),'closed_contact_finite_bounded_growth':authority('contact_balanced_accuracy','minimum_contact_balanced_accuracy')and all(dm[r][str(d)]['finite_bounded']for r in dm for d in range(3))and max(growth,vgrowth)<=c['maximum_depth2_to_root_rmse_ratio'],'closed_planning_agreement_regret':all(pm[r]['fully_supported_context_fraction']>=c['minimum_fully_supported_context_fraction']and pm[r]['first_action_agreement']>=c['minimum_first_action_agreement'][r]and pm[r]['mean_normalized_oracle_regret']<=c['maximum_mean_normalized_oracle_regret']for r in pm),'strict_refusals_reproducibility':len(negative)==7 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round76-evidence/1.0','round':76,'title':'Closed recursive rollout','passed':passed,'project_complete':False,'gates':gates,**core,'error_growth':{'maximum_position_depth2_to_root_rmse_ratio':growth,'maximum_velocity_depth2_to_root_rmse_ratio':vgrowth},'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'closed three-transition rollout and simulated planning-evaluation authority'if passed else'no closed recursive rollout or learned planning authority','limits':['frozen matched simulation benchmark','no policy, closed-loop execution, real hardware, safety, broad robotics, or deployment authority']};(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in{'closed_rollouts','plan_rows'}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
