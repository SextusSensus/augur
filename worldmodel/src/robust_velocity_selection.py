"""Leave-one-mechanism-out selection for physics-residual velocity models."""
from __future__ import annotations
import math
from typing import Sequence
import numpy as np
from .contracts import ContractValidationError
from .physics_residual_velocity import PhysicsResidualVelocityModel,fit,rmse
from .velocity_substrate import VelocityEpisode,baseline_payload,physics_decay

def physics_rmse(rows:Sequence[VelocityEpisode])->float:
    if not rows:raise ContractValidationError("physics RMSE requires episodes")
    prediction=np.stack([physics_decay(baseline_payload(e)) for e in rows]);target=np.stack([e.target_velocity for e in rows]);return float(np.sqrt(np.mean((prediction-target)**2)))

def select_leave_one_friction_out(episodes:Sequence[VelocityEpisode],*,ridges:Sequence[float],blends:Sequence[float])->tuple[PhysicsResidualVelocityModel,list[dict]]:
    if not episodes or any(e.role!="fit" for e in episodes) or not ridges or not blends:raise ContractValidationError("robust velocity selection inputs are invalid")
    frictions=sorted({e.friction for e in episodes})
    if len(frictions)<3:raise ContractValidationError("robust velocity selection needs at least three mechanisms")
    trace=[]
    for ridge in ridges:
        for blend in blends:
            folds=[]
            for held in frictions:
                train=[e for e in episodes if e.friction!=held];validation=[e for e in episodes if e.friction==held]
                if not train or not validation or any(e.friction==held for e in train) or any(e.friction!=held for e in validation):raise ContractValidationError("mechanism-held-out fold leaked")
                model=fit(train,ridge=float(ridge),blend=float(blend));hybrid=rmse(model,validation);physics=physics_rmse(validation);folds.append({"held_friction":held,"train_friction":[f for f in frictions if f!=held],"train_episodes":len(train),"validation_episodes":len(validation),"hybrid_rmse_m_s":hybrid,"physics_rmse_m_s":physics,"hybrid_physics_ratio":hybrid/physics})
            trace.append({"ridge":float(ridge),"blend":float(blend),"worst_fold_ratio":max(f["hybrid_physics_ratio"] for f in folds),"mean_fold_ratio":float(np.mean([f["hybrid_physics_ratio"] for f in folds])),"folds":folds})
    winner=min(trace,key=lambda r:(r["worst_fold_ratio"],r["blend"],-r["ridge"]));final=fit(episodes,ridge=winner["ridge"],blend=winner["blend"]);return final,trace
