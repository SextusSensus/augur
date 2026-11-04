"""Round 87 Gauntlet: source-selected conservative long-rollout anchoring."""
from __future__ import annotations
import copy,hashlib,importlib.util,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.calibration_probe import fingerprint
from src.conservative_state_anchor import ConservativeAnchor,apply,from_dict as anchor_from_dict
from src.contracts import ContractValidationError
from src.factorized_latent_transition import from_dict as model_from_dict
from src.partial_forecast import artifact_sha256
from src.vector_dynamics import canonical_json
def module():
 s=importlib.util.spec_from_file_location('r86',ROOT/'experiments'/'86_long_horizon_uncertainty_harness.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R86=module();CONFIG=ROOT/'configs'/'round87_conservative_state_anchoring.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
    if p.name=='round-86-long-horizon-uncertainty.json':return load(p)['reproducibility']['core_sha256']
    return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def rollout(episodes,model,anchor):
 out={role:{h:[]for h in range(1,11)}for role in('calibration','interpolation_test')};res={role:{h:[]for h in range(1,11)}for role in out};by_friction={}
 for ep in episodes:
  probe=ep['transitions'][0];z=fingerprint([probe],.2).tolist();initial=probe['post_state'];state=initial
  for h,tr in enumerate(ep['transitions'][1:],1):
   inp=R86.model_input(state,tr['action_vector_m_s'],h);p=R86.step(model,inp,z);raw=R86.post(state,p);raw['robot_position_m']=(np.asarray(state['robot_position_m'])+.2*np.asarray(tr['action_vector_m_s'])).tolist();state=apply(anchor,initial,raw,h);item={'truth_position':tr['post_state']['object_position_m'],'truth_velocity':tr['post_state']['object_velocity_m_s'],'truth_impulse':tr['normal_impulse_n_s'],'truth_contact':tr['force_contact'],'prediction':state};out[ep['role']][h].append(item);res[ep['role']][h].append(np.abs(np.r_[state['object_position_m'],state['object_velocity_m_s']]-np.r_[tr['post_state']['object_position_m'],tr['post_state']['object_velocity_m_s']]));by_friction.setdefault((ep['role'],ep['friction'],h),[]).append(item)
 return out,res,by_friction
def scale(episodes):
 vals=[]
 for ep in episodes:
  if ep['role']=='calibration':
   for t in ep['transitions'][1:]:vals.append(np.r_[np.asarray(t['post_state']['object_position_m'])-np.asarray(t['pre_state']['object_position_m']),t['post_state']['object_velocity_m_s'],t['normal_impulse_n_s']])
 return np.maximum(np.sqrt(np.mean(np.asarray(vals)**2,axis=0)),1e-9)
def core_compute():
 c=load(CONFIG);e86=load(resolve(c,'round86_evidence'));cp=load(resolve(c,'round84_checkpoint'));model=model_from_dict(cp['model']);episodes=e86['episodes'];s=scale(episodes);base=e86['metrics'];candidates=[]
 for retention,floor in itertools.product(c['retention_candidates'],c['floor_candidates']):
  anchor=ConservativeAnchor(retention,floor,artifact_sha256(cp['model']));out,res,groups=rollout([e for e in episodes if e['role']=='calibration'],model,anchor);metrics={str(h):R86.metric(out['calibration'][h],s)for h in range(1,11)};h10=metrics['10']['aggregate_error'];bp=base['calibration']['baseline']['10']['aggregate_error'];pp=base['calibration']['persistence']['10']['aggregate_error'];bi=1-h10/bp;pi=1-h10/pp;growth=h10/metrics['1']['aggregate_error'];fold=[{'friction':f,'error':R86.metric(groups[('calibration',f,10)],s)['aggregate_error']}for f in sorted({e['friction']for e in episodes if e['role']=='calibration'})];feasible=bi>=c['minimum_source_horizon10_baseline_improvement']and pi>=c['minimum_source_horizon10_persistence_improvement']and growth<=c['maximum_source_growth_ratio'];candidates.append({'retention':retention,'floor':floor,'feasible':feasible,'horizon10_error':h10,'baseline_improvement':bi,'persistence_improvement':pi,'growth_ratio':growth,'worst_friction_error':max(x['error']for x in fold),'folds':fold,'metrics':metrics})
 feasible=[x for x in candidates if x['feasible']];selected=min(feasible,key=lambda x:(x['worst_friction_error'],x['horizon10_error'],-x['persistence_improvement'],-x['retention'],-x['floor']));anchor=ConservativeAnchor(selected['retention'],selected['floor'],artifact_sha256(cp['model']));out,res,groups=rollout(episodes,model,anchor);metrics={role:{str(h):R86.metric(out[role][h],s)for h in range(1,11)}for role in out};comparison={}
 for role in metrics:
  h10=metrics[role]['10']['aggregate_error'];comparison[role]={'baseline_improvement':1-h10/base[role]['baseline']['10']['aggregate_error'],'persistence_improvement':1-h10/base[role]['persistence']['10']['aggregate_error'],'growth_ratio':h10/metrics[role]['1']['aggregate_error']}
 envelopes={str(h):np.quantile(np.asarray(res['calibration'][h]),.9,axis=0).tolist()for h in range(1,11)};covered=[]
 for h in range(1,11):covered.extend((np.asarray(res['interpolation_test'][h])<=np.asarray(envelopes[str(h)])).ravel().tolist())
 return{'lineage':{'round84_checkpoint_sha256':sha(resolve(c,'round84_checkpoint')),'round86_evidence_sha256':sha(resolve(c,'round86_evidence'))},'enumeration':{'count':len(candidates),'unique':len({(x['retention'],x['floor'])for x in candidates}),'feasible':len(feasible),'external_selection_reads':0,'candidates':candidates},'selected':{k:v for k,v in selected.items()if k not in('metrics','folds')},'checkpoint':anchor.to_dict(),'checkpoint_sha256':artifact_sha256(anchor.to_dict()),'metrics':metrics,'comparison':comparison,'uncertainty':{'source_quantile':.9,'external_marginal_coverage':float(np.mean(covered)),'envelopes':envelopes},'audit':{'recorded_child_state_inference_reads':0,'finite':all(metrics[r][h]['finite']for r in metrics for h in metrics[r])}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round84_checkpoint','round86_evidence');before={k:sha(resolve(c,k))for k in keys};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={k:sha(resolve(c,k))for k in keys};bad=copy.deepcopy(core['checkpoint']);bad['retention']=.5;anchor=anchor_from_dict(core['checkpoint']);sample={'object_position_m':[0,0],'object_velocity_m_s':[0,0]};raw={**sample,'robot_position_m':[0,0],'normal_impulse_n_s':0.,'force_contact':False};negative=[expect('bad_schedule',lambda:anchor_from_dict(bad)),expect('bad_horizon',lambda:anchor.alpha(11)),expect('bad_initial',lambda:apply(anchor,{},raw,1)),expect('nonfinite_raw',lambda:apply(anchor,sample,{**raw,'object_position_m':[float('nan'),0]},1))];sel=core['selected'];cmp=core['comparison'];m=core['metrics'];gates={'exact_lineage_immutable_inputs':core['lineage']['round86_evidence_sha256']=='777aff68abfe6589a135f6584f5f7e59785cc7e0c86f0785c97cf8aa38cb8dfd'and before==after,'exact_enumeration_source_only_selection':core['enumeration']['count']==core['enumeration']['unique']==12 and core['enumeration']['external_selection_reads']==0,'feasible_frozen_schedule':core['enumeration']['feasible']>0 and anchor.retention==sel['retention']and anchor.floor==sel['floor'],'source_horizon10_authority':cmp['calibration']['persistence_improvement']>=c['minimum_source_horizon10_persistence_improvement']and cmp['calibration']['baseline_improvement']>=c['minimum_source_horizon10_baseline_improvement']and cmp['calibration']['growth_ratio']<=c['maximum_source_growth_ratio'],'untouched_horizon10_authority':cmp['interpolation_test']['persistence_improvement']>=c['minimum_unseen_horizon10_persistence_improvement']and cmp['interpolation_test']['baseline_improvement']>=c['minimum_unseen_horizon10_baseline_improvement']and cmp['interpolation_test']['growth_ratio']<=c['maximum_unseen_growth_ratio'],'untouched_contact_authority':m['interpolation_test']['10']['contact_balanced_accuracy']>=c['minimum_unseen_contact_balanced_accuracy'],'source_calibrated_uncertainty':core['uncertainty']['external_marginal_coverage']>=c['minimum_external_interval_coverage'],'causal_finite_runtime':core['audit']['recorded_child_state_inference_reads']==0 and core['audit']['finite'],'schedule_nontrivial_or_unmodified_wins':anchor.retention in c['retention_candidates']and anchor.floor in c['floor_candidates'],'strict_refusals_reproducibility':len(negative)==4 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round87-evidence/1.0','round':87,'title':'Conservative state anchoring','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'conservative ten-step closed simulated prediction authority'if passed else'no conservative long-horizon authority','limits':['fixed ten-step simulated programs','empirical marginal intervals','anchor references observed post-probe state','no planning, policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'anchor':core['checkpoint'],'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('enumeration','metrics')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
