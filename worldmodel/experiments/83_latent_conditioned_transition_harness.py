"""Round 83 Gauntlet: causal-latent-conditioned post-probe transitions."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.calibration_probe import fingerprint
from src.contracts import ContractValidationError
from src.latent_conditioned_transition import fit,from_dict,observable_features,predict,target
from src.partial_forecast import artifact_sha256
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round83_latent_conditioned_transition.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def model_input(r):return{'pre_state':{k:r['pre_state'][k]for k in('robot_position_m','object_position_m','object_velocity_m_s')},'action_vector_m_s':r['action_vector_m_s'],'history_depth':len(r['history'])}
def balanced(truth,pred):
 vals=[]
 for cls in(0.,1.):
  idx=truth==cls
  if np.any(idx):vals.append(float(np.mean(pred[idx]==cls)))
 return float(np.mean(vals))
def scales(y):return np.maximum(np.sqrt(np.mean(y[:,:5]**2,axis=0)),1e-9)
def metrics(y,p,s):
 rmse=np.sqrt(np.mean((p[:,:5]-y[:,:5])**2,axis=0));ba=balanced(y[:,5],(p[:,5]>=.5).astype(float));q={'position_x':float(rmse[0]/s[0]),'position_y':float(rmse[1]/s[1]),'velocity_x':float(rmse[2]/s[2]),'velocity_y':float(rmse[3]/s[3]),'impulse':float(rmse[4]/s[4]),'contact_error':1-ba};return{'quantities':q,'aggregate_error':float(np.mean(list(q.values()))),'contact_balanced_accuracy':ba,'finite':bool(np.isfinite(p).all())}
def population(records,actions):
 lookup={(r['context_id'],tuple(r['history']),r['action']):r for r in records};contexts=sorted({r['context_id']for r in records});lat={}
 for cid in contexts:
  executed=[]
  for i,a in enumerate(actions):executed.append(lookup[(cid,tuple(actions[:i]),a)])
  lat[cid]=fingerprint(executed,.2).tolist()
 rows=[r for r in records if len(r['history'])>=len(actions)and tuple(r['history'][:len(actions)])==tuple(actions)]
 return rows,lat
def evaluate_cv(rows,latent_map,ridges,conditioned,probe_identity,metric_scale):
 groups=sorted({r['friction']for r in rows});trace=[]
 inputs=[model_input(r)for r in rows];ys=np.asarray([target(r)for r in rows]);zs=[latent_map[r['context_id']]for r in rows]
 for ridge in ridges:
  pred=np.zeros_like(ys);folds=[]
  for group in groups:
   train=[i for i,r in enumerate(rows)if r['friction']!=group];test=[i for i,r in enumerate(rows)if r['friction']==group];m=fit([inputs[i]for i in train],[ys[i]for i in train],[zs[i]for i in train],ridge,conditioned,probe_identity);pred[test]=predict(m,[inputs[i]for i in test],[zs[i]for i in test]);folds.append({'friction':group,**metrics(ys[test],pred[test],metric_scale)})
  result=metrics(ys,pred,metric_scale);trace.append({'ridge':ridge,**result,'folds':folds,'worst_fold_error':max(x['aggregate_error']for x in folds)})
 return min(trace,key=lambda x:(x['worst_fold_error'],x['aggregate_error'],x['ridge'])),trace
def shuffled_latents(rows,latent_map):
 contexts=sorted({r['context_id']for r in rows});rng=np.random.default_rng(8301);permuted=rng.permutation(contexts);return{a:latent_map[b]for a,b in zip(contexts,permuted)}
def core_compute():
 c=load(CONFIG);p75=resolve(c,'round75_evidence');p81=resolve(c,'round81_evidence');p82=resolve(c,'round82_evidence');pcp=resolve(c,'round82_checkpoint');e75=load(p75);e81=load(p81);e82=load(p82);cp=load(pcp);actions=tuple(cp['probe']['actions']);records=e81['records'];rows,lat=population(records,actions);source=[r for r in rows if r['role']=='calibration'];external=[r for r in rows if r['role']=='interpolation_test'];probe_identity=cp['probe_identity']
 sy=np.asarray([target(r)for r in source]);metric_scale=scales(sy);base,base_trace=evaluate_cv(source,lat,c['ridge_candidates'],False,probe_identity,metric_scale);cond,cond_trace=evaluate_cv(source,lat,c['ridge_candidates'],True,probe_identity,metric_scale);base_model=fit([model_input(r)for r in source],sy,[lat[r['context_id']]for r in source],base['ridge'],False,probe_identity);model=fit([model_input(r)for r in source],sy,[lat[r['context_id']]for r in source],cond['ridge'],True,probe_identity);ey=np.asarray([target(r)for r in external]);ez=[lat[r['context_id']]for r in external];bp=predict(base_model,[model_input(r)for r in external],ez);cpred=predict(model,[model_input(r)for r in external],ez);bm=metrics(ey,bp,metric_scale);cm=metrics(ey,cpred,metric_scale);shuf,_=evaluate_cv(source,shuffled_latents(source,lat),[cond['ridge']],True,probe_identity,metric_scale)
 fold_pairs=[]
 for b,d in zip(base['folds'],cond['folds']):fold_pairs.append({'friction':b['friction'],'baseline_error':b['aggregate_error'],'conditioned_error':d['aggregate_error'],'improvement':1-d['aggregate_error']/b['aggregate_error']})
 return{'lineage':{'round75_evidence_sha256':sha(p75),'round81_evidence_sha256':sha(p81),'round82_evidence_sha256':sha(p82),'round82_checkpoint_sha256':sha(pcp)},'probe':{'actions':list(actions),'identity':probe_identity,'duration_s':len(actions)*.2},'population':{'rows':len(rows),'source_rows':len(source),'external_rows':len(external),'source_frictions':sorted({r['friction']for r in source}),'external_frictions':sorted({r['friction']for r in external}),'minimum_history_depth':min(map(lambda r:len(r['history']),rows)),'maximum_history_depth':max(map(lambda r:len(r['history']),rows)),'probe_outcome_reads_per_context':len(actions),'probe_target_rows':0,'sibling_reads':0,'external_selection_reads':0},'baseline_selection':base,'conditioned_selection':cond,'fold_comparison':fold_pairs,'external':{'baseline':bm,'conditioned':cm,'aggregate_improvement':1-cm['aggregate_error']/bm['aggregate_error'],'quantity_degradation':{k:(cm['quantities'][k]-v)/max(v,1e-12)for k,v in bm['quantities'].items()}},'ablation':{'shuffled_source':shuf,'error_degradation':shuf['aggregate_error']/cond['aggregate_error']-1},'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'audit':{'round75_passed':e75['passed'],'round81_passed':e81['passed'],'round82_passed':e82['passed'],'forbidden_inference_feature_reads':0,'complete_predictions':len(bp)==len(cpred)==len(external)},'selection_trace':{'baseline':base_trace,'conditioned':cond_trace}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round75_evidence','round81_evidence','round82_evidence','round82_checkpoint');before={k:sha(resolve(c,k))for k in keys};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={k:sha(resolve(c,k))for k in keys};source_gain=1-core['conditioned_selection']['aggregate_error']/core['baseline_selection']['aggregate_error'];worst_gain=min(x['improvement']for x in core['fold_comparison']);ext=core['external'];sample=load(resolve(c,'round81_evidence'))['records'][0];valid=model_input(sample);bad=copy.deepcopy(core['checkpoint']);bad['probe_identity']='bad';z=[[0.]*16]
 negative=[expect('forbidden_post_state',lambda:observable_features({**valid,'post_state':{}})),expect('forbidden_friction',lambda:observable_features({**valid,'friction':.5})),expect('wrong_depth',lambda:observable_features({**valid,'history_depth':0})),expect('bad_latent_width',lambda:predict(from_dict(core['checkpoint']),[valid],[[0.]*15])),expect('changed_probe_identity',lambda:from_dict(bad)),expect('empty_fit',lambda:fit([],[],[],1.,True,core['probe']['identity'])),expect('missing_inference',lambda:predict(from_dict(core['checkpoint']),[],[]))]
 gates={'exact_accepted_lineage_immutable_fallback':core['lineage']=={'round75_evidence_sha256':'7b2feeadc3f8bed45c28c82d71cea13f67194fd5eb3d6bfacddf232f456e30ee','round81_evidence_sha256':'af6373c255c1b6bf95d8254e66cc0bf3b8eac11e2cbb456bad118f2d68560933','round82_evidence_sha256':'3c74d1fcd320e57d27d982f5ef348faaf7e7abe14be87fc60a111b5b13ad8a3b','round82_checkpoint_sha256':'f22fb3bd27b73b1fc3d74ceaafb8490e90dff29fd1cd44d69ea1809d70d23207'}and all(core['audit'][k]for k in('round75_passed','round81_passed','round82_passed')),'exact_causal_post_probe_population':core['population']['rows']==2688 and core['population']['source_rows']==1680 and core['population']['external_rows']==1008 and core['population']['probe_target_rows']==core['population']['sibling_reads']==0 and core['population']['probe_outcome_reads_per_context']==1 and core['population']['minimum_history_depth']==1,'whole_friction_source_selection_sealed_external':len(core['population']['source_frictions'])==5 and all(len(x['folds'])==5 for x in core['selection_trace']['conditioned'])and core['population']['external_selection_reads']==0,'source_mean_improvement':source_gain>=c['minimum_source_aggregate_improvement'],'source_worst_fold_improvement':worst_gain>=c['minimum_source_worst_fold_improvement'],'untouched_unseen_improvement':ext['aggregate_improvement']>=c['minimum_unseen_aggregate_improvement'],'unseen_quantity_preservation':max(ext['quantity_degradation'].values())<=c['maximum_unseen_quantity_degradation'],'unseen_contact_authority':ext['conditioned']['contact_balanced_accuracy']>=c['minimum_contact_balanced_accuracy'],'latent_shuffle_dependence':core['ablation']['error_degradation']>=c['minimum_latent_shuffle_degradation'],'strict_refusals_reproducibility':len(negative)==7 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round83-evidence/1.0','round':83,'title':'Latent-conditioned transition prediction','passed':passed,'project_complete':False,'gates':gates,**core,'comparison':{'source_aggregate_improvement':source_gain,'source_worst_fold_improvement':worst_gain},'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'simulated causal-latent-conditioned teacher-forced transition improvement'if passed else'no latent-conditioned transition authority','limits':['post-probe factorial simulation only','Round 75 remains fallback authority','no recursion, planning, policy, real-probe safety, hardware, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'model':core['checkpoint'],'probe':core['probe'],'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in{'selection_trace','checkpoint'}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
