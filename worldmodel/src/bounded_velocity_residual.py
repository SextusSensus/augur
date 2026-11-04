"""Convex velocity-change adapter over a frozen temporal transition model."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Mapping, Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .interaction_regime_model import REGIMES
from .partial_forecast import artifact_sha256
from .temporal_contact_state_model import TemporalContactStateModel, from_dict as temporal_from_dict, predict as temporal_predict, validate_temporal_input

SCALE_GRID=(0.25,0.5,0.75,1.0)

@dataclass(frozen=True,slots=True)
class BoundedVelocityResidual:
    base_model: TemporalContactStateModel
    base_identity: str
    regime_scales: Mapping[str,float]
    def __post_init__(self):
        if not isinstance(self.base_identity,str) or self.base_identity!=artifact_sha256(self.base_model.to_dict()) or set(self.regime_scales)!=set(REGIMES) or any(float(v) not in SCALE_GRID or not math.isfinite(float(v)) for v in self.regime_scales.values()): raise ContractValidationError('bounded velocity adapter is invalid')
    def to_dict(self)->dict[str,Any]:
        return {'schema_version':'worldmodel-bounded-velocity-residual/1.0','equation':'v_next=v_current+alpha_regime*(v_round73-v_current)','scale_grid':list(SCALE_GRID),'base_identity':self.base_identity,'base_model':self.base_model.to_dict(),'regime_scales':{k:float(v) for k,v in sorted(self.regime_scales.items())}}

def predict(model:BoundedVelocityResidual,inputs:Sequence[Mapping[str,Any]]):
    base,routes=temporal_predict(model.base_model,inputs); outputs=[]
    for payload,row,regime in zip(inputs,base,routes):
        raw=validate_temporal_input(payload,model.base_model.maximum_action_speed_m_s); current=raw[4:6]; proposed=np.asarray(row['next_object_velocity_m_s'],float); alpha=float(model.regime_scales[regime]); adapted=current+alpha*(proposed-current); out=dict(row); out['next_object_velocity_m_s']=adapted.tolist(); outputs.append(out)
    return outputs,routes

def from_dict(x:Mapping[str,Any])->BoundedVelocityResidual:
    fields={'schema_version','equation','scale_grid','base_identity','base_model','regime_scales'}
    if not isinstance(x,Mapping) or set(x)!=fields or x.get('schema_version')!='worldmodel-bounded-velocity-residual/1.0' or x.get('equation')!='v_next=v_current+alpha_regime*(v_round73-v_current)' or tuple(x.get('scale_grid',()))!=SCALE_GRID or not isinstance(x.get('regime_scales'),Mapping): raise ContractValidationError('bounded velocity checkpoint fields differ')
    return BoundedVelocityResidual(temporal_from_dict(x['base_model']),str(x['base_identity']),{str(k):float(v) for k,v in x['regime_scales'].items()})

__all__=['BoundedVelocityResidual','SCALE_GRID','from_dict','predict']
