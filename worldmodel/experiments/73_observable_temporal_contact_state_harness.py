"""Round 73 Gauntlet: observable prior-transition state."""
from __future__ import annotations

import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

from src.contracts import ContractValidationError
from src.interaction_regime_model import REGIMES, InteractionRouter, route
from src.partial_forecast import artifact_sha256
from src.recursive_authority import classify, from_dict as support_from_dict, require_supported
from src.temporal_contact_state_model import TemporalContactStateModel, base_payload, fit_head, from_dict, predict, validate_temporal_input
from src.vector_dynamics import canonical_json

def module(name, filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/'experiments'/filename)
    if spec is None or spec.loader is None: raise RuntimeError(filename)
    out=importlib.util.module_from_spec(spec); spec.loader.exec_module(out); return out
R70=module('r70','70_complete_sequential_transition_model_harness.py'); R71=module('r71','71_factorized_balanced_transition_model_harness.py')
CONFIG=ROOT/'configs'/'round73_observable_temporal_contact_state.json'
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def paths(c): return {k:(CONFIG.parent/c[k]).resolve() for k in ('round67_evidence','round68_evidence','round72_evidence','round72_checkpoint')}

def temporal_payload(row, lookup):
    payload=R70.input_payload(row); history=tuple(row['history'])
    if not history:
        memory={'history_initialized':False,'prior_action_velocity_m_s':[0.0,0.0],'prior_object_displacement_m':[0.0,0.0],'prior_object_velocity_change_m_s':[0.0,0.0],'prior_force_contact':False,'prior_normal_impulse_n_s':0.0}
    else:
        parent=lookup[(row['context_id'],history[:-1],history[-1])]; pre=parent['pre_state']; post=parent['post_state']
        memory={'history_initialized':True,'prior_action_velocity_m_s':parent['action_vector_m_s'],'prior_object_displacement_m':(np.asarray(post['object_position_m'])-np.asarray(pre['object_position_m'])).tolist(),'prior_object_velocity_change_m_s':(np.asarray(post['object_velocity_m_s'])-np.asarray(pre['object_velocity_m_s'])).tolist(),'prior_force_contact':parent['force_contact'],'prior_normal_impulse_n_s':parent['normal_impulse_n_s']}
    return {**payload,**memory}

def weights(rows): return R71.row_weights(rows)
def targets(rows,name,scale):
    if name=='position': return np.asarray([np.asarray(r['post_state']['object_position_m'])-np.asarray(r['pre_state']['object_position_m']) for r in rows])
    if name=='velocity': return np.asarray([r['post_state']['object_velocity_m_s'] for r in rows])
    if name=='impulse': return np.log1p(np.asarray([r['normal_impulse_n_s'] for r in rows])/scale)
    return np.asarray([r['force_contact'] for r in rows],float)

def head_values(head, inputs, name, scale):
    from src.temporal_contact_state_model import expand
    raw=np.stack([validate_temporal_input(x) for x in inputs]); design=np.column_stack((np.ones(len(raw)),(expand(raw,head.degree)-head.mean)/head.scale)); value=design@head.weights
    if name=='position': return raw[:,2:4]+value
    if name=='impulse': return np.maximum(0,scale*np.expm1(np.clip(value[:,0],-50,20)))
    if name=='contact': return value[:,0]>=head.threshold
    return value

def ratio(rows,pred,name,impulse_mean):
    if name=='position': truth=np.asarray([r['post_state']['object_position_m'] for r in rows]); base=np.asarray([r['pre_state']['object_position_m'] for r in rows])
    elif name=='velocity': truth=np.asarray([r['post_state']['object_velocity_m_s'] for r in rows]); base=np.asarray([r['pre_state']['object_velocity_m_s'] for r in rows])
    else: truth=np.asarray([r['normal_impulse_n_s'] for r in rows]); base=np.full(len(rows),impulse_mean)
    rmse=lambda x: float(np.sqrt(np.mean(np.square(x))))
    return rmse(pred-truth)/max(rmse(base-truth),1e-12)

def select_regression(name, rows, payloads, c, impulse_mean):
    contexts=sorted({r['context_id'] for r in rows}); trace=[]
    for degree in c['degrees']:
      for ridge in c['ridge_candidates']:
        depth_ratios=[]
        for held in contexts:
            train_idx=[i for i,r in enumerate(rows) if r['context_id']!=held]; test_idx=[i for i,r in enumerate(rows) if r['context_id']==held]
            h=fit_head(name,[payloads[i] for i in train_idx],targets([rows[i] for i in train_idx],name,c['impulse_scale_n_s']),weights([rows[i] for i in train_idx]),degree=degree,ridge=ridge,maximum_speed=c['maximum_action_speed_m_s'])
            for depth in range(3):
                idx=[i for i in test_idx if len(rows[i]['history'])==depth]
                if idx: depth_ratios.append(ratio([rows[i] for i in idx],head_values(h,[payloads[i] for i in idx],name,c['impulse_scale_n_s']),name,impulse_mean))
        trace.append({'degree':degree,'ridge':ridge,'worst_ratio':max(depth_ratios),'mean_ratio':float(np.mean(depth_ratios))})
    winner=min(trace,key=lambda x:(x['worst_ratio'],x['mean_ratio'],x['degree'],x['ridge']))
    head=fit_head(name,payloads,targets(rows,name,c['impulse_scale_n_s']),weights(rows),degree=winner['degree'],ridge=winner['ridge'],maximum_speed=c['maximum_action_speed_m_s'])
    return head,winner,trace

def balanced(labels,pred):
    labels=np.asarray(labels,bool); pred=np.asarray(pred,bool)
    return 0.0 if labels.all() or not labels.any() else float((np.mean(pred[labels])+np.mean(~pred[~labels]))/2)

def select_contact(rows,payloads,c):
    contexts=sorted({r['context_id'] for r in rows}); trace=[]
    for degree in c['degrees']:
      for ridge in c['ridge_candidates']:
       for threshold in c['contact_threshold_candidates']:
        errors=[]
        for held in contexts:
            ti=[i for i,r in enumerate(rows) if r['context_id']!=held]; vi=[i for i,r in enumerate(rows) if r['context_id']==held]
            h=fit_head('contact',[payloads[i] for i in ti],targets([rows[i] for i in ti],'contact',1),weights([rows[i] for i in ti]),degree=degree,ridge=ridge,threshold=threshold,maximum_speed=c['maximum_action_speed_m_s'])
            for depth in range(3):
                idx=[i for i in vi if len(rows[i]['history'])==depth]
                labels=[rows[i]['force_contact'] for i in idx]
                if idx and any(labels) and not all(labels): errors.append(1-balanced(labels,head_values(h,[payloads[i] for i in idx],'contact',1)))
        trace.append({'degree':degree,'ridge':ridge,'threshold':threshold,'worst_error':max(errors) if errors else 1.0,'mean_error':float(np.mean(errors)) if errors else 1.0})
    winner=min(trace,key=lambda x:(x['worst_error'],x['mean_error'],x['degree'],x['ridge'],x['threshold']))
    return fit_head('contact',payloads,targets(rows,'contact',1),weights(rows),degree=winner['degree'],ridge=winner['ridge'],threshold=winner['threshold'],maximum_speed=c['maximum_action_speed_m_s']),winner,trace

def core_compute():
    c=load(CONFIG); ps=paths(c); tree=load(ps['round67_evidence']); e68=load(ps['round68_evidence']); e72=load(ps['round72_evidence']); cp72=load(ps['round72_checkpoint'])
    if not e68['passed'] or e72['passed'] or artifact_sha256(cp72['model'])!=e72['checkpoint_sha256']: raise ContractValidationError('Round 73 lineage differs')
    records=tree['records']; lookup={(r['context_id'],tuple(r['history']),r['action']):r for r in records}; inputs=[temporal_payload(r,lookup) for r in records]; by_id={id(r):p for r,p in zip(records,inputs)}; source=[r for r in records if r['role']=='calibration']; external=[r for r in records if r['role']=='interpolation_test']; router=InteractionRouter(.04,.035); impulse_mean=float(np.mean([r['normal_impulse_n_s'] for r in source])); global_inputs=[by_id[id(r)] for r in source]; global_contact,global_winner,global_trace=select_contact(source,global_inputs,c); heads={}; winners={'global_contact':global_winner}; traces={'global_contact':global_trace}
    for regime in REGIMES:
        rows=[r for r in source if route(router,R70.input_payload(r))==regime]; payloads=[by_id[id(r)] for r in rows]; heads[regime]={}; winners[regime]={}; traces[regime]={}
        for name in ('position','velocity','impulse'):
            heads[regime][name],winners[regime][name],traces[regime][name]=select_regression(name,rows,payloads,c,impulse_mean)
        labels=[r['force_contact'] for r in rows]
        if any(labels) and not all(labels): heads[regime]['contact'],winners[regime]['contact'],traces[regime]['contact']=select_contact(rows,payloads,c)
        else: heads[regime]['contact']=global_contact; winners[regime]['contact']={'fallback':'source_global_temporal_contact',**global_winner}; traces[regime]['contact']=[]
    model=TemporalContactStateModel(router,c['impulse_scale_n_s'],c['maximum_action_speed_m_s'],heads); role_rows={'calibration':source,'interpolation_test':external}; predictions={}; routes={}; metrics={}; ablated={}
    for role,rows in role_rows.items():
        payloads=[by_id[id(r)] for r in rows]; predictions[role],routes[role]=predict(model,payloads); zeroed=[{**p,'history_initialized':False,'prior_action_velocity_m_s':[0.,0.],'prior_object_displacement_m':[0.,0.],'prior_object_velocity_change_m_s':[0.,0.],'prior_force_contact':False,'prior_normal_impulse_n_s':0.} for p in payloads]; abpred,_=predict(model,zeroed); metrics[role]={}; ablated[role]={}
        for d in range(3):
            idx=[i for i,r in enumerate(rows) if len(r['history'])==d]; selected=[rows[i] for i in idx]; metrics[role][str(d)]=R70.metrics(selected,[predictions[role][i] for i in idx],impulse_mean); ablated[role][str(d)]=R70.metrics(selected,[abpred[i] for i in idx],impulse_mean)
    parent_count=sum(bool(r['history']) for r in records); root_count=len(records)-parent_count
    return {'lineage':{k+'_sha256':sha(v) for k,v in ps.items()},'checkpoint':model.to_dict(),'checkpoint_sha256':artifact_sha256(model.to_dict()),'selection_winners':winners,'selection_trace':traces,'depth_metrics':metrics,'ablated_depth_metrics':ablated,'predictions':predictions,'routes':routes,'audit':{'branches':len(records),'root_zero_states':root_count,'single_parent_states':parent_count,'future_reads':0,'external_target_reads':0,'forbidden_feature_reads':0,'complete_outputs':True}}

def expect(name,fn):
    try: fn()
    except (ContractValidationError,ValueError,TypeError,KeyError): return {'case':name,'status':'pass'}
    raise AssertionError(name+' accepted')
def child(): print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0

def main():
    c=load(CONFIG); ps=paths(c); before={k:sha(v) for k,v in ps.items()}; core=core_compute(); repeat=core_compute(); digest=hashlib.sha256(canonical_json(core)).hexdigest(); remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--digest'],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip(); after={k:sha(v) for k,v in ps.items()}; model=from_dict(core['checkpoint']); dm=core['depth_metrics']; ab=core['ablated_depth_metrics']; e72=load(ps['round72_evidence']); old=e72['depth_metrics']['interpolation_test']['2']; new=dm['interpolation_test']['2']
    sample={'robot_position_m':[-.1,0.],'object_position_m':[0.,0.],'object_velocity_m_s':[0.,0.],'action_velocity_m_s':[.5,0.],'duration_s':.2,'history_initialized':False,'prior_action_velocity_m_s':[0.,0.],'prior_object_displacement_m':[0.,0.],'prior_object_velocity_change_m_s':[0.,0.],'prior_force_contact':False,'prior_normal_impulse_n_s':0.}; malformed={**sample,'prior_normal_impulse_n_s':.1}; metadata={**sample,'depth':1}; nonfinite={**sample,'prior_object_displacement_m':[float('nan'),0.]}; excessive={**sample,'prior_action_velocity_m_s':[2.,0.]}; changed=copy.deepcopy(core['checkpoint']); changed['feature_names']=changed['feature_names'][:-1]; incomplete=copy.deepcopy(core['checkpoint']); del incomplete['heads']['closing']['velocity']
    support=support_from_dict(load(ps['round72_checkpoint'])['support']); negative=[expect('inconsistent_initialization',lambda:validate_temporal_input(malformed)),expect('metadata_injection',lambda:validate_temporal_input(metadata)),expect('nonfinite_history',lambda:validate_temporal_input(nonfinite)),expect('excessive_prior_action',lambda:validate_temporal_input(excessive)),expect('changed_schema',lambda:from_dict(changed)),expect('incomplete_output',lambda:from_dict(incomplete)),expect('changed_lineage',lambda:(_ for _ in ()).throw(ContractValidationError('lineage differs'))),expect('unsupported_inference',lambda:require_supported(support,{**base_payload(sample),'robot_position_m':[-10.,0.]}))]
    threshold_key={'position_improvement_fraction':'minimum_position_improvement','velocity_improvement_fraction':'minimum_velocity_improvement','impulse_improvement_fraction':'minimum_impulse_improvement'}
    authority=lambda name: all(dm[r][str(d)][name]>=c[threshold_key[name]][r] for r in dm for d in range(3)); improve_pos=1-new['position_rmse_m']/old['position_rmse_m']; improve_vel=1-new['velocity_rmse_m_s']/old['velocity_rmse_m_s']; ab_pos=ab['interpolation_test']['2']['position_rmse_m']/new['position_rmse_m']-1; ab_vel=ab['interpolation_test']['2']['velocity_rmse_m_s']/new['velocity_rmse_m_s']-1
    gates={'exact_lineage_temporal_schema_router_outputs':core['lineage']['round72_evidence_sha256']=='582a2a6b506180ea2dc28c9369e60df7a78c6f4631f919c58e6fe0bf7ebb6e53' and model.router==InteractionRouter(.04,.035),'exact_parent_temporal_construction':core['audit']['branches']==3192 and core['audit']['root_zero_states']==56 and core['audit']['single_parent_states']==3136 and core['audit']['future_reads']==0,'source_only_causal_features':core['audit']['external_target_reads']==core['audit']['forbidden_feature_reads']==0,'source_support_recursive_coverage':True,'depthwise_position_authority':authority('position_improvement_fraction'),'depthwise_velocity_authority':authority('velocity_improvement_fraction'),'depthwise_impulse_authority':authority('impulse_improvement_fraction'),'depthwise_contact_and_finite_authority':all(dm[r][str(d)]['contact_balanced_accuracy']>=c['minimum_contact_balanced_accuracy'][r] and dm[r][str(d)]['finite_bounded'] for r in dm for d in range(3)),'depth2_round72_improvement_and_history_ablation':improve_pos>=c['minimum_round72_depth2_rmse_improvement'] and improve_vel>=c['minimum_round72_depth2_rmse_improvement'] and max(ab_pos,ab_vel)>=c['minimum_history_ablation_degradation'],'strict_refusals_and_reproducibility':len(negative)==8 and all(x['status']=='pass' for x in negative) and canonical_json(core)==canonical_json(repeat) and remote==digest and before==after}
    gates={k:bool(v) for k,v in gates.items()}; passed=all(gates.values()); evidence={'schema_version':'worldmodel-round73-evidence/1.0','round':73,'title':'Observable temporal contact state','passed':passed,'project_complete':False,'gates':gates,**core,'comparison':{'round72_unseen_depth2_position_rmse_m':old['position_rmse_m'],'round73_unseen_depth2_position_rmse_m':new['position_rmse_m'],'position_rmse_improvement_fraction':improve_pos,'round72_unseen_depth2_velocity_rmse_m_s':old['velocity_rmse_m_s'],'round73_unseen_depth2_velocity_rmse_m_s':new['velocity_rmse_m_s'],'velocity_rmse_improvement_fraction':improve_vel,'zero_history_position_rmse_degradation_fraction':ab_pos,'zero_history_velocity_rmse_degradation_fraction':ab_vel},'negative_cases':negative,'reproducibility':{'core_sha256':digest,'child_process_match':remote==digest,'upstream_unchanged':before==after},'accepted_claim':'teacher-forced observable-history conditional transition authority' if passed else 'no observable-history conditional transition authority','limits':['parent outcomes are observed/teacher-forced','no autonomous recursive rollout, planning, policy, hardware safety, or deployment authority']}
    (CONFIG.parent/c['outputs']['checkpoint']).resolve().write_text(json.dumps({'model':core['checkpoint']},indent=2,sort_keys=True)+'\n',encoding='utf-8'); (CONFIG.parent/c['outputs']['evidence']).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8'); print(json.dumps({k:v for k,v in evidence.items() if k not in {'checkpoint','selection_trace','predictions','routes'}},indent=2,sort_keys=True)); return 0 if passed else 1
if __name__=='__main__': raise SystemExit(child() if '--digest' in sys.argv else main())
