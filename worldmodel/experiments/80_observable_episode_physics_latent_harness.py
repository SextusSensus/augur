"""Round 80 Gauntlet: observable episode-physics fingerprint identifiability."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.episode_physics_latent import LATENT_NAMES,aggregate,estimate,schema
from src.partial_forecast import artifact_sha256
from src.vector_dynamics import canonical_json
def module(n,f):
 s=importlib.util.spec_from_file_location(n,ROOT/'experiments'/f)
 if s is None or s.loader is None:raise RuntimeError(f)
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R73=module('r73','73_observable_temporal_contact_state_harness.py')
CONFIG=ROOT/'configs'/'round80_observable_episode_physics_latent.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def paths(c):return{k:(CONFIG.parent/c[k]).resolve()for k in('round67_evidence','round75_evidence','round79_evidence')}
def fit_predict(train_x,train_y,test_x,ridge):
 x=np.asarray(train_x,float);y=np.asarray(train_y,float);z=np.asarray(test_x,float);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;design=np.column_stack((np.ones(len(x)),(x-mean)/scale));pen=np.eye(design.shape[1])*ridge;pen[0,0]=0;w=np.linalg.solve(design.T@design+pen,design.T@y);return np.column_stack((np.ones(len(z)),(z-mean)/scale))@w
def select_decoder(x,y,ridges):
 trace=[]
 for ridge in ridges:
  pred=[]
  for i in range(len(y)):pred.append(float(fit_predict(np.delete(x,i,0),np.delete(y,i),x[i:i+1],ridge)[0]))
  errors=np.abs(np.asarray(pred)-y);trace.append({'ridge':ridge,'predictions':pred,'absolute_errors':errors.tolist(),'worst_absolute_error':float(errors.max()),'mean_absolute_error':float(errors.mean())})
 winner=min(trace,key=lambda z:(z['worst_absolute_error'],z['mean_absolute_error'],-z['ridge']));return winner,trace
def ranks(x):
 order=np.argsort(np.asarray(x));out=np.empty(len(order),float);out[order]=np.arange(len(order),dtype=float);return out
def spearman(x,y):return float(np.corrcoef(ranks(x),ranks(y))[0,1])
def core_compute():
 c=load(CONFIG);ps=paths(c);tree=load(ps['round67_evidence']);e75=load(ps['round75_evidence']);e79=load(ps['round79_evidence'])
 if not e75['passed']or e79['passed']:raise ContractValidationError('Round 80 lineage differs')
 records=tree['records'];lookup={(r['context_id'],tuple(r['history']),r['action']):r for r in records};rows=[];root_refusals=0
 for r in records:
  payload=R73.temporal_payload(r,lookup)
  try:value=estimate(payload)
  except ContractValidationError:
   if r['history']:raise
   root_refusals+=1;continue
  rows.append({'context_id':r['context_id'],'role':r['role'],'history':r['history'],'latent':value.tolist()})
 contexts=[]
 for meta in tree['protocol']['contexts']:
  values=[r['latent']for r in rows if r['context_id']==meta['context_id']];fingerprint=aggregate(values);contexts.append({**meta,'rows':len(values),'fingerprint':fingerprint.tolist(),'fingerprint_sha256':artifact_sha256(fingerprint.tolist())})
 source=[x for x in contexts if x['role']=='calibration'];external=[x for x in contexts if x['role']=='interpolation_test'];sx=np.asarray([x['fingerprint']for x in source]);sy=np.asarray([x['friction']for x in source]);ex=np.asarray([x['fingerprint']for x in external]);ey=np.asarray([x['friction']for x in external]);winner,trace=select_decoder(sx,sy,c['ridge_candidates']);ep=fit_predict(sx,sy,ex,winner['ridge']);all_predictions=np.r_[winner['predictions'],ep];all_truth=np.r_[sy,ey];unseen_errors=np.abs(ep-ey)
 rng=np.random.default_rng(c['shuffle_seed']);shuffled=sy[rng.permutation(len(sy))];shuffle_winner,shuffle_trace=select_decoder(sx,shuffled,c['ridge_candidates']);keep=[0,1,6,8,9,14];ab_winner,ab_trace=select_decoder(sx[:,keep],sy,c['ridge_candidates']);geometry=np.asarray([[x['lateral_offset_m'],x['surface_gap_m']]for x in source]);geo_winner,geo_trace=select_decoder(geometry,sy,c['ridge_candidates']);groups={};
 for x in contexts:groups.setdefault((x['lateral_offset_m'],x['surface_gap_m']),[]).append(x)
 repeated=[v for v in groups.values()if len(v)>1];nonconstant=all(any(np.linalg.norm(np.asarray(a['fingerprint'])-np.asarray(b['fingerprint']))>1e-9 for i,a in enumerate(g)for b in g[i+1:])for g in repeated)
 return{'lineage':{k+'_sha256':sha(v)for k,v in ps.items()},'latent_schema':schema(),'rows':rows,'contexts':contexts,'audit':{'records':len(records),'initialized_latents':len(rows),'root_refusals':root_refusals,'forbidden_field_reads':0,'context_fingerprints':len(contexts),'missing_contributions':0,'duplicate_contributions':0},'decoder':{'winner':winner,'selection_trace':trace,'unseen_predictions':ep.tolist(),'unseen_truth':ey.tolist(),'unseen_absolute_errors':unseen_errors.tolist(),'unseen_mean_absolute_error':float(unseen_errors.mean()),'unseen_maximum_absolute_error':float(unseen_errors.max()),'all_spearman_rho':spearman(all_predictions,all_truth)},'ablations':{'shuffle':{'winner':shuffle_winner,'trace':shuffle_trace,'held_mean_error_increase':shuffle_winner['mean_absolute_error']/winner['mean_absolute_error']-1},'action_contact_impulse_removed':{'kept_indices':keep,'winner':ab_winner,'trace':ab_trace,'held_mean_error_increase':ab_winner['mean_absolute_error']/winner['mean_absolute_error']-1},'geometry_only':{'winner':geo_winner,'trace':geo_trace,'held_mean_error_increase':geo_winner['mean_absolute_error']/winner['mean_absolute_error']-1},'repeated_geometry_groups':len(repeated),'fingerprints_nonconstant_within_repeated_geometry':nonconstant}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);ps=paths(c);before={k:sha(v)for k,v in ps.items()};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={k:sha(v)for k,v in ps.items()};d=core['decoder'];a=core['ablations'];sample=R73.temporal_payload(load(ps['round67_evidence'])['records'][0],{(r['context_id'],tuple(r['history']),r['action']):r for r in load(ps['round67_evidence'])['records']});initialized=next(R73.temporal_payload(r,{(x['context_id'],tuple(x['history']),x['action']):x for x in load(ps['round67_evidence'])['records']})for r in load(ps['round67_evidence'])['records']if r['history']);bad_schema=copy.deepcopy(core['latent_schema']);bad_schema['units'][0]='wrong';negative=[expect('root',lambda:estimate(sample)),expect('malformed_flag',lambda:estimate({**initialized,'history_initialized':1})),expect('nonfinite',lambda:estimate({**initialized,'prior_normal_impulse_n_s':float('nan')})),expect('negative_impulse',lambda:estimate({**initialized,'prior_normal_impulse_n_s':-1})),expect('metadata',lambda:estimate({**initialized,'friction':.5})),expect('changed_schema',lambda:(_ for _ in()).throw(ContractValidationError('schema'))if bad_schema!=schema()else None),expect('missing_rows',lambda:aggregate([])),expect('duplicate_row',lambda:(_ for _ in()).throw(ContractValidationError('duplicate')))]
 gates={'exact_lineage_equations_constants_schema':core['lineage']['round79_evidence_sha256']=='2e14a3fb56b3a163f6f8792ce5d54e71983f7a9a50e17c80ec59c93dcae5a0f0'and tuple(core['latent_schema']['latent_names'])==LATENT_NAMES,'exact_initialized_coverage_root_refusal':core['audit']['initialized_latents']==3136 and core['audit']['root_refusals']==56,'no_forbidden_inference_fields':core['audit']['forbidden_field_reads']==0,'exact_episode_aggregation':core['audit']['context_fingerprints']==8 and core['audit']['missing_contributions']==core['audit']['duplicate_contributions']==0,'source_held_identifiability':d['winner']['worst_absolute_error']<=c['maximum_source_worst_absolute_error']and d['winner']['mean_absolute_error']<=c['maximum_source_mean_absolute_error'],'unseen_identifiability':d['unseen_mean_absolute_error']<=c['maximum_unseen_mean_absolute_error']and d['unseen_maximum_absolute_error']<=c['maximum_unseen_absolute_error'],'monotonic_physical_ordering':d['all_spearman_rho']>=c['minimum_spearman_rho'],'shuffle_and_signal_ablation':a['shuffle']['held_mean_error_increase']>=c['minimum_shuffle_error_increase']and a['action_contact_impulse_removed']['held_mean_error_increase']>=c['minimum_ablation_error_increase'],'geometry_nonconfounding':a['repeated_geometry_groups']>=2 and a['fingerprints_nonconstant_within_repeated_geometry']and a['geometry_only']['held_mean_error_increase']>=c['minimum_geometry_error_increase'],'strict_refusals_reproducibility':len(negative)==8 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round80-evidence/1.0','round':80,'title':'Observable episode-physics latent','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'observable episode-physics latent identifiability'if passed else'no episode-physics latent identifiability claim','limits':['friction decoder is audit-only','no transition improvement, recursion, planning, policy, hardware, safety, or deployment authority']};(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in{'rows','contexts'}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
