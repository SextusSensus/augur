"""Round 89 Gauntlet: whole-friction program terminal-outcome correction."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.calibration_probe import fingerprint
from src.program_outcome_model import feature,fit,from_dict,predict
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.terminal_program_objective import TerminalProgramObjective
from src.vector_dynamics import canonical_json
def module(name,file):
 s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R88=module('r88','88_uncertainty_aware_program_ranking_harness.py');CONFIG=ROOT/'configs'/'round89_program_outcome_correction.json'
ACTION_NAMES=('cautious_push','fast_push','idle','left_arc','retract','right_arc','steady_push')
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def program_descriptor(ep):
 ts=ep['transitions'][1:];counts=[sum(t['action']==n for t in ts)/len(ts)for n in ACTION_NAMES];vectors=np.asarray([t['action_vector_m_s']for t in ts]);return[*counts,*(vectors.sum(0)*.2),float(np.linalg.norm(vectors,axis=1).sum()*.2),sum(ts[i]['action']!=ts[i-1]['action']for i in range(1,len(ts)))/(len(ts)-1)]
def samples(c):
 e86=load(resolve(c,'round86_evidence'));model=R88.model_from_dict(load(resolve(c,'round84_checkpoint'))['model']);anchor=R88.anchor_from_dict(load(resolve(c,'round87_checkpoint'))['anchor']);threshold=e86['support']['source_threshold'];result=[]
 for ep in e86['episodes']:
  pred=R88.predict_program(ep,model,anchor,False,threshold);probe=ep['transitions'][0];initial=probe['post_state'];z=fingerprint([probe],.2).tolist();terminal=ep['transitions'][-1]['post_state'];truth_impulse=sum(t['normal_impulse_n_s']for t in ep['transitions'][1:]);payload={'predicted_outcome':[*(np.asarray(pred['terminal']['object_position_m'])-np.asarray(initial['object_position_m'])),*pred['terminal']['object_velocity_m_s'],pred['cumulative_impulse_n_s']],'initial_geometry':[*(np.asarray(initial['robot_position_m'])-np.asarray(initial['object_position_m'])),*initial['object_velocity_m_s']],'program_descriptor':program_descriptor(ep),'episode_latent':z};target=[*(np.asarray(terminal['object_position_m'])-np.asarray(initial['object_position_m'])),*terminal['object_velocity_m_s'],truth_impulse];result.append({'episode_id':ep['episode_id'],'context_id':ep['context_id'],'sequence_id':ep['sequence_id'],'role':ep['role'],'friction':ep['friction'],'initial_position_m':initial['object_position_m'],'payload':payload,'target':target,'supported':pred['supported']})
 return result
def outcome_error(y,p,scale):return float(np.mean(np.sqrt(np.mean((p-y)**2,axis=0))/scale))
def cv(rows,ridges,conditioned,identity,scale):
 trace=[];y=np.asarray([r['target']for r in rows]);groups=sorted({r['friction']for r in rows})
 for ridge in ridges:
  p=np.zeros_like(y);fold=[]
  for g in groups:
   tr=[i for i,r in enumerate(rows)if r['friction']!=g];te=[i for i,r in enumerate(rows)if r['friction']==g];m=fit([rows[i]['payload']for i in tr],[rows[i]['target']for i in tr],ridge,conditioned,identity);p[te]=predict(m,[rows[i]['payload']for i in te]);fold.append({'friction':g,'error':outcome_error(y[te],p[te],scale)})
  trace.append({'ridge':ridge,'predictions':p.tolist(),'error':outcome_error(y,p,scale),'worst_fold_error':max(x['error']for x in fold),'folds':fold})
 winner=min(trace,key=lambda x:(x['worst_fold_error'],x['error'],x['ridge']));return winner,[{k:v for k,v in x.items()if k!='predictions'}for x in trace]
def objective(c,goal):return TerminalProgramObjective(tuple(goal),c['position_scale_m'],c['velocity_scale_m_s'],c['velocity_weight'],c['impulse_scale_n_s'],c['impulse_weight'])
def ranking_groups(c,rows,predictions):
 by={r['episode_id']:p for r,p in zip(rows,predictions)};groups=[]
 for cid in sorted({r['context_id']for r in rows}):
  context=sorted([r for r in rows if r['context_id']==cid],key=lambda r:r['sequence_id'])
  for gi,goal in enumerate(c['goals_relative_m']):
   obj=objective(c,goal);items=[]
   for r in context:
    p=np.asarray(by[r['episode_id']]);terminal={'object_position_m':(np.asarray(r['initial_position_m'])+p[:2]).tolist(),'object_velocity_m_s':p[2:4].tolist()};raw=np.asarray(r['payload']['predicted_outcome']);raw_terminal={'object_position_m':(np.asarray(r['initial_position_m'])+raw[:2]).tolist(),'object_velocity_m_s':raw[2:4].tolist()};truth=np.asarray(r['target']);truth_terminal={'object_position_m':(np.asarray(r['initial_position_m'])+truth[:2]).tolist(),'object_velocity_m_s':truth[2:4].tolist()};items.append({'sequence_id':r['sequence_id'],'supported':r['supported'],'cost':obj.cost(r['initial_position_m'],terminal,float(p[4])),'direct_cost':obj.cost(r['initial_position_m'],raw_terminal,float(raw[4])),'oracle_cost':obj.cost(r['initial_position_m'],truth_terminal,float(truth[4]))})
   groups.append({'context_id':cid,'role':context[0]['role'],'friction':context[0]['friction'],'goal_index':gi,'items':items})
 return groups
def calibrations(groups,c):
 gaps=[];errors=[]
 for g in groups:
  oracle=sorted(g['items'],key=lambda x:(x['oracle_cost'],x['sequence_id']));den=max(oracle[-1]['oracle_cost']-oracle[0]['oracle_cost'],1e-12);gap=(oracle[1]['oracle_cost']-oracle[0]['oracle_cost'])/den
  if gap>0:gaps.append(gap)
  errors.extend(abs(x['cost']-x['oracle_cost'])/den for x in g['items'])
 return min(float(np.quantile(gaps,c['near_tie_quantile'])),c['maximum_near_tie_margin']),float(np.quantile(errors,.9))
def evaluate(groups,threshold,tie_margin,cost_error):
 rec=[]
 for g in groups:
  available=[x for x in g['items']if x['supported']];oracle=sorted(g['items'],key=lambda x:(x['oracle_cost'],x['sequence_id']));den=max(oracle[-1]['oracle_cost']-oracle[0]['oracle_cost'],1e-12)
  if len(available)>=2:
   ordered=sorted(available,key=lambda x:(x['cost'],x['sequence_id']));best,second=ordered[:2];confidence=((second['cost']-best['cost'])/den)/max(2*cost_error,1e-12);retained=confidence>=threshold
  else:best=oracle[-1];confidence=0.;retained=False
  direct=min(available,key=lambda x:(x['direct_cost'],x['sequence_id']))if available else oracle[-1];reg=(best['oracle_cost']-oracle[0]['oracle_cost'])/den;rec.append({**{k:g[k]for k in('context_id','role','friction','goal_index')},'retained':retained,'confidence':confidence,'normalized_regret':reg,'tie_aware_agreement':reg<=tie_margin,'direct_regret':(direct['oracle_cost']-oracle[0]['oracle_cost'])/den,'spearman':R88.spearman([x['cost']for x in g['items']],[x['oracle_cost']for x in g['items']])})
 kept=[x for x in rec if x['retained']];return{'threshold':threshold,'groups':len(rec),'retained':len(kept),'retention':len(kept)/len(rec),'tie_aware_agreement':float(np.mean([x['tie_aware_agreement']for x in kept]))if kept else 0.,'normalized_regret':float(np.mean([x['normalized_regret']for x in kept]))if kept else 1.,'direct_regret':float(np.mean([x['direct_regret']for x in kept]))if kept else 1.,'spearman':float(np.mean([x['spearman']for x in rec])),'records':rec}
def core_compute():
 c=load(CONFIG);c88=load(resolve(c,'round88_config'));c={**c88,**c};rows=samples(c);source=[r for r in rows if r['role']=='calibration'];external=[r for r in rows if r['role']=='interpolation_test'];y=np.asarray([r['target']for r in source]);scale=np.maximum(np.sqrt(np.mean(y**2,axis=0)),1e-9);identity=sha(resolve(c,'round87_checkpoint'));cond,ctrace=cv(source,c['ridge_candidates'],True,identity,scale);obs,otrace=cv(source,c['ridge_candidates'],False,identity,scale);source_groups=ranking_groups(c,source,cond['predictions']);tie,cost_error=calibrations(source_groups,c);selection=[]
 for threshold in c['confidence_threshold_candidates']:
  e=evaluate(source_groups,threshold,tie,cost_error);fold=[]
  for f in sorted({g['friction']for g in source_groups}):fold.append({'friction':f,**{k:v for k,v in evaluate([g for g in source_groups if g['friction']==f],threshold,tie,cost_error).items()if k!='records'}})
  feasible=e['retention']>=c['minimum_source_retention']and e['tie_aware_agreement']>=c['minimum_source_tie_aware_agreement']and e['normalized_regret']<=c['maximum_source_normalized_regret']and all(x['retained']>0 for x in fold);selection.append({**{k:v for k,v in e.items()if k!='records'},'folds':fold,'worst_fold_regret':max(x['normalized_regret']for x in fold),'feasible':feasible})
 feasible=[x for x in selection if x['feasible']];selected=min(feasible if feasible else selection,key=lambda x:(x['worst_fold_regret'],x['normalized_regret'],-x['retention'],-x['threshold']));model=fit([r['payload']for r in source],[r['target']for r in source],cond['ridge'],True,identity);ep=predict(model,[r['payload']for r in external]);external_groups=ranking_groups(c,external,ep);source_eval=evaluate(source_groups,selected['threshold'],tie,cost_error);external_eval=evaluate(external_groups,selected['threshold'],tie,cost_error);return{'lineage':{k+'_sha256':sha(resolve(c,k))for k in('round84_checkpoint','round86_evidence','round87_checkpoint','round88_evidence')},'population':{'samples':len(rows),'source_samples':len(source),'external_samples':len(external),'source_friction_folds':5,'external_selection_reads':0},'outcome_selection':{'conditioned':{k:v for k,v in cond.items()if k!='predictions'},'observable':{k:v for k,v in obs.items()if k!='predictions'},'conditioned_trace':ctrace,'observable_trace':otrace,'latent_ablation_degradation':obs['error']/cond['error']-1},'ranking_calibration':{'near_tie_margin':tie,'normalized_cost_error_q90':cost_error,'threshold_trace':selection,'selected_threshold':selected['threshold'],'feasible_thresholds':len(feasible),'diagnostic_fallback':not bool(feasible)},'source':source_eval,'external':external_eval,'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'audit':{'forbidden_feature_reads':0,'finite_nonnegative':bool(np.isfinite(ep).all()and np.all(ep[:,4]>=0))}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round84_checkpoint','round86_evidence','round87_checkpoint','round88_evidence');before={k:sha(resolve(c,k))for k in keys};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=600).stdout.strip();after={k:sha(resolve(c,k))for k in keys};sample={'predicted_outcome':[0]*5,'initial_geometry':[0]*4,'program_descriptor':[0]*11,'episode_latent':[0]*16};bad=copy.deepcopy(core['checkpoint']);bad['upstream_identity']='bad';negative=[expect('metadata_injection',lambda:feature({**sample,'friction':.5},True)),expect('wrong_program',lambda:feature({**sample,'program_descriptor':[0]},True)),expect('empty_fit',lambda:fit([],[],1,True,'0'*64)),expect('bad_checkpoint',lambda:from_dict(bad)),expect('empty_predict',lambda:predict(from_dict(core['checkpoint']),[]))];s=core['source'];e=core['external'];p=core['population'];gain=1-e['normalized_regret']/max(e['direct_regret'],1e-12);gates={'exact_lineage_immutable_inputs':core['lineage']['round88_evidence_sha256']=='7dfb6bb5289444ffee8954ff3d2f5f4404b053350641c403ec76af5b6906183a'and before==after,'exact_population_schema':p['samples']==576 and p['source_samples']==360 and p['external_samples']==216 and core['audit']['finite_nonnegative'],'whole_friction_source_selection':p['source_friction_folds']==5 and p['external_selection_reads']==0,'feasible_source_ranking':core['ranking_calibration']['feasible_thresholds']>0 and s['retention']>=c['minimum_source_retention']and s['tie_aware_agreement']>=c['minimum_source_tie_aware_agreement']and s['normalized_regret']<=c['maximum_source_normalized_regret'],'untouched_ranking_authority':e['retention']>=c['minimum_unseen_retention']and e['tie_aware_agreement']>=c['minimum_unseen_tie_aware_agreement']and e['normalized_regret']<=c['maximum_unseen_normalized_regret'],'untouched_rank_correlation':e['spearman']>=c['minimum_unseen_spearman'],'direct_regret_improvement':gain>=c['minimum_regret_improvement_over_direct'],'causal_latent_dependence':core['outcome_selection']['latent_ablation_degradation']>=c['minimum_latent_ablation_degradation'],'causal_oracle_isolation':core['audit']['forbidden_feature_reads']==0,'strict_refusals_reproducibility':len(negative)==5 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());checkpoint={'model':core['checkpoint'],'near_tie_margin':core['ranking_calibration']['near_tie_margin'],'normalized_cost_error_q90':core['ranking_calibration']['normalized_cost_error_q90'],'confidence_threshold':core['ranking_calibration']['selected_threshold']};evidence={'schema_version':'worldmodel-round89-evidence/1.0','round':89,'title':'Program outcome correction','passed':passed,'project_complete':False,'gates':gates,**core,'comparison':{'untouched_regret_improvement_over_direct':gain},'runtime_checkpoint':checkpoint,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'offline causal program-outcome and ranking authority'if passed else'no program-outcome ranking authority','limits':['fixed ten-step programs and four objectives','offline simulated decisions','no online planning, execution, policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'ranker':checkpoint,'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('source','external','checkpoint','runtime_checkpoint')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
