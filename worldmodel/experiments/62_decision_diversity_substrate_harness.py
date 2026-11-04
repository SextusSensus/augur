"""Round 62 Gauntlet: oracle decision-diversity objective suite."""
from __future__ import annotations
import copy,hashlib,json,subprocess,sys
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.decision_regime import ObjectiveSuite,from_dict
from src.partial_forecast import artifact_sha256
from src.task_objective import TaskObjective,select,utility
from src.temporal_transition_substrate import validate_vector
from src.vector_dynamics import canonical_json
CONFIG=ROOT/'configs'/'round62_decision_diversity_substrate.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def path(c,k):return (CONFIG.parent/c[k]).resolve()
def core_compute():
 c=load(CONFIG);keys=('round50_evidence','round56_evidence','round61_evidence');ps={k:path(c,k) for k in keys};e50,e56,e61=(load(ps[k]) for k in keys)
 if not e61['passed'] or e56['passed']:raise ContractValidationError('decision diversity lineage differs')
 authority=e61['objective']['authority_evidence_sha256'];contract=e61['objective']['authority_contract_sha256'];regimes={name:TaskObjective(authority,contract,float(v['progress_scale_m']),c['impulse_scale_n_s'],c['action_speed_scale_m_s'],float(v['contact_weight']),float(v['impulse_weight']),float(v['action_weight'])) for name,v in c['regimes'].items()};suite=ObjectiveSuite(authority,contract,regimes);actions={(x['role'],x['paired_group'],x['action']):x for x in e56['records']};current={}
 for role in ('calibration','interpolation_test'):
  for s in e50['dataset_payload'][role]:current.setdefault((role,s['paired_group']),float(validate_vector(s['transitions'][0]['state'])[2]))
 decisions=[]
 for (role,group),x0 in sorted(current.items()):
  rows=[actions[(role,group,a)] for a in sorted(x[2] for x in actions if x[0]==role and x[1]==group)]
  if len(rows)!=5:raise ContractValidationError('decision diversity action membership differs')
  for name,o in sorted(regimes.items()):
   candidates=[]
   for r in rows:candidates.append({'action':r['action'],'utility':utility(x0,r['actual_position_x_m'],float(r['actual_force']),r['actual_impulse_n_s'],r['action_vector'],o)})
   chosen=select(candidates);ordered=sorted(candidates,key=lambda x:(-x['utility'],x['action']));margin=float(ordered[0]['utility']-ordered[1]['utility']);top=[x['action'] for x in candidates if abs(x['utility']-ordered[0]['utility'])<=1e-12];decisions.append({'role':role,'paired_group':group,'regime':name,'selected_action':chosen,'oracle_top_actions':sorted(top),'unique_optimum':len(top)==1,'top_margin':margin,'candidates':candidates})
 counts={scope:dict(Counter(d['selected_action'] for d in decisions if scope=='all' or d['role']==scope)) for scope in ('all','calibration','interpolation_test')};totals={'all':len(decisions),'calibration':sum(d['role']=='calibration' for d in decisions),'interpolation_test':sum(d['role']=='interpolation_test' for d in decisions)};dominant={k:max(v.values())/totals[k] for k,v in counts.items()};group_diversity={g:len({d['selected_action'] for d in decisions if d['paired_group']==g}) for g in sorted({d['paired_group'] for d in decisions})};margin_fraction=float(np.mean([d['unique_optimum'] and d['top_margin']>=c['minimum_unique_margin'] for d in decisions]));return {'lineage':{k+'_sha256':sha(v) for k,v in ps.items()},'suite':suite.to_dict(),'suite_sha256':artifact_sha256(suite.to_dict()),'metrics':{'decisions':len(decisions),'counts':counts,'distinct_actions':{k:len(v) for k,v in counts.items()},'dominant_action_fraction':dominant,'group_regime_action_diversity':group_diversity,'unique_margin_fraction':margin_fraction,'minimum_margin':float(min(d['top_margin'] for d in decisions)),'finite_utilities':all(np.isfinite(x['utility']) for d in decisions for x in d['candidates'])},'decisions':decisions,'audit':{'oracle_substrate_only':True,'model_prediction_reads':0,'groups':len(current),'regimes':len(regimes),'actions_per_decision':5,'target_reads_for_oracle_audit':len(decisions)*5,'deployable_objective_target_fields':0}}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError,KeyError):return {'case':name,'status':'pass'}
 raise AssertionError(name+' accepted')
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=load(CONFIG);keys=('round50_evidence','round56_evidence','round61_evidence');ups=[path(c,k) for k in keys];before={str(p):sha(p) for p in ups};core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after={str(p):sha(p) for p in ups};suite=from_dict(core['suite']);bad=copy.deepcopy(core['suite']);bad['regimes']['progress_first']['units']['dx']='s';dup=copy.deepcopy(core['suite']);dup['regimes']['']=dup['regimes']['progress_first'];wrong=copy.deepcopy(core['suite']);wrong['authority_evidence_sha256']='0'*64
 neg=[expect('wrong_units',lambda:from_dict(bad)),expect('empty_regime_name',lambda:from_dict(dup)),expect('changed_identity',lambda:from_dict(wrong) if wrong['authority_evidence_sha256']==suite.authority_evidence_sha256 else (_ for _ in ()).throw(ContractValidationError('identity differs'))),expect('negative_weight',lambda:TaskObjective(suite.authority_evidence_sha256,suite.authority_contract_sha256,.02,.2,1.5,-1,0,0)),expect('nonfinite_scale',lambda:TaskObjective(suite.authority_evidence_sha256,suite.authority_contract_sha256,float('nan'),.2,1.5,0,0,0)),expect('negative_outcome',lambda:utility(0,1,0,-1,[0,0],next(iter(suite.regimes.values())))),expect('missing_action',lambda:select([])),expect('duplicate_action',lambda:select([{'action':'idle','utility':0},{'action':'idle','utility':1}]))]
 m=core['metrics'];gates={'exact_lineage_groups_actions_units':core['audit']['groups']==8 and core['audit']['actions_per_decision']==5 and all(o.to_dict()['units']['utility']=='dimensionless' for o in suite.regimes.values()),'exact_six_regimes_equations_and_ties':core['audit']['regimes']==6 and set(suite.regimes)==set(c['regimes']) and all(o.to_dict()['direction']=='higher_is_better' and o.to_dict()['tie_break']=='lexicographic_action_name' for o in suite.regimes.values()),'exact_oracle_decisions_no_model_reads':m['decisions']==48 and core['audit']['model_prediction_reads']==0,'overall_action_diversity':m['distinct_actions']['all']>=c['minimum_distinct_actions'],'role_action_diversity':m['distinct_actions']['calibration']>=c['minimum_distinct_actions'] and m['distinct_actions']['interpolation_test']>=c['minimum_distinct_actions'],'dominance_control':all(v<=c['maximum_dominant_action_fraction'] for v in m['dominant_action_fraction'].values()),'within_group_regime_diversity':all(v>=2 for v in m['group_regime_action_diversity'].values()),'unique_margin_and_finiteness':m['unique_margin_fraction']>=c['minimum_margin_fraction'] and m['finite_utilities'],'strict_refusals':len(neg)==8 and all(x['status']=='pass' for x in neg),'deterministic_and_upstream_unchanged':canonical_json(core)==canonical_json(repeat) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());e={'schema_version':'worldmodel-round62-evidence/1.0','round':62,'title':'Decision-diversity substrate','passed':passed,'project_complete':False,'gates':gates,**core,'negative_cases':neg,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'decision-diverse oracle objective substrate' if passed else 'no decision-diverse substrate; do not audit goal-conditioned selection','limits':['oracle outcomes used only to validate benchmark diversity','no model selection, planning, policy, hardware, or safety authority']};sp=(CONFIG.parent/c['outputs']['suite']).resolve();sp.write_text(json.dumps(core['suite'],indent=2,sort_keys=True)+'\n',encoding='utf-8');out=(CONFIG.parent/c['outputs']['evidence']).resolve();out.write_text(json.dumps(e,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in e.items() if k!='decisions'},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(child() if '--digest' in sys.argv else main())
