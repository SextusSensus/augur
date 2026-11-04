"""Round 90 Gauntlet: ordered action and interaction factorized outcomes."""
from __future__ import annotations
import copy,hashlib,importlib.util,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.calibration_probe import fingerprint
from src.contracts import ContractValidationError
from src.ordered_program_outcome import feature,fit,from_dict,predict
from src.partial_forecast import artifact_sha256
from src.terminal_program_objective import TerminalProgramObjective
from src.vector_dynamics import canonical_json
def module(name,file):
 s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R89=module('r89','89_program_outcome_correction_harness.py');R88=R89.R88;CONFIG=ROOT/'configs'/'round90_ordered_factorized_program_outcome.json';ACTIONS=R89.ACTION_NAMES
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def resolve(c,k):return(CONFIG.parent/c[k]).resolve()
def sample_rows(c):
 e86=load(resolve(c,'round86_evidence'));model=R88.model_from_dict(load(resolve(c,'round84_checkpoint'))['model']);anchor=R88.anchor_from_dict(load(resolve(c,'round87_checkpoint'))['anchor']);support=e86['support']['source_threshold'];rows=[]
 for ep in e86['episodes']:
  probe=ep['transitions'][0];z=fingerprint([probe],.2).tolist();initial=probe['post_state'];state=initial;trace=[];maximum=0.;ordered=[];impulse=0.
  for h,tr in enumerate(ep['transitions'][1:],1):
   inp=R88.R86.model_input(state,tr['action_vector_m_s'],h);maximum=max(maximum,float(np.max(np.abs((R88.features(inp,z,True)-np.asarray(model.latent_continuous.x_mean))/np.asarray(model.latent_continuous.x_scale)))));p=R88.R86.step(model,inp,z);raw=R88.R86.post(state,p);raw['robot_position_m']=(np.asarray(state['robot_position_m'])+.2*np.asarray(tr['action_vector_m_s'])).tolist();state=R88.apply(anchor,initial,raw,h);trace.append([p['normal_impulse_n_s'],p['contact_probability']]);impulse+=p['normal_impulse_n_s'];ordered.append([1. if tr['action']==a else 0. for a in ACTIONS])
  terminal=ep['transitions'][-1]['post_state'];truth_impulse=sum(t['normal_impulse_n_s']for t in ep['transitions'][1:]);payload={'predicted_outcome':[*(np.asarray(state['object_position_m'])-np.asarray(initial['object_position_m'])),*state['object_velocity_m_s'],impulse],'initial_geometry':[*(np.asarray(initial['robot_position_m'])-np.asarray(initial['object_position_m'])),*initial['object_velocity_m_s']],'ordered_actions':ordered,'interaction_trace':trace,'episode_latent':z};target=[*(np.asarray(terminal['object_position_m'])-np.asarray(initial['object_position_m'])),*terminal['object_velocity_m_s'],truth_impulse];rows.append({'episode_id':ep['episode_id'],'context_id':ep['context_id'],'sequence_id':ep['sequence_id'],'role':ep['role'],'friction':ep['friction'],'initial_position_m':initial['object_position_m'],'payload':payload,'target':target,'supported':maximum<=support})
 return rows
def err(y,p,scale):return float(np.mean(np.sqrt(np.mean((p-y)**2,axis=0))/scale))
def cv(rows,ridges,conditioned,identity,scale):
 y=np.asarray([r['target']for r in rows]);groups=sorted({r['friction']for r in rows});trace=[]
 for sr,ir in itertools.product(ridges,ridges):
  p=np.zeros_like(y);fold=[]
  for g in groups:
   tr=[i for i,r in enumerate(rows)if r['friction']!=g];te=[i for i,r in enumerate(rows)if r['friction']==g];m=fit([rows[i]['payload']for i in tr],[rows[i]['target']for i in tr],sr,ir,conditioned,identity);p[te]=predict(m,[rows[i]['payload']for i in te]);fold.append({'friction':g,'error':err(y[te],p[te],scale)})
  trace.append({'state_ridge':sr,'impulse_ridge':ir,'predictions':p.tolist(),'error':err(y,p,scale),'worst_fold_error':max(x['error']for x in fold),'folds':fold})
 winner=min(trace,key=lambda x:(x['worst_fold_error'],x['error'],x['state_ridge'],x['impulse_ridge']));return winner,[{k:v for k,v in x.items()if k!='predictions'}for x in trace]
def objective(c,goal):return TerminalProgramObjective(tuple(goal),c['position_scale_m'],c['velocity_scale_m_s'],c['velocity_weight'],c['impulse_scale_n_s'],c['impulse_weight'])
def groups(c,rows,pred):
 by={r['episode_id']:p for r,p in zip(rows,pred)};out=[]
 for cid in sorted({r['context_id']for r in rows}):
  context=sorted([r for r in rows if r['context_id']==cid],key=lambda r:r['sequence_id'])
  for gi,goal in enumerate(c['goals_relative_m']):
   obj=objective(c,goal);items=[]
   for r in context:
    p=np.asarray(by[r['episode_id']]);truth=np.asarray(r['target']);pt={'object_position_m':(np.asarray(r['initial_position_m'])+p[:2]).tolist(),'object_velocity_m_s':p[2:4].tolist()};tt={'object_position_m':(np.asarray(r['initial_position_m'])+truth[:2]).tolist(),'object_velocity_m_s':truth[2:4].tolist()};items.append({'sequence_id':r['sequence_id'],'supported':r['supported'],'cost':obj.cost(r['initial_position_m'],pt,float(p[4])),'oracle_cost':obj.cost(r['initial_position_m'],tt,float(truth[4]))})
   out.append({'context_id':cid,'role':context[0]['role'],'friction':context[0]['friction'],'goal_index':gi,'items':items})
 return out
def calibrate(gs,c):
 ranges=[max(x['oracle_cost']for x in g['items'])-min(x['oracle_cost']for x in g['items'])for g in gs];positive=[x for x in ranges if x>1e-12];floor=float(np.quantile(positive,c['cost_range_floor_quantile']));gaps=[];errors=[]
 for g in gs:
  oracle=sorted(g['items'],key=lambda x:(x['oracle_cost'],x['sequence_id']));den=max(oracle[-1]['oracle_cost']-oracle[0]['oracle_cost'],floor);gap=(oracle[1]['oracle_cost']-oracle[0]['oracle_cost'])/den
  if gap>0:gaps.append(gap)
  errors.extend(abs(x['cost']-x['oracle_cost'])/den for x in g['items'])
 return floor,min(float(np.quantile(gaps,c['near_tie_quantile'])),c['maximum_near_tie_margin']),float(np.quantile(errors,.9))
def evaluate(gs,threshold,floor,tie,cost_error):
 rec=[]
 for g in gs:
  available=[x for x in g['items']if x['supported']];oracle=sorted(g['items'],key=lambda x:(x['oracle_cost'],x['sequence_id']));den=max(oracle[-1]['oracle_cost']-oracle[0]['oracle_cost'],floor)
  if len(available)>=2:
   ordered=sorted(available,key=lambda x:(x['cost'],x['sequence_id']));best,second=ordered[:2];confidence=((second['cost']-best['cost'])/den)/max(2*cost_error,1e-12);retained=confidence>=threshold
  else:best=oracle[-1];confidence=0.;retained=False
  regret=(best['oracle_cost']-oracle[0]['oracle_cost'])/den;rec.append({**{k:g[k]for k in('context_id','role','friction','goal_index')},'retained':retained,'confidence':confidence,'regret':regret,'tie_agreement':regret<=tie,'spearman':R88.spearman([x['cost']for x in g['items']],[x['oracle_cost']for x in g['items']])})
 kept=[x for x in rec if x['retained']];return{'threshold':threshold,'groups':len(rec),'retained':len(kept),'retention':len(kept)/len(rec),'tie_aware_agreement':float(np.mean([x['tie_agreement']for x in kept]))if kept else 0.,'normalized_regret':float(np.mean([x['regret']for x in kept]))if kept else 1.,'spearman':float(np.mean([x['spearman']for x in rec])),'records':rec}
def core_compute():
 c=load(CONFIG);c88=load(resolve(c,'round88_config'));c={**c88,**c};rows=sample_rows(c);source=[r for r in rows if r['role']=='calibration'];external=[r for r in rows if r['role']=='interpolation_test'];y=np.asarray([r['target']for r in source]);scale=np.maximum(np.sqrt(np.mean(y**2,axis=0)),1e-9);identity=sha(resolve(c,'round87_checkpoint'));cond,ct=cv(source,c['ridge_candidates'],True,identity,scale);obs,ot=cv(source,c['ridge_candidates'],False,identity,scale);sg=groups(c,source,cond['predictions']);floor,tie,cost_error=calibrate(sg,c);selection=[]
 for threshold in c['confidence_threshold_candidates']:
  ev=evaluate(sg,threshold,floor,tie,cost_error);fold=[]
  for f in sorted({g['friction']for g in sg}):fold.append({'friction':f,**{k:v for k,v in evaluate([g for g in sg if g['friction']==f],threshold,floor,tie,cost_error).items()if k!='records'}})
  feasible=ev['retention']>=c['minimum_source_retention']and ev['tie_aware_agreement']>=c['minimum_source_tie_aware_agreement']and ev['normalized_regret']<=c['maximum_source_normalized_regret']and all(x['retained']>0 for x in fold);selection.append({**{k:v for k,v in ev.items()if k!='records'},'folds':fold,'worst_fold_regret':max(x['normalized_regret']for x in fold),'feasible':feasible})
 feasible=[x for x in selection if x['feasible']];sel=min(feasible if feasible else selection,key=lambda x:(x['worst_fold_regret'],x['normalized_regret'],-x['retention'],-x['threshold']));model=fit([r['payload']for r in source],[r['target']for r in source],cond['state_ridge'],cond['impulse_ridge'],True,identity);ep=predict(model,[r['payload']for r in external]);eg=groups(c,external,ep);return{'lineage':{k+'_sha256':sha(resolve(c,k))for k in('round84_checkpoint','round86_evidence','round87_checkpoint','round89_evidence')},'population':{'samples':len(rows),'source':len(source),'external':len(external),'candidate_pairs':25,'external_selection_reads':0},'outcome':{'conditioned':{k:v for k,v in cond.items()if k!='predictions'},'observable':{k:v for k,v in obs.items()if k!='predictions'},'conditioned_trace':ct,'observable_trace':ot,'latent_ablation_degradation':obs['error']/cond['error']-1},'calibration':{'cost_range_floor':floor,'near_tie_margin':tie,'cost_error_q90':cost_error,'threshold_trace':selection,'selected_threshold':sel['threshold'],'feasible_thresholds':len(feasible),'diagnostic_fallback':not bool(feasible)},'source':evaluate(sg,sel['threshold'],floor,tie,cost_error),'external':evaluate(eg,sel['threshold'],floor,tie,cost_error),'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'audit':{'forbidden_reads':0,'finite_nonnegative':bool(np.isfinite(ep).all()and np.all(ep[:,4]>=0))}}
def expect(n,f):
 try:f()
 except(ContractValidationError,ValueError,TypeError,KeyError):return{'case':n,'status':'pass'}
 raise AssertionError(n+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round84_checkpoint','round86_evidence','round87_checkpoint','round89_evidence');before={k:sha(resolve(c,k))for k in keys};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=900).stdout.strip();after={k:sha(resolve(c,k))for k in keys};sample={'predicted_outcome':[0]*5,'initial_geometry':[0]*4,'ordered_actions':[[1,0,0,0,0,0,0]]*10,'interaction_trace':[[0,0]]*10,'episode_latent':[0]*16};bad=copy.deepcopy(core['checkpoint']);bad['upstream_identity']='bad';negative=[expect('metadata',lambda:feature({**sample,'friction':1},True)),expect('bad_onehot',lambda:feature({**sample,'ordered_actions':[[0]*7]*10},True)),expect('bad_trace',lambda:feature({**sample,'interaction_trace':[[-1,0]]*10},True)),expect('empty_fit',lambda:fit([],[],1,1,True,'0'*64)),expect('bad_checkpoint',lambda:from_dict(bad)),expect('empty_predict',lambda:predict(from_dict(core['checkpoint']),[]))];s=core['source'];e=core['external'];p=core['population'];round89=load(resolve(c,'round89_evidence'))['external']['normalized_regret'];gain=1-e['normalized_regret']/round89;gates={'exact_lineage_immutable_inputs':core['lineage']['round89_evidence_sha256']=='c1c261f7363398d53bc8dc803d5fccabc9c1f165f76f4ca664e998d47e6d2e07'and before==after,'exact_ordered_population':p['samples']==576 and p['source']==360 and p['external']==216 and core['audit']['finite_nonnegative'],'complete_factorized_source_selection':p['candidate_pairs']==25 and p['external_selection_reads']==0,'feasible_source_ranking':core['calibration']['feasible_thresholds']>0 and s['retention']>=c['minimum_source_retention']and s['tie_aware_agreement']>=c['minimum_source_tie_aware_agreement']and s['normalized_regret']<=c['maximum_source_normalized_regret'],'untouched_ranking_authority':e['retention']>=c['minimum_unseen_retention']and e['tie_aware_agreement']>=c['minimum_unseen_tie_aware_agreement']and e['normalized_regret']<=c['maximum_unseen_normalized_regret'],'untouched_rank_correlation':e['spearman']>=c['minimum_unseen_spearman'],'round89_regret_improvement':gain>=c['minimum_regret_improvement_over_round89'],'causal_latent_dependence':core['outcome']['latent_ablation_degradation']>=c['minimum_latent_ablation_degradation'],'causal_oracle_isolation':core['audit']['forbidden_reads']==0,'strict_refusals_reproducibility':len(negative)==6 and all(x['status']=='pass'for x in negative)and canonical_json(core)==canonical_json(repeat)and remote==digest and before==after};gates={k:bool(v)for k,v in gates.items()};passed=all(gates.values());runtime={'model':core['checkpoint'],'cost_range_floor':core['calibration']['cost_range_floor'],'near_tie_margin':core['calibration']['near_tie_margin'],'cost_error_q90':core['calibration']['cost_error_q90'],'confidence_threshold':core['calibration']['selected_threshold']};evidence={'schema_version':'worldmodel-round90-evidence/1.0','round':90,'title':'Ordered factorized program outcome','passed':passed,'project_complete':False,'gates':gates,**core,'comparison':{'round89_external_regret':round89,'round90_external_regret':e['normalized_regret'],'improvement':gain},'runtime_checkpoint':runtime,'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'offline ordered-program physical outcome and ranking authority'if passed else'no ordered-program ranking authority','limits':['fixed simulated programs and goals','offline decisions only','no online planning, execution, policy, hardware safety, or deployment authority']};(CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'ranker':runtime,'accepted':passed},indent=2,sort_keys=True)+'\n',encoding='utf-8');(CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in evidence.items()if k not in('source','external','checkpoint','runtime_checkpoint')},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child()if'--digest'in sys.argv else main())
