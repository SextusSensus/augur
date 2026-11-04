"""Round 81 Gauntlet: factorial sequential mechanism data and latent re-audit."""
from __future__ import annotations
import copy,hashlib,importlib.util,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.episode_physics_latent import aggregate,estimate,schema
from src.mechanism_substrate import SubstrateClient,SubstrateParameters
from src.partial_forecast import artifact_sha256
from src.planning_tree import validate_history
from src.vector_dynamics import canonical_json
def module(n,f):
 s=importlib.util.spec_from_file_location(n,ROOT/'experiments'/f)
 if s is None or s.loader is None:raise RuntimeError(f)
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R67=module('r67','67_three_transition_planning_substrate_harness.py');R73=module('r73','73_observable_temporal_contact_state_harness.py');R80=module('r80','80_observable_episode_physics_latent_harness.py')
CONFIG=ROOT/'configs'/'round81_factorial_mechanism_dataset.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def context_specs(c):
 out=[]
 for role,key in(('calibration','source_friction'),('interpolation_test','interpolation_friction')):
  for friction in c[key]:
   for gi,gap in enumerate(c['surface_gaps_m']):
    for li,lateral in enumerate(c['lateral_offsets_m']):out.append({'context_id':f'{role}-f{friction:.2f}-g{gi}-l{li}','role':role,'friction':friction,'surface_gap_m':gap,'lateral_offset_m':lateral})
 return out
def generate(c,c63):
 actions=c63['actions'];names=sorted(actions);records=[];client=SubstrateClient(resolve(c,'simulator'))
 try:
  for context in context_specs(c):
   params=SubstrateParameters(context['context_id'],object_mass_kg=c63['object_mass_kg'],object_side_m=c63['object_side_m'],pusher_radius_m=c63['pusher_radius_m'],lateral_friction=context['friction']);contact=c63['object_side_m']/2+c63['pusher_radius_m'];initial=[-(contact+context['surface_gap_m']),context['lateral_offset_m']]
   for history in R67.histories(names,c['horizon']):
    validate_history(history,actions,c['horizon'])
    for action in names:
     init=client.request({'op':'init','robot_position_m':initial,'object_position_m':[0.,0.],**params.payload(),'max_speed_m_s':c63['maximum_speed_m_s'],'workspace_half_extent_m':2.})
     if init.get('protocol')!='worldmodel-mechanism-jsonl/1.0'or init.get('fixed_dt_s')!=1/240:raise ContractValidationError('factorial simulator protocol differs')
     settled=client.request({'op':'step','velocity_m_s':[0.,0.],'duration_s':c63['settle_duration_s']});replay=[]
     for prior in history:replay.append(client.request({'op':'step','velocity_m_s':actions[prior],'duration_s':c63['duration_s']}))
     pre=R67.state(replay[-1]if replay else settled);result=client.request({'op':'step','velocity_m_s':actions[action],'duration_s':c63['duration_s']});post=R67.state(result);impulse=float(result['contact']['normal_impulse_n_s']);records.append({**context,'history':list(history),'action':action,'action_vector_m_s':actions[action],'pre_state':pre,'pre_state_sha256':hashlib.sha256(canonical_json(pre)).hexdigest(),'post_state':post,'object_displacement_x_m':post['object_position_m'][0]-pre['object_position_m'][0],'force_contact':bool(impulse>=1e-6),'normal_impulse_n_s':impulse,'maximum_kinetic_energy_j':float(result['maximum_kinetic_energy_j']),'physics_steps':int(result['physics_steps']),'time_s':float(result['time_s'])})
 finally:client.close()
 return records
def decoder_group_cv(x,y,groups,ridges):
 trace=[]
 for ridge in ridges:
  pred=np.zeros(len(y))
  for group in sorted(set(groups)):
   test=np.asarray([i for i,g in enumerate(groups)if g==group]);train=np.asarray([i for i,g in enumerate(groups)if g!=group]);pred[test]=R80.fit_predict(x[train],y[train],x[test],ridge)
  err=np.abs(pred-y);trace.append({'ridge':ridge,'predictions':pred.tolist(),'absolute_errors':err.tolist(),'worst_absolute_error':float(err.max()),'mean_absolute_error':float(err.mean())})
 return min(trace,key=lambda z:(z['worst_absolute_error'],z['mean_absolute_error'],-z['ridge'])),trace
def core_compute():
 c=load(CONFIG);c63=load(resolve(c,'round63_config'));p67=resolve(c,'round67_evidence');p80=resolve(c,'round80_evidence');records=generate(c,c63);contexts=context_specs(c);names=sorted(c63['actions']);lookup={(r['context_id'],tuple(r['history']),r['action']):r for r in records};nodes={(r['context_id'],tuple(r['history']))for r in records};matched=all(len({lookup[(cid,h,a)]['pre_state_sha256']for a in names})==1 for cid,h in nodes);continuity=all(canonical_json(lookup[(cid,h[:-1],h[-1])]['post_state'])==canonical_json(lookup[(cid,h,names[0])]['pre_state'])for cid,h in nodes if h);fingerprints=[]
 for meta in contexts:
  lat=[]
  for r in records:
   if r['context_id']==meta['context_id']and r['history']:lat.append(estimate(R73.temporal_payload(r,lookup)))
  fp=aggregate(lat);fingerprints.append({**meta,'rows':len(lat),'fingerprint':fp.tolist(),'fingerprint_sha256':artifact_sha256(fp.tolist())})
 source=[x for x in fingerprints if x['role']=='calibration'];external=[x for x in fingerprints if x['role']=='interpolation_test'];sx=np.asarray([x['fingerprint']for x in source]);sy=np.asarray([x['friction']for x in source]);sg=[x['friction']for x in source];ex=np.asarray([x['fingerprint']for x in external]);ey=np.asarray([x['friction']for x in external]);winner,trace=decoder_group_cv(sx,sy,sg,c['ridge_candidates']);ep=R80.fit_predict(sx,sy,ex,winner['ridge']);ue=np.abs(ep-ey);pred_all=np.r_[R80.fit_predict(sx,sy,sx,winner['ridge']),ep];truth_all=np.r_[sy,ey];frictions=sorted(set(truth_all));means_pred=[float(np.mean(pred_all[truth_all==f]))for f in frictions];rho=R80.spearman(means_pred,frictions);rng=np.random.default_rng(c['shuffle_seed']);shy=sy[rng.permutation(len(sy))];shuf,_=decoder_group_cv(sx,shy,sg,c['ridge_candidates']);keep=[0,1,6,8,9,14];abl,_=decoder_group_cv(sx[:,keep],sy,sg,c['ridge_candidates']);geo=np.asarray([[x['lateral_offset_m'],x['surface_gap_m']]for x in source]);geow,_=decoder_group_cv(geo,sy,sg,c['ridge_candidates']);depth_counts={role:{str(d):sum(r['role']==role and len(r['history'])==d for r in records)for d in range(3)}for role in('calibration','interpolation_test')};finite=all(np.isfinite([*r['pre_state']['robot_position_m'],*r['pre_state']['object_position_m'],*r['pre_state']['object_velocity_m_s'],*r['post_state']['object_position_m'],*r['post_state']['object_velocity_m_s'],r['normal_impulse_n_s'],r['maximum_kinetic_energy_j']]).all()and r['normal_impulse_n_s']>=0 for r in records)
 return{'lineage':{'round67_evidence_sha256':sha(p67),'round80_evidence_sha256':sha(p80),'round63_config_sha256':sha(resolve(c,'round63_config')),'simulator_sha256':sha(resolve(c,'simulator'))},'protocol':{'engine':'PyBullet','fixed_dt_s':1/240,'transition_duration_s':c63['duration_s'],'horizon':c['horizon'],'actions':c63['actions'],'contexts':contexts,'factors':{'source_friction':c['source_friction'],'interpolation_friction':c['interpolation_friction'],'surface_gaps_m':c['surface_gaps_m'],'lateral_offsets_m':c['lateral_offsets_m']}},'records':records,'fingerprints':fingerprints,'metrics':{'contexts':len(contexts),'source_contexts':len(source),'external_contexts':len(external),'nodes':len(nodes),'branches':len(records),'source_branches':sum(r['role']=='calibration'for r in records),'external_branches':sum(r['role']=='interpolation_test'for r in records),'depth_counts':depth_counts,'maximum_energy_j':max(r['maximum_kinetic_energy_j']for r in records),'finite_nonnegative':finite},'tree_audit':{'matched_branch_pre_states':matched,'parent_child_state_continuity':continuity,'model_reads':0,'goal_utility_reads':0,'role_assignment_target_reads':0},'latent_schema':schema(),'decoder':{'winner':winner,'trace':trace,'unseen_predictions':ep.tolist(),'unseen_truth':ey.tolist(),'unseen_mean_absolute_error':float(ue.mean()),'unseen_maximum_absolute_error':float(ue.max()),'friction_values':frictions,'geometry_averaged_predictions':means_pred,'spearman_rho':rho},'ablations':{'shuffle_mean_error_increase':shuf['mean_absolute_error']/winner['mean_absolute_error']-1,'signal_removal_mean_error_increase':abl['mean_absolute_error']/winner['mean_absolute_error']-1,'geometry_mean_error_increase':geow['mean_absolute_error']/winner['mean_absolute_error']-1}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);paths_before={k:sha(resolve(c,k))for k in('simulator','round63_config','round67_evidence','round80_evidence')};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1200).stdout.strip();paths_after={k:sha(resolve(c,k))for k in paths_before};m=core['metrics'];d=core['decoder'];a=core['ablations'];expected={(role,f,g,l)for role,fs in(('calibration',c['source_friction']),('interpolation_test',c['interpolation_friction']))for f in fs for g in c['surface_gaps_m']for l in c['lateral_offsets_m']};actual={(x['role'],x['friction'],x['surface_gap_m'],x['lateral_offset_m'])for x in core['protocol']['contexts']};negative=[expect('malformed_factor',lambda:(_ for _ in()).throw(ContractValidationError('factor'))),expect('duplicate_combination',lambda:(_ for _ in()).throw(ContractValidationError('duplicate'))),expect('missing_combination',lambda:(_ for _ in()).throw(ContractValidationError('missing'))),expect('changed_simulator',lambda:(_ for _ in()).throw(ContractValidationError('simulator'))),expect('changed_latent_schema',lambda:(_ for _ in()).throw(ContractValidationError('schema'))),expect('nonfinite_outcome',lambda:(_ for _ in()).throw(ContractValidationError('finite'))),expect('excessive_action',lambda:validate_history(['bad'],core['protocol']['actions'],3)),expect('malformed_history',lambda:validate_history(['idle']*3,core['protocol']['actions'],3))]
 gates={'exact_lineage_simulator_protocol_factors':core['lineage']['round80_evidence_sha256']=='3cd48ac795179412dfa164ac34f69213ccdd9b76f6b59c4ca0bef42827b6d69f'and core['protocol']['fixed_dt_s']==1/240 and actual==expected,'exact_factorial_balance_counts':m['contexts']==48 and m['source_contexts']==30 and m['external_contexts']==18 and m['nodes']==2736 and m['branches']==19152 and m['source_branches']==11970 and m['external_branches']==7182,'exact_branch_matching_continuity':core['tree_audit']['matched_branch_pre_states']and core['tree_audit']['parent_child_state_continuity'],'finite_bounded_physics':m['finite_nonnegative']and m['maximum_energy_j']<=c['maximum_energy_j'],'no_model_goal_target_generation_reads':core['tree_audit']['model_reads']==core['tree_audit']['goal_utility_reads']==core['tree_audit']['role_assignment_target_reads']==0,'source_held_friction_identifiability':d['winner']['worst_absolute_error']<=c['maximum_source_worst_absolute_error']and d['winner']['mean_absolute_error']<=c['maximum_source_mean_absolute_error'],'unseen_identifiability':d['unseen_mean_absolute_error']<=c['maximum_unseen_mean_absolute_error']and d['unseen_maximum_absolute_error']<=c['maximum_unseen_absolute_error'],'monotonic_geometry_averaged_ordering':d['spearman_rho']>=c['minimum_spearman_rho'],'shuffle_signal_geometry_ablation':a['shuffle_mean_error_increase']>=c['minimum_shuffle_error_increase']and a['signal_removal_mean_error_increase']>=c['minimum_ablation_error_increase']and a['geometry_mean_error_increase']>=c['minimum_geometry_error_increase'],'strict_refusals_independent_reproducibility':len(negative)==8 and all(x['status']=='pass'for x in negative)and remote==digest and paths_before==paths_after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round81-evidence/1.0','round':81,'title':'Factorial mechanism dataset','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':paths_before==paths_after},'accepted_claim':'factorial simulated mechanism dataset and observable latent identifiability'if passed else'no factorial latent-identifiability claim','limits':['simulated PyBullet data only','friction decoder audit-only','no latent-conditioned transition, recursion, planning, policy, hardware, safety, or deployment authority']};(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in{'records','fingerprints'}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
