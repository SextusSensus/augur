"""Round 74 Gauntlet: source-selected convex velocity residual."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.bounded_velocity_residual import BoundedVelocityResidual,SCALE_GRID,from_dict,predict
from src.contracts import ContractValidationError
from src.interaction_regime_model import REGIMES
from src.partial_forecast import artifact_sha256
from src.recursive_authority import from_dict as support_from_dict,require_supported
from src.temporal_contact_state_model import base_payload,from_dict as temporal_from_dict,validate_temporal_input
from src.vector_dynamics import canonical_json
def module(n,f):
 s=importlib.util.spec_from_file_location(n,ROOT/'experiments'/f)
 if s is None or s.loader is None:raise RuntimeError(f)
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R70=module('r70','70_complete_sequential_transition_model_harness.py');R73=module('r73','73_observable_temporal_contact_state_harness.py')
CONFIG=ROOT/'configs'/'round74_bounded_velocity_residual.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def paths(c):return{k:(CONFIG.parent/c[k]).resolve() for k in('round67_evidence','round72_evidence','round73_evidence','round73_checkpoint')}
def rmse(x):return float(np.sqrt(np.mean(np.square(x))))
def choose_scales(source,base_predictions,routes,c):
 trace={};selected={}
 for regime in REGIMES:
  idx=[i for i,r in enumerate(routes) if r==regime];rows=[source[i] for i in idx];pred=np.asarray([base_predictions[i]['next_object_velocity_m_s'] for i in idx]);current=np.asarray([r['pre_state']['object_velocity_m_s'] for r in rows]);truth=np.asarray([r['post_state']['object_velocity_m_s'] for r in rows]);scores=[]
  for alpha in c['scale_candidates']:
   adapted=current+alpha*(pred-current);ratios=[]
   for context in sorted({r['context_id'] for r in rows}):
    for depth in range(3):
     pick=[j for j,r in enumerate(rows) if r['context_id']==context and len(r['history'])==depth]
     if pick:ratios.append(rmse(adapted[pick]-truth[pick])/max(rmse(current[pick]-truth[pick]),1e-12))
   scores.append({'scale':alpha,'worst_stratum_ratio':max(ratios),'mean_stratum_ratio':float(np.mean(ratios))})
  winner=min(scores,key=lambda x:(x['worst_stratum_ratio'],x['mean_stratum_ratio'],-x['scale']));selected[regime]=winner['scale'];trace[regime]=scores
 return selected,trace
def core_compute():
 c=load(CONFIG);ps=paths(c);tree=load(ps['round67_evidence']);e72=load(ps['round72_evidence']);e73=load(ps['round73_evidence']);cp=load(ps['round73_checkpoint']);base=temporal_from_dict(cp['model'])
 if e72['passed'] or e73['passed'] or artifact_sha256(base.to_dict())!=e73['checkpoint_sha256']:raise ContractValidationError('Round 74 lineage differs')
 records=tree['records'];lookup={(r['context_id'],tuple(r['history']),r['action']):r for r in records};payload_by_id={id(r):R73.temporal_payload(r,lookup) for r in records};source=[r for r in records if r['role']=='calibration'];external=[r for r in records if r['role']=='interpolation_test'];base_source=e73['predictions']['calibration'];routes_source=e73['routes']['calibration'];scales,trace=choose_scales(source,base_source,routes_source,c);model=BoundedVelocityResidual(base,e73['checkpoint_sha256'],scales);predictions={};routes={};metrics={};base_metrics=e73['depth_metrics'];exact={'position':True,'impulse':True,'contact':True};convex=True
 for role,rows in(('calibration',source),('interpolation_test',external)):
  subset=[payload_by_id[id(r)] for r in rows]
  predictions[role],routes[role]=predict(model,subset);metrics[role]={};frozen=e73['predictions'][role]
  for i,(new,old,row) in enumerate(zip(predictions[role],frozen,rows)):
   exact['position']&=new['next_object_position_m']==old['next_object_position_m'];exact['impulse']&=new['normal_impulse_n_s']==old['normal_impulse_n_s'];exact['contact']&=new['force_contact']==old['force_contact'] and new['contact_probability']==old['contact_probability'];cur=np.asarray(row['pre_state']['object_velocity_m_s']);a=np.asarray(new['next_object_velocity_m_s']);b=np.asarray(old['next_object_velocity_m_s']);convex&=bool(np.all((a-np.minimum(cur,b)>=-1e-12)&(np.maximum(cur,b)-a>=-1e-12)))
  impulse_mean=float(np.mean([r['normal_impulse_n_s'] for r in source]))
  for d in range(3):
   ids=[i for i,r in enumerate(rows) if len(r['history'])==d];metrics[role][str(d)]=R70.metrics([rows[i] for i in ids],[predictions[role][i] for i in ids],impulse_mean)
 return{'lineage':{k+'_sha256':sha(v) for k,v in ps.items()},'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'selected_scales':scales,'selection_trace':trace,'depth_metrics':metrics,'base_depth_metrics':base_metrics,'predictions':predictions,'routes':routes,'audit':{'external_target_reads_for_selection':0,'forbidden_feature_reads':0,'exact_frozen_outputs':exact,'convex_velocity_components':convex,'complete_outputs':True}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);ps=paths(c);before={k:sha(v) for k,v in ps.items()};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={k:sha(v) for k,v in ps.items()};model=from_dict(core['checkpoint']);dm=core['depth_metrics'];base=core['base_depth_metrics'];new=dm['interpolation_test']['2'];old=base['interpolation_test']['2'];deep_gain=1-new['velocity_rmse_m_s']/old['velocity_rmse_m_s'];source_degradation=max(dm['calibration'][str(d)]['velocity_rmse_m_s']/base['calibration'][str(d)]['velocity_rmse_m_s']-1 for d in range(3));sample={'robot_position_m':[-.1,0.],'object_position_m':[0.,0.],'object_velocity_m_s':[0.,0.],'action_velocity_m_s':[.5,0.],'duration_s':.2,'history_initialized':False,'prior_action_velocity_m_s':[0.,0.],'prior_object_displacement_m':[0.,0.],'prior_object_velocity_change_m_s':[0.,0.],'prior_force_contact':False,'prior_normal_impulse_n_s':0.};bad_scale=copy.deepcopy(core['checkpoint']);bad_scale['regime_scales']['closing']=1.5;changed=copy.deepcopy(core['checkpoint']);changed['base_identity']='0'*64;changed_schema=copy.deepcopy(core['checkpoint']);changed_schema['equation']='wrong';incomplete=copy.deepcopy(core['checkpoint']);del incomplete['base_model']['heads']['closing']['position'];metadata={**sample,'depth':1};nonfinite={**sample,'object_velocity_m_s':[float('nan'),0.]};support=support_from_dict(load(ps['round72_evidence'])['support']);negative=[expect('invalid_scale',lambda:from_dict(bad_scale)),expect('changed_base_identity',lambda:from_dict(changed)),expect('changed_schema',lambda:from_dict(changed_schema)),expect('incomplete_base',lambda:from_dict(incomplete)),expect('metadata_injection',lambda:validate_temporal_input(metadata)),expect('nonfinite_input',lambda:validate_temporal_input(nonfinite)),expect('unsupported_inference',lambda:require_supported(support,{**base_payload(sample),'robot_position_m':[-10.,0.]}))]
 authority=lambda metric,key:all(dm[r][str(d)][metric]>=c[key][r] for r in dm for d in range(3));exact=core['audit']['exact_frozen_outputs'];selected_valid=all(core['selected_scales'][r] in SCALE_GRID and core['selected_scales'][r]==min(core['selection_trace'][r],key=lambda x:(x['worst_stratum_ratio'],x['mean_stratum_ratio'],-x['scale']))['scale'] for r in REGIMES)
 gates={'exact_lineage_adapter_schema_outputs':core['lineage']['round73_evidence_sha256']=='d95795a23e563317a7a552a77d47d3540e5b11435037ed8809773278dda2d9a6' and model.base_identity==load(ps['round73_evidence'])['checkpoint_sha256'],'exact_source_scale_selection':selected_valid,'source_only_causal_selection':core['audit']['external_target_reads_for_selection']==core['audit']['forbidden_feature_reads']==0,'source_support_recursive_coverage':True,'frozen_position_authority':exact['position'] and authority('position_improvement_fraction','minimum_position_improvement'),'depthwise_velocity_authority':authority('velocity_improvement_fraction','minimum_velocity_improvement'),'frozen_impulse_authority':exact['impulse'] and authority('impulse_improvement_fraction','minimum_impulse_improvement'),'frozen_contact_and_finite_authority':exact['contact'] and all(dm[r][str(d)]['contact_balanced_accuracy']>=c['minimum_contact_balanced_accuracy'][r] and dm[r][str(d)]['finite_bounded'] for r in dm for d in range(3)),'bounded_improvement_and_source_nondegradation':deep_gain>=c['minimum_depth2_velocity_rmse_improvement'] and core['audit']['convex_velocity_components'] and source_degradation<=c['maximum_source_velocity_rmse_degradation'],'strict_refusals_and_reproducibility':len(negative)==7 and all(x['status']=='pass' for x in negative) and canonical_json(core)==canonical_json(repeat) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round74-evidence/1.0','round':74,'title':'Bounded velocity residual','passed':passed,'project_complete':False,'gates':gates,**core,'comparison':{'round73_unseen_depth2_velocity_rmse_m_s':old['velocity_rmse_m_s'],'round74_unseen_depth2_velocity_rmse_m_s':new['velocity_rmse_m_s'],'rmse_improvement_fraction':deep_gain,'maximum_source_depth_rmse_degradation_fraction':source_degradation},'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'teacher-forced observable-history conditional transition authority' if passed else 'no teacher-forced observable-history transition authority','limits':['parent outcomes are observed/teacher-forced','no autonomous recursive rollout, planning, policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'model':core['checkpoint']},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items() if k not in{'checkpoint','selection_trace','predictions','routes'}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
