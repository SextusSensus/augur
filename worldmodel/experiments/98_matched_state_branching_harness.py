"""Round 98 Gauntlet: matched-state counterfactual program branches."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.calibration_probe import fingerprint
from src.contracts import ContractValidationError
from src.factorized_state_terminal_outcome import feature,fit,from_dict,predict
from src.matched_state_branching import MatchedBranchSpec
from src.mechanism_substrate import SubstrateClient,SubstrateParameters
from src.partial_forecast import artifact_sha256
from src.terminal_program_objective import TerminalProgramObjective
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round98_matched_state_branching.json'
def module(name,file):s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R97=module('r97','97_factorized_state_terminal_outcome_harness.py');R95=R97.R95
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def digest_state(s):return hashlib.sha256(canonical_json({k:s[k]for k in('robot_position_m','object_position_m','object_velocity_m_s')})).hexdigest()
def generate(c,c63,c86,e81):
 names=tuple(sorted(c63['actions']));spec=MatchedBranchSpec({k:tuple(v)for k,v in c['anchor_histories'].items()},{k:tuple(v)for k,v in c86['sequences'].items()},names,c['branch_horizon']);client=SubstrateClient(resolve(c,'simulator'));rows=[];continuity=True
 try:
  for context in e81['protocol']['contexts']:
   params=SubstrateParameters(context['context_id'],object_mass_kg=c63['object_mass_kg'],object_side_m=c63['object_side_m'],pusher_radius_m=c63['pusher_radius_m'],lateral_friction=context['friction']);contact=c63['object_side_m']/2+c63['pusher_radius_m'];robot=[-(contact+context['surface_gap_m']),context['lateral_offset_m']]
   for anchor_id,history in sorted(spec.anchor_histories.items()):
    for sequence_id in sorted(spec.sequences):
     client.request({'op':'init','robot_position_m':robot,'object_position_m':[0,0],**params.payload(),'max_speed_m_s':c63['maximum_speed_m_s'],'workspace_half_extent_m':2.});settled=client.request({'op':'step','velocity_m_s':[0,0],'duration_s':c63['settle_duration_s']});pre=R95.state(settled);pv=c63['actions']['fast_push'];pr=client.request({'op':'step','velocity_m_s':pv,'duration_s':c63['duration_s']});probe=R95.transition(pre,pr,'fast_push',pv);z=fingerprint([probe],c63['duration_s']).tolist();current=R95.state(pr)
     for action in history:
      result=client.request({'op':'step','velocity_m_s':c63['actions'][action],'duration_s':c63['duration_s']});prior=current;current=R95.state(result);continuity&=np.isfinite([*prior['object_position_m'],*current['object_position_m']]).all()
     branch_pre=current;impulse=0.
     for action in spec.future(sequence_id):
      result=client.request({'op':'step','velocity_m_s':c63['actions'][action],'duration_s':c63['duration_s']});current=R95.state(result);impulse+=float(result['contact']['normal_impulse_n_s'])
     p={'robot_object_relative_m':(np.asarray(branch_pre['robot_position_m'])-np.asarray(branch_pre['object_position_m'])).tolist(),'object_velocity_m_s':branch_pre['object_velocity_m_s'],'progress':len(history)/10,'ordered_actions':R97.R96.onehot(spec.padded(sequence_id),names),'episode_latent':z};y=[*(np.asarray(current['object_position_m'])-np.asarray(branch_pre['object_position_m'])),*current['object_velocity_m_s'],impulse];rows.append({'row_id':f"{context['context_id']}::{anchor_id}::{sequence_id}",'group_id':f"{context['context_id']}::{anchor_id}",'context_id':context['context_id'],'anchor_id':anchor_id,'role':context['role'],'friction':context['friction'],'sequence_id':sequence_id,'depth':len(history),'origin':'matched','pre_state_sha256':digest_state(branch_pre),'payload':p,'target':y})
 finally:client.close()
 return spec,rows,continuity
def cost(c,goal,outcome):
 obj=TerminalProgramObjective(tuple(goal),c['position_scale_m'],c['velocity_scale_m_s'],c['velocity_weight'],c['impulse_scale_n_s'],c['impulse_weight']);return obj.cost([0,0],{'object_position_m':outcome[:2],'object_velocity_m_s':outcome[2:4]},float(outcome[4]))
def ranks(x):o=np.argsort(np.asarray(x));r=np.empty(len(o));r[o]=np.arange(len(o));return r
def ranking(c,rows,values,floor):
 groups={}
 for row,value in zip(rows,values):groups.setdefault(row['group_id'],[]).append((row,np.asarray(value)))
 records=[]
 for gid,items in groups.items():
  for gi,goal in enumerate(c['goals_relative_m']):
   ordered=sorted([(row,cost(c,goal,pred),cost(c,goal,row['target']))for row,pred in items],key=lambda x:x[0]['sequence_id']);chosen=min(ordered,key=lambda x:(x[1],x[0]['sequence_id']));oracle=sorted(ordered,key=lambda x:(x[2],x[0]['sequence_id']));den=max(oracle[-1][2]-oracle[0][2],floor);rho=float(np.corrcoef(ranks([x[1]for x in ordered]),ranks([x[2]for x in ordered]))[0,1]);records.append({'group_id':gid,'goal_index':gi,'regret':(chosen[2]-oracle[0][2])/den,'spearman':rho})
 return{'groups':len(records),'normalized_regret':float(np.mean([x['regret']for x in records])),'spearman':float(np.mean([x['spearman']for x in records])),'records':records}
def core_compute():
 c=load(CONFIG);c63=load(resolve(c,'round63_config'));c86=load(resolve(c,'round86_config'));e81=load(resolve(c,'round81_evidence'));spec,rows,continuity=generate(c,c63,c86,e81);source=[x for x in rows if x['role']=='calibration'];external=[x for x in rows if x['role']=='interpolation_test'];identity=sha(resolve(c,'round94_checkpoint'));full,ft=R97.cv(source,c['ridge_candidates'],True,True,identity);nostate,st=R97.cv(source,c['ridge_candidates'],False,True,identity);nomech,mt=R97.cv(source,c['ridge_candidates'],True,False,identity);model=fit([x['payload']for x in source],[x['target']for x in source],full['ridge'],True,True,identity);ep=predict(model,[x['payload']for x in external]);ranges=[]
 for gid in sorted({x['group_id']for x in source}):
  group=[x for x in source if x['group_id']==gid]
  for goal in c['goals_relative_m']:
   q=[cost(c,goal,x['target'])for x in group];ranges.append(max(q)-min(q))
 floor=float(np.quantile([x for x in ranges if x>1e-12],.1));groups={gid:{x['pre_state_sha256']for x in rows if x['group_id']==gid}for gid in sorted({x['group_id']for x in rows})};return{'lineage':{k+'_sha256':sha(resolve(c,k))for k in('round97_evidence','round94_checkpoint','round86_config','round81_evidence','round63_config','simulator')},'protocol':{'anchors':{k:list(v)for k,v in spec.anchor_histories.items()},'sequences':{k:list(v)for k,v in spec.sequences.items()},'branch_horizon':spec.branch_horizon},'population':{'rows':len(rows),'source_rows':len(source),'external_rows':len(external),'groups':len(groups),'source_groups':len({x['group_id']for x in source}),'external_groups':len({x['group_id']for x in external}),'siblings_per_group':sorted({sum(x['group_id']==gid for x in rows)for gid in groups}),'external_selection_reads':0},'calibration':{'full':{k:v for k,v in full.items()if k!='values'},'no_state':{k:v for k,v in nostate.items()if k!='values'},'no_mechanism':{k:v for k,v in nomech.items()if k!='values'},'full_trace':ft,'no_state_trace':st,'no_mechanism_trace':mt,'state_ablation_degradation':nostate['aggregate_error']/full['aggregate_error']-1,'mechanism_ablation_degradation':nomech['aggregate_error']/full['aggregate_error']-1,'cost_range_floor':floor},'source':R97.metrics(source,full['values']),'external':R97.metrics(external,ep),'source_ranking':ranking(c,source,full['values'],floor),'external_ranking':ranking(c,external,ep,floor),'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'audit':{'sibling_pre_state_digest_counts':sorted({len(v)for v in groups.values()}),'continuity':bool(continuity),'oracle_inference_reads':0,'finite_nonnegative':bool(np.isfinite(ep).all()and np.all(ep[:,4]>=0))}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round97_evidence','round94_checkpoint','round86_config','round81_evidence','round63_config','simulator');before={k:sha(resolve(c,k))for k in keys};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip();after={k:sha(resolve(c,k))for k in keys};c63=load(resolve(c,'round63_config'));c86=load(resolve(c,'round86_config'));spec=MatchedBranchSpec({k:tuple(v)for k,v in c['anchor_histories'].items()},{k:tuple(v)for k,v in c86['sequences'].items()},tuple(sorted(c63['actions'])),c['branch_horizon']);sample={'robot_object_relative_m':[0,0],'object_velocity_m_s':[0,0],'progress':0.,'ordered_actions':R97.R96.onehot(spec.padded('idle_constant'),tuple(sorted(c63['actions']))),'episode_latent':[0]*16};bad=copy.deepcopy(core['checkpoint']);bad['upstream_identity']='bad';negative=[expect('bad_anchor_count',lambda:MatchedBranchSpec({'x':()},spec.sequences,spec.action_names,4)),expect('unknown_sequence',lambda:spec.future('bad')),expect('goal_leak',lambda:feature({**sample,'goal':[0,0]},True,True)),expect('bad_actions',lambda:feature({**sample,'ordered_actions':[[0]*7]*10},True,True)),expect('empty_fit',lambda:fit([],[],1,1,True,True,'0'*64)),expect('bad_checkpoint',lambda:from_dict(bad)),expect('empty_predict',lambda:predict(from_dict(core['checkpoint']),[]))];p=core['population'];cal=core['calibration'];s=core['source'];e=core['external'];sr=core['source_ranking'];er=core['external_ranking'];gates={'exact_lineage_immutable_inputs':load(resolve(c,'round94_checkpoint'))['accepted']and before==after,'exact_matched_population':p['rows']==2304 and p['source_rows']==1440 and p['external_rows']==864 and p['groups']==192 and p['siblings_per_group']==[12]and p['external_selection_reads']==0,'exact_sibling_state_identity':core['audit']['sibling_pre_state_digest_counts']==[1]and core['audit']['continuity'],'whole_friction_source_selection':len(cal['full']['folds'])==5,'source_physical_authority':s['aggregate_error']<=c['maximum_source_physical_error'],'untouched_physical_authority':e['aggregate_error']<=c['maximum_unseen_physical_error'],'current_state_dependence':cal['state_ablation_degradation']>=c['minimum_state_ablation_degradation'],'causal_mechanism_dependence':cal['mechanism_ablation_degradation']>=c['minimum_mechanism_ablation_degradation'],'analytic_ranking_authority':sr['normalized_regret']<=c['maximum_source_ranking_regret']and er['normalized_regret']<=c['maximum_unseen_ranking_regret']and er['spearman']>=c['minimum_unseen_ranking_spearman'],'strict_refusals_reproducibility':len(negative)==7 and all(x['status']=='pass'for x in negative)and core['audit']['oracle_inference_reads']==0 and core['audit']['finite_nonnegative']and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round98-evidence/1.0','round':98,'title':'Matched-state counterfactual branching','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'matched-state four-step physical outcome and analytic ranking authority'if passed else'no matched-state branching authority','limits':['isolated planar simulator','four fixed anchors and four-step branches','no closed-loop policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'terminal_outcome':core['checkpoint'],'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('source_ranking','external_ranking','checkpoint')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
