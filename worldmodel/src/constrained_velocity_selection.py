"""Exhaustive source-only selection for bounded regime velocity scales."""
from __future__ import annotations
import itertools
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .interaction_regime_model import REGIMES

def _rmse(x):return float(np.sqrt(np.mean(np.square(x))))

def enumerate_and_select(rows:Sequence[Mapping[str,Any]],base_predictions:Sequence[Mapping[str,Any]],routes:Sequence[str],scale_grid:Sequence[float],maximum_degradation:float)->dict[str,Any]:
    if len(rows)!=len(base_predictions) or len(rows)!=len(routes) or not rows or tuple(scale_grid)!=(.25,.5,.75,1.) or not 0<=maximum_degradation<1 or any(r not in REGIMES for r in routes):raise ContractValidationError('constrained selection inputs are invalid')
    current=np.asarray([r['pre_state']['object_velocity_m_s'] for r in rows],float);truth=np.asarray([r['post_state']['object_velocity_m_s'] for r in rows],float);proposed=np.asarray([p['next_object_velocity_m_s'] for p in base_predictions],float)
    if current.shape!=(len(rows),2) or truth.shape!=current.shape or proposed.shape!=current.shape or not np.isfinite(np.r_[current,truth,proposed]).all():raise ContractValidationError('constrained selection values are invalid')
    base_depth={d:_rmse(proposed[[i for i,r in enumerate(rows) if len(r['history'])==d]]-truth[[i for i,r in enumerate(rows) if len(r['history'])==d]]) for d in range(3)};evaluated=[]
    for values in itertools.product(scale_grid,repeat=len(REGIMES)):
        scales=dict(zip(REGIMES,values));alpha=np.asarray([scales[r] for r in routes])[:,None];adapted=current+alpha*(proposed-current);depth_ratios=[]
        for d in range(3):
            idx=[i for i,r in enumerate(rows) if len(r['history'])==d];depth_ratios.append(_rmse(adapted[idx]-truth[idx])/base_depth[d])
        feasible=max(depth_ratios)<=1+maximum_degradation+1e-12;stratum=[]
        for context in sorted({str(r['context_id']) for r in rows}):
            for d in range(3):
                idx=[i for i,r in enumerate(rows) if r['context_id']==context and len(r['history'])==d]
                if idx: stratum.append(_rmse(adapted[idx]-truth[idx])/max(_rmse(current[idx]-truth[idx]),1e-12))
        evaluated.append({'scales':scales,'scale_tuple':list(values),'feasible':feasible,'source_depth_base_rmse_ratios':depth_ratios,'worst_stratum_ratio':max(stratum),'mean_stratum_ratio':float(np.mean(stratum)),'maximum_source_depth_ratio':max(depth_ratios),'mean_scale':float(np.mean(values))})
    feasible=[x for x in evaluated if x['feasible']]
    if not feasible:raise ContractValidationError('no feasible velocity scale vector')
    rank=lambda x:(x['worst_stratum_ratio'],x['mean_stratum_ratio'],x['maximum_source_depth_ratio'],-x['mean_scale'],tuple(x['scale_tuple']))
    selected=min(feasible,key=rank)
    return{'schema_version':'worldmodel-constrained-velocity-selection/1.0','regime_order':list(REGIMES),'scale_grid':list(scale_grid),'enumerated_count':len(evaluated),'unique_count':len({tuple(x['scale_tuple']) for x in evaluated}),'feasible_count':len(feasible),'selected':selected,'rank_fields':['worst_stratum_ratio','mean_stratum_ratio','maximum_source_depth_ratio','negative_mean_scale','canonical_scale_tuple']}

__all__=['enumerate_and_select']
