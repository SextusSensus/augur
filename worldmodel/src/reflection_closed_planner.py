"""Goal-external planner for the explicitly reflection-closed program suite."""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Mapping,Sequence
from .closed_passive_decay_rollout import rollout
from .contracts import ContractValidationError
from .passive_decay_transition import PassiveDecayTransition
from .terminal_program_objective import TerminalProgramObjective


@dataclass(frozen=True,slots=True)
class ReflectionClosedDecision:
    sequence_id:str
    first_actions:tuple[str,...]
    scores:tuple[tuple[str,float],...]


def rank_candidates(model:PassiveDecayTransition,sequences:Mapping[str,Sequence[str]],action_order:Sequence[str],action_vectors:Mapping[str,Sequence[float]],relative:Sequence[float],velocity:Sequence[float],latent:Sequence[float],objective:TerminalProgramObjective,prefix:int)->ReflectionClosedDecision:
    if len(sequences)!=15 or not 1<=prefix<=4 or any(len(v)!=10 for v in sequences.values()):raise ContractValidationError("reflection-closed candidate library differs")
    scores=[]
    for name in sorted(sequences):
        terminal=rollout(model,sequences[name],action_order,action_vectors,relative,velocity,latent)[-1];score=objective.cost([0,0],{"object_position_m":terminal.displacement_m,"object_velocity_m_s":terminal.velocity_m_s},terminal.cumulative_impulse_n_s)
        if not math.isfinite(score):raise ContractValidationError("reflection-closed score is invalid")
        scores.append((name,float(score)))
    ordered=tuple(sorted(scores,key=lambda x:(x[1],x[0])));selected=ordered[0][0];return ReflectionClosedDecision(selected,tuple(sequences[selected][:prefix]),ordered)


__all__=["ReflectionClosedDecision","rank_candidates"]
