"""Strict feasibility-first selection for scientific model authority."""
from __future__ import annotations
from typing import Any,Mapping,Sequence
import math
from .contracts import ContractValidationError
FIELDS={'ridge','worst_fold_regret','mean_fold_regret','pair_rmse','pair_error_ablation_degradation','goal_interaction_pair_improvement','retention','tie_aware_agreement','normalized_regret','all_folds_retained'}
def select(candidates:Sequence[Mapping[str,Any]],minimum_pair_gain:float,minimum_goal_gain:float,minimum_retention:float,minimum_agreement:float,maximum_regret:float)->tuple[dict[str,Any],list[dict[str,Any]]]:
    if not candidates:raise ContractValidationError('authority candidates are empty')
    limits=(minimum_pair_gain,minimum_goal_gain,minimum_retention,minimum_agreement,maximum_regret)
    if not all(math.isfinite(float(x))and float(x)>=0 for x in limits):raise ContractValidationError('authority limits differ')
    trace=[]
    for value in candidates:
        if not isinstance(value,Mapping)or set(value)!=FIELDS:raise ContractValidationError('authority candidate schema differs')
        row={k:(bool(v)if k=='all_folds_retained'else float(v))for k,v in value.items()}
        if not all(math.isfinite(v)for k,v in row.items()if k!='all_folds_retained')or row['ridge']<=0 or row['pair_rmse']<0:raise ContractValidationError('authority candidate values differ')
        feasible=row['pair_error_ablation_degradation']>=minimum_pair_gain and row['goal_interaction_pair_improvement']>=minimum_goal_gain and row['retention']>=minimum_retention and row['tie_aware_agreement']>=minimum_agreement and row['normalized_regret']<=maximum_regret and row['all_folds_retained']
        trace.append({**row,'feasible':bool(feasible)})
    feasible=[x for x in trace if x['feasible']]
    if not feasible:raise ContractValidationError('no authority-feasible candidate')
    winner=min(feasible,key=lambda x:(x['worst_fold_regret'],x['mean_fold_regret'],x['pair_rmse'],x['ridge']))
    return winner,trace
__all__=['FIELDS','select']
