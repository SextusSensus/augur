"""Fixed-head refitting on teacher and model-generated source states."""
from __future__ import annotations
from typing import Any,Mapping,Sequence
import numpy as np
from .bounded_velocity_residual import BoundedVelocityResidual
from .contracts import ContractValidationError
from .interaction_regime_model import REGIMES,InteractionRouter,route
from .partial_forecast import artifact_sha256
from .temporal_contact_state_model import TemporalContactStateModel,base_payload,fit_head

def _targets(rows,inputs,name,scale):
    if name=='position':return np.asarray([np.asarray(r['post_state']['object_position_m'])-np.asarray(x['object_position_m']) for r,x in zip(rows,inputs)])
    if name=='velocity':return np.asarray([r['post_state']['object_velocity_m_s'] for r in rows])
    if name=='impulse':return np.log1p(np.asarray([r['normal_impulse_n_s'] for r in rows])/scale)
    return np.asarray([r['force_contact'] for r in rows],float)

def fit_scheduled(rows:Sequence[Mapping[str,Any]],teacher_inputs:Sequence[Mapping[str,Any]],generated_inputs:Sequence[Mapping[str,Any]],stratum_weights:Sequence[float],mixture:float,winners:Mapping[str,Any],router:InteractionRouter,velocity_scales:Mapping[str,float],impulse_scale:float=0.2,maximum_speed:float=1.5)->BoundedVelocityResidual:
    n=len(rows)
    if n==0 or len(teacher_inputs)!=n or len(generated_inputs)!=n or len(stratum_weights)!=n or mixture not in{.1,.25,.5,.75}or set(velocity_scales)!=set(REGIMES):raise ContractValidationError('scheduled training inputs are invalid')
    all_rows=list(rows)+list(rows);inputs=list(teacher_inputs)+list(generated_inputs);base=np.asarray(stratum_weights,float);weights=np.r_[base*(1-mixture),base*mixture]
    routes=[route(router,base_payload(x))for x in inputs];global_cfg=winners['global_contact'];global_contact=fit_head('contact',inputs,_targets(all_rows,inputs,'contact',impulse_scale),weights,degree=global_cfg['degree'],ridge=global_cfg['ridge'],threshold=global_cfg['threshold'],maximum_speed=maximum_speed);heads={}
    for regime in REGIMES:
        idx=[i for i,r in enumerate(routes)if r==regime]
        if not idx:raise ContractValidationError('scheduled regime has no source rows')
        rr=[all_rows[i]for i in idx];xx=[inputs[i]for i in idx];ww=weights[idx];heads[regime]={}
        for name in('position','velocity','impulse'):
            cfg=winners[regime][name];heads[regime][name]=fit_head(name,xx,_targets(rr,xx,name,impulse_scale),ww,degree=cfg['degree'],ridge=cfg['ridge'],maximum_speed=maximum_speed)
        labels=[r['force_contact']for r in rr]
        if any(labels)and not all(labels):
            cfg=winners[regime]['contact'];heads[regime]['contact']=fit_head('contact',xx,_targets(rr,xx,'contact',1),ww,degree=cfg['degree'],ridge=cfg['ridge'],threshold=cfg['threshold'],maximum_speed=maximum_speed)
        else:heads[regime]['contact']=global_contact
    temporal=TemporalContactStateModel(router,impulse_scale,maximum_speed,heads)
    return BoundedVelocityResidual(temporal,artifact_sha256(temporal.to_dict()),velocity_scales)

__all__=['fit_scheduled']
