"""Structured observation-to-belief filtering for partial and conflicting input."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from enum import Enum

from .contracts import ContractValidationError, Entity, State
from .datasets import TrajectoryStep
from .grounding import DecisionStatus, Dimension, Quantity
from .learning import _position
from .probabilistic import CalibratedDynamicsEnsemble, _advance_state


class BeliefDisposition(str, Enum):
    EXECUTE = "execute"
    EXECUTE_CAUTIOUSLY = "execute-cautiously"
    REQUEST_OBSERVATION = "request-observation"
    HOLD_AND_REOBSERVE = "hold-and-reobserve"
    STOP_AND_RECONCILE = "stop-and-reconcile"


@dataclass(frozen=True, slots=True)
class BeliefEstimate:
    state: State | None
    status: DecisionStatus
    disposition: BeliefDisposition
    position_std_m: float
    confidence: float
    used_history: bool
    reasons: tuple[str, ...]

    @property
    def may_execute(self) -> bool:
        return self.disposition in {
            BeliefDisposition.EXECUTE,
            BeliefDisposition.EXECUTE_CAUTIOUSLY,
        }


class StructuredBeliefFilter:
    """Fuse structured observations with a learned one-step predictive prior."""

    def __init__(
        self,
        ensemble: CalibratedDynamicsEnsemble,
        *,
        cautious_std_m: float = 0.01,
        conflict_floor_m: float = 0.03,
    ) -> None:
        if cautious_std_m <= 0 or conflict_floor_m <= 0:
            raise ContractValidationError("belief thresholds must be positive")
        self.ensemble = ensemble
        self.cautious_std_m = cautious_std_m
        self.conflict_floor_m = conflict_floor_m

    def update(
        self,
        step: TrajectoryStep,
        *,
        previous: BeliefEstimate | None = None,
        previous_step: TrajectoryStep | None = None,
    ) -> BeliefEstimate:
        observed_state = self._observed_state(step)
        predicted_state: State | None = None
        predicted_std = 0.0
        used_history = previous is not None and previous.state is not None and previous_step is not None
        if used_history:
            assert previous is not None and previous.state is not None and previous_step is not None
            proxy = replace(previous_step, prior_state=previous.state)
            distribution = self.ensemble.predict(proxy)
            predicted_state = _advance_state(
                previous.state,
                previous_step,
                distribution.mean_position_m,
                suffix="belief-prior",
            )
            predicted_std = math.sqrt(
                previous.position_std_m**2
                + (distribution.interval_radius_m / max(self.ensemble.conformal_multiplier, 1.0)) ** 2
            )

        if observed_state is None:
            if predicted_state is None:
                return BeliefEstimate(
                    state=None,
                    status=DecisionStatus.BLOCKED,
                    disposition=BeliefDisposition.REQUEST_OBSERVATION,
                    position_std_m=math.inf,
                    confidence=0.0,
                    used_history=False,
                    reasons=("required controlled position is missing and no history is available",),
                )
            return BeliefEstimate(
                state=predicted_state,
                status=DecisionStatus.UNCERTAIN,
                disposition=BeliefDisposition.HOLD_AND_REOBSERVE,
                position_std_m=max(predicted_std, self.cautious_std_m),
                confidence=max(0.0, previous.confidence * 0.75 if previous is not None else 0.0),
                used_history=True,
                reasons=("missing position propagated from learned dynamics", "execution held pending a new observation"),
            )

        observation_std = self._observation_std(step)
        controlled_id = "object" if step.action.verb == "push_velocity" else "robot"
        if predicted_state is not None:
            observed_position = _position(observed_state, controlled_id)
            predicted_position = _position(predicted_state, controlled_id)
            innovation = math.dist(observed_position, predicted_position)
            conflict_threshold = max(
                self.conflict_floor_m,
                4.0 * math.sqrt(observation_std**2 + predicted_std**2),
            )
            if innovation > conflict_threshold:
                return BeliefEstimate(
                    state=observed_state,
                    status=DecisionStatus.UNCERTAIN,
                    disposition=BeliefDisposition.STOP_AND_RECONCILE,
                    position_std_m=max(innovation / 2.0, observation_std, predicted_std),
                    confidence=min(step.observation.confidence, previous.confidence if previous is not None else 1.0) * 0.5,
                    used_history=True,
                    reasons=(
                        f"observation/prediction innovation {innovation:.6f} m exceeds {conflict_threshold:.6f} m",
                        "sources must be reconciled before execution",
                    ),
                )
            if observation_std > 1e-5:
                fused_position, fused_std = self._fuse(
                    observed_position,
                    observation_std,
                    predicted_position,
                    max(predicted_std, 1e-6),
                )
                observed_state = self._set_position(observed_state, controlled_id, fused_position)
                observation_std = fused_std

        if observation_std > 1e-5 or step.observation.confidence < 1.0:
            disposition = (
                BeliefDisposition.EXECUTE_CAUTIOUSLY
                if observation_std <= self.cautious_std_m
                else BeliefDisposition.HOLD_AND_REOBSERVE
            )
            return BeliefEstimate(
                state=observed_state,
                status=DecisionStatus.UNCERTAIN,
                disposition=disposition,
                position_std_m=observation_std,
                confidence=step.observation.confidence,
                used_history=used_history,
                reasons=("observation carries noise, missingness, or reduced confidence",),
            )
        return BeliefEstimate(
            state=observed_state,
            status=DecisionStatus.ALLOWED,
            disposition=BeliefDisposition.EXECUTE,
            position_std_m=observation_std,
            confidence=step.observation.confidence,
            used_history=used_history,
            reasons=("complete high-confidence observation",),
        )

    @staticmethod
    def _observation_std(step: TrajectoryStep) -> float:
        quantity = step.observation.quantities.get("sensor_noise_std")
        if quantity is None:
            return 1e-6
        if not isinstance(quantity, Quantity) or quantity.dimension is not Dimension.LENGTH:
            raise ContractValidationError("sensor_noise_std must be a length Quantity")
        value = quantity.si_value()
        if not isinstance(value, float) or value <= 0:
            raise ContractValidationError("sensor_noise_std must be positive and scalar")
        return value

    @staticmethod
    def _observed_state(step: TrajectoryStep) -> State | None:
        controlled_id = "object" if step.action.verb == "push_velocity" else "robot"
        controlled = next(entity for entity in step.observation.entities if entity.entity_id == controlled_id)
        if not isinstance(controlled.properties.get("position"), Quantity):
            return None
        return replace(
            step.prior_state,
            state_id=f"{step.prior_state.state_id}:belief-observation",
            entities=step.observation.entities,
            uncertainties=step.observation.uncertainties,
            provenance=step.prior_state.provenance + (step.observation.observation_id,),
        )

    @staticmethod
    def _fuse(
        observed: tuple[float, float],
        observed_std: float,
        predicted: tuple[float, float],
        predicted_std: float,
    ) -> tuple[tuple[float, float], float]:
        observed_precision = 1.0 / observed_std**2
        predicted_precision = 1.0 / predicted_std**2
        total = observed_precision + predicted_precision
        fused = tuple(
            (observed_precision * obs + predicted_precision * prior) / total
            for obs, prior in zip(observed, predicted, strict=True)
        )
        return (fused[0], fused[1]), math.sqrt(1.0 / total)

    @staticmethod
    def _set_position(state: State, entity_id: str, position: tuple[float, float]) -> State:
        entities: list[Entity] = []
        for entity in state.entities:
            if entity.entity_id != entity_id:
                entities.append(entity)
                continue
            quantity = entity.properties["position"]
            assert isinstance(quantity, Quantity)
            entities.append(replace(entity, properties={**entity.properties, "position": replace(quantity, value=position)}))
        return replace(state, entities=tuple(entities))
