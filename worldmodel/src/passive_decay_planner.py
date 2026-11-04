"""Goal-external ranking over passive-decay closed rollouts."""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Mapping, Sequence
from .closed_passive_decay_rollout import rollout
from .contracts import ContractValidationError
from .passive_decay_transition import PassiveDecayTransition
from .terminal_program_objective import TerminalProgramObjective


@dataclass(frozen=True,slots=True)
class PassiveDecayDecision:
    sequence_id:str
    first_actions:tuple[str,...]
    scores:tuple[tuple[str,float],...]
    predicted_displacement_m:tuple[float,float]
    predicted_velocity_m_s:tuple[float,float]
    predicted_impulse_n_s:float


def rank_candidates(model:PassiveDecayTransition,sequences:Mapping[str,Sequence[str]],action_order:Sequence[str],action_vectors:Mapping[str,Sequence[float]],robot_object_relative_m:Sequence[float],object_velocity_m_s:Sequence[float],episode_latent:Sequence[float],objective:TerminalProgramObjective,prefix_length:int)->PassiveDecayDecision:
    if len(sequences)!=12 or not 1<=prefix_length<=4 or any(len(a)!=10 for a in sequences.values()): raise ContractValidationError("passive decay candidate library differs")
    outcomes={}; scores=[]
    for identifier in sorted(sequences):
        terminal=rollout(model,sequences[identifier],action_order,action_vectors,robot_object_relative_m,object_velocity_m_s,episode_latent)[-1]; score=objective.cost([0,0],{"object_position_m":terminal.displacement_m,"object_velocity_m_s":terminal.velocity_m_s},terminal.cumulative_impulse_n_s)
        if not math.isfinite(score): raise ContractValidationError("passive decay candidate score is invalid")
        outcomes[identifier]=terminal;scores.append((identifier,float(score)))
    ordered=tuple(sorted(scores,key=lambda x:(x[1],x[0]))); selected=ordered[0][0]; terminal=outcomes[selected]
    return PassiveDecayDecision(selected,tuple(sequences[selected][:prefix_length]),ordered,terminal.displacement_m,terminal.velocity_m_s,terminal.cumulative_impulse_n_s)


__all__=["PassiveDecayDecision","rank_candidates"]
