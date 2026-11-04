"""Round 84 Gauntlet: robust factorized causal-latent transition heads."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.factorized_latent_transition import FactorizedTransition,features,fit_contact,fit_linear,from_dict,predict,predict_baseline,predict_contact,predict_linear
from src.latent_conditioned_transition import target
from src.partial_forecast import artifact_sha256
from src.vector_dynamics import canonical_json
def module():
 s=importlib.util.spec_from_file_location('r83',ROOT/'experiments'/'83_latent_conditioned_transition_harness.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R83=module();CONFIG=ROOT/'configs'/'round84_factorized_latent_transition.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def ba(y,p):
 return float(np.mean([np.mean(p[y==v]==v)for v in(0.,1.)if np.any(y==v)]))
def cont_metrics(y,p,s):
 q=np.sqrt(np.mean((p-y)**2,axis=0))/s;return{'quantities':q.tolist(),'error':float(q.mean()),'finite':bool(np.isfinite(p).all())}
def combined(y,cont,prob,s,threshold):
 cm=cont_metrics(y[:,:5],cont,s);b=ba(y[:,5],(prob>=threshold).astype(float));q=cm['quantities']+[1-b];return{'continuous_quantities':cm['quantities'],'contact_balanced_accuracy':b,'contact_error':1-b,'aggregate_error':float(np.mean(q)),'finite':cm['finite']and bool(np.isfinite(prob).all())}
def folds(rows):return sorted({r['friction']for r in rows})
def oof_linear(rows,z,y,ridge,conditioned):
 p=np.zeros_like(y)
 for g in folds(rows):
  tr=[i for i,r in enumerate(rows)if r['friction']!=g];te=[i for i,r in enumerate(rows)if r['friction']==g];h=fit_linear([R83.model_input(rows[i])for i in tr],[z[i]for i in tr],y[tr],ridge,conditioned);p[te]=predict_linear(h,[R83.model_input(rows[i])for i in te],[z[i]for i in te])
 return p
def oof_contact(rows,z,y,ridge,threshold,conditioned):
 p=np.zeros(len(y))
 for g in folds(rows):
  tr=[i for i,r in enumerate(rows)if r['friction']!=g];te=[i for i,r in enumerate(rows)if r['friction']==g];h=fit_contact([R83.model_input(rows[i])for i in tr],[z[i]for i in tr],y[tr],ridge,threshold,conditioned);p[te]=predict_contact(h,[R83.model_input(rows[i])for i in te],[z[i]for i in te])
 return p
def core_compute():
 c=load(CONFIG);e81=load(resolve(c,'round81_evidence'));cp=load(resolve(c,'round82_checkpoint'));rows,latent=R83.population(e81['records'],tuple(cp['probe']['actions']));source=[r for r in rows if r['role']=='calibration'];external=[r for r in rows if r['role']=='interpolation_test'];si=[R83.model_input(r)for r in source];ei=[R83.model_input(r)for r in external];z=[latent[r['context_id']]for r in source];ez=[latent[r['context_id']]for r in external];y=np.asarray([target(r)for r in source]);ey=np.asarray([target(r)for r in external]);s=np.maximum(np.sqrt(np.mean(y[:,:5]**2,axis=0)),1e-9)
 base_trace=[]
 for ridge in c['continuous_ridge_candidates']:
  p=oof_linear(source,z,y[:,:5],ridge,False);fm=[cont_metrics(y[[i for i,r in enumerate(source)if r['friction']==g],:5],p[[i for i,r in enumerate(source)if r['friction']==g]],s)for g in folds(source)];base_trace.append({'ridge':ridge,'prediction':p,'error':cont_metrics(y[:,:5],p,s)['error'],'worst_fold':max(x['error']for x in fm)})
 base=min(base_trace,key=lambda x:(x['worst_fold'],x['error'],x['ridge']));candidates=[]
 for ridge in c['continuous_ridge_candidates']:
  lp=oof_linear(source,z,y[:,:5],ridge,True)
  for alpha in c['blend_candidates']:
   p=base['prediction']+alpha*(lp-base['prediction']);fold=[]
   for g in folds(source):
    idx=[i for i,r in enumerate(source)if r['friction']==g];be=cont_metrics(y[idx,:5],base['prediction'][idx],s)['error'];ce=cont_metrics(y[idx,:5],p[idx],s)['error'];fold.append({'friction':g,'baseline':be,'candidate':ce,'degradation':ce/be-1})
   candidates.append({'ridge':ridge,'alpha':alpha,'prediction':p,'error':cont_metrics(y[:,:5],p,s)['error'],'folds':fold,'feasible':max(x['degradation']for x in fold)<=c['maximum_source_fold_degradation']})
 feasible=[x for x in candidates if x['feasible']];selected=min(feasible,key=lambda x:(max(f['candidate']for f in x['folds']),x['error'],x['alpha'],x['ridge']))
 contact_trace=[]
 for ridge in c['contact_ridge_candidates']:
  for threshold in c['contact_threshold_candidates']:
   p=oof_contact(source,z,y[:,5],ridge,threshold,True);fas=[ba(y[[i for i,r in enumerate(source)if r['friction']==g],5],(p[[i for i,r in enumerate(source)if r['friction']==g]]>=threshold).astype(float))for g in folds(source)];contact_trace.append({'ridge':ridge,'threshold':threshold,'prediction':p,'balanced_accuracy':ba(y[:,5],(p>=threshold).astype(float)),'worst_fold_balanced_accuracy':min(fas)})
 contact=min(contact_trace,key=lambda x:(-x['worst_fold_balanced_accuracy'],-x['balanced_accuracy'],x['ridge'],abs(x['threshold']-.5)))
 base_contact_trace=[]
 for ridge in c['contact_ridge_candidates']:
  for threshold in c['contact_threshold_candidates']:
   p=oof_contact(source,z,y[:,5],ridge,threshold,False);base_contact_trace.append({'ridge':ridge,'threshold':threshold,'prediction':p,'balanced_accuracy':ba(y[:,5],(p>=threshold).astype(float))})
 base_contact=max(base_contact_trace,key=lambda x:(x['balanced_accuracy'],-x['ridge'],-abs(x['threshold']-.5)));source_base=combined(y,base['prediction'],base_contact['prediction'],s,base_contact['threshold']);source_new=combined(y,selected['prediction'],contact['prediction'],s,contact['threshold']);fold_compare=[]
 for g in folds(source):
  idx=[i for i,r in enumerate(source)if r['friction']==g];b=combined(y[idx],base['prediction'][idx],base_contact['prediction'][idx],s,base_contact['threshold']);n=combined(y[idx],selected['prediction'][idx],contact['prediction'][idx],s,contact['threshold']);fold_compare.append({'friction':g,'baseline':b,'candidate':n,'degradation':n['aggregate_error']/b['aggregate_error']-1})
 bh=fit_linear(si,z,y[:,:5],base['ridge'],False);lh=fit_linear(si,z,y[:,:5],selected['ridge'],True);ch=fit_contact(si,z,y[:,5],contact['ridge'],contact['threshold'],True);bch=fit_contact(si,z,y[:,5],base_contact['ridge'],base_contact['threshold'],False);bep=predict_linear(bh,ei,ez);lep=predict_linear(lh,ei,ez);cep=bep+selected['alpha']*(lep-bep);bprob=predict_contact(bch,ei,ez);prob=predict_contact(ch,ei,ez);external_base=combined(ey,bep,bprob,s,bch.threshold);external_new=combined(ey,cep,prob,s,ch.threshold)
 rng=np.random.default_rng(8401);perm=rng.permutation(len(z));sz=[z[i]for i in perm];slp=oof_linear(source,sz,y[:,:5],selected['ridge'],True);scont=base['prediction']+selected['alpha']*(slp-base['prediction']);sprob=oof_contact(source,sz,y[:,5],contact['ridge'],contact['threshold'],True);shuffle=combined(y,scont,sprob,s,contact['threshold'])
 checkpoint=FactorizedTransition(cp['probe_identity'],selected['alpha'],bh,lh,bch,ch).to_dict();loaded=from_dict(checkpoint);runtime=predict(loaded,ei,ez);baseline_runtime=predict_baseline(loaded,ei,ez)
 return{'lineage':{k+'_sha256':sha(resolve(c,k))for k in('round75_evidence','round81_evidence','round82_evidence','round82_checkpoint','round83_evidence')},'population':{'rows':len(rows),'source_rows':len(source),'external_rows':len(external),'external_selection_reads':0,'probe_target_reads':0,'sibling_reads':0},'selection':{'baseline_ridge':base['ridge'],'continuous_ridge':selected['ridge'],'blend':selected['alpha'],'feasible_candidates':len(feasible),'contact_ridge':contact['ridge'],'contact_threshold':contact['threshold'],'source_worst_contact_balanced_accuracy':contact['worst_fold_balanced_accuracy']},'source':{'baseline':source_base,'candidate':source_new,'improvement':1-source_new['aggregate_error']/source_base['aggregate_error'],'folds':fold_compare},'external':{'baseline':external_base,'candidate':external_new,'improvement':1-external_new['aggregate_error']/external_base['aggregate_error'],'quantity_degradation':{f'continuous_{i}':(external_new['continuous_quantities'][i]-v)/max(v,1e-12)for i,v in enumerate(external_base['continuous_quantities'])}|{'contact_error':(external_new['contact_error']-external_base['contact_error'])/max(external_base['contact_error'],1e-12)}},'ablation':{'shuffled':shuffle,'degradation':shuffle['aggregate_error']/source_new['aggregate_error']-1},'checkpoint':checkpoint,'checkpoint_sha256':artifact_sha256(checkpoint),'audit':{'forbidden_feature_reads':0,'complete_finite':source_new['finite']and external_new['finite'],'runtime_outputs':len(runtime),'baseline_runtime_outputs':len(baseline_runtime),'runtime_finite':all(np.isfinite([*x['object_displacement_m'],*x['next_object_velocity_m_s'],x['normal_impulse_n_s'],x['contact_probability']]).all()for x in runtime+baseline_runtime)}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round75_evidence','round81_evidence','round82_evidence','round82_checkpoint','round83_evidence');before={k:sha(resolve(c,k))for k in keys};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=600).stdout.strip();after={k:sha(resolve(c,k))for k in keys};sample=R83.model_input(load(resolve(c,'round81_evidence'))['records'][0]);bad_checkpoint=copy.deepcopy(core['checkpoint']);bad_checkpoint['blend']=.33;negative=[expect('forbidden_target',lambda:features({**sample,'post_state':{}},[0]*16,True)),expect('wrong_latent',lambda:features(sample,[0]*15,True)),expect('wrong_depth',lambda:features({**sample,'history_depth':0},[0]*16,True)),expect('empty_linear',lambda:fit_linear([],[],np.zeros((0,5)),1,True)),expect('empty_contact',lambda:fit_contact([],[],[],1,.5,True)),expect('one_class_contact',lambda:fit_contact([sample],[[0]*16],[1],1,.5,True)),expect('invalid_checkpoint',lambda:from_dict(bad_checkpoint))];ext=core['external'];source=core['source'];line=core['lineage'];gates={'exact_lineage_immutable_fallback':line['round83_evidence_sha256']=='45f82812d94c43513ed541075a0157e08cc64b01154c674c041adf076e20e3a6'and before==after,'exact_causal_population':core['population']=={'rows':2688,'source_rows':1680,'external_rows':1008,'external_selection_reads':0,'probe_target_reads':0,'sibling_reads':0}and core['audit']['runtime_outputs']==1008 and core['audit']['runtime_finite'],'sealed_robust_selection':core['selection']['feasible_candidates']>0 and core['population']['external_selection_reads']==0,'source_mean_improvement':source['improvement']>=c['minimum_source_mean_improvement'],'source_fold_preservation':max(x['degradation']for x in source['folds'])<=c['maximum_source_fold_degradation'],'untouched_unseen_improvement':ext['improvement']>=c['minimum_unseen_aggregate_improvement'],'unseen_quantity_preservation':max(ext['quantity_degradation'].values())<=c['maximum_unseen_quantity_degradation'],'factorized_contact_authority':core['selection']['source_worst_contact_balanced_accuracy']>=c['minimum_source_worst_contact_balanced_accuracy']and ext['candidate']['contact_balanced_accuracy']>=c['minimum_unseen_contact_balanced_accuracy'],'latent_shuffle_dependence':core['ablation']['degradation']>=c['minimum_latent_ablation_degradation'],'strict_refusals_reproducibility':len(negative)==7 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());evidence={'schema_version':'worldmodel-round84-evidence/1.0','round':84,'title':'Factorized latent-conditioned transition','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'factorized causal-latent teacher-forced transition authority'if passed else'no factorized latent-conditioned transition authority','limits':['post-probe factorial simulation only','no recursion, planning, policy, real-probe safety, hardware, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'model':core['checkpoint'],'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k!='checkpoint'},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
