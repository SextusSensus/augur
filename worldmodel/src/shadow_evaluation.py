"""Paired, regime-conditional shadow evaluation and rollback qualification."""
from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from typing import Mapping, Sequence

from .contracts import ContractValidationError
from .sealed_evaluation import canonical

REGIMES = ("contact", "non_contact", "low_speed", "high_speed", "near_boundary")
ROW_KEYS = {
    "trajectory_id",
    "regime",
    "action_digest",
    "incumbent_loss",
    "candidate_loss",
    "incumbent_safety_bound",
    "candidate_safety_bound",
    "candidate_selected_action",
    "command_executed",
}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _actor(value: object, role: str) -> dict:
    if not isinstance(value, Mapping) or set(value) != {"entity_id", "role"}:
        raise ContractValidationError("authority identity is malformed")
    if value["role"] != role or not isinstance(value["entity_id"], str) or not value["entity_id"]:
        raise ContractValidationError("authority role is invalid")
    return dict(value)


def _finite_probability(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ContractValidationError(f"{label} must be finite numeric")
    number = float(value)
    if not 0.0 <= number <= 1.0:
        raise ContractValidationError(f"{label} must be in [0, 1]")
    return number


def _validate_promotion(promotion: object) -> Mapping:
    if not isinstance(promotion, Mapping):
        raise ContractValidationError("promotion is malformed")
    required = {
        "schema_version", "proposal_id", "validation_id", "superseded_calibrator_id",
        "candidate_calibrator_id", "promoter", "status", "authority", "promotion_id",
    }
    if set(promotion) != required or promotion.get("schema_version") != "worldmodel-recalibration-promotion/1.0":
        raise ContractValidationError("promotion schema is invalid")
    if promotion.get("promotion_id") != _identity(promotion, "promotion_id") or promotion.get("status") != "shadow_candidate":
        raise ContractValidationError("promotion identity or status is invalid")
    expected_authority = {
        "promoted_to_shadow": True, "runtime_active": False, "command_executed": False,
        "simulation_eligible": False, "hardware_approved": False,
    }
    if promotion.get("authority") != expected_authority:
        raise ContractValidationError("promotion exceeds shadow authority")
    return promotion


def evaluate_shadow(
    promotion: Mapping,
    rows: Sequence[Mapping],
    evaluator: Mapping,
    dataset_sha256: str,
    *,
    alpha: float = 0.05,
    minimum_regime_support: int = 100,
) -> dict:
    """Evaluate paired bounded losses with simultaneous regime-wise bounds."""
    promotion = _validate_promotion(promotion)
    evaluator = _actor(evaluator, "independent_shadow_evaluator")
    if evaluator["entity_id"] == promotion["promoter"]["entity_id"]:
        raise ContractValidationError("promoter cannot evaluate its own shadow candidate")
    if not _hex(dataset_sha256, 64):
        raise ContractValidationError("shadow dataset identity is invalid")
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not math.isfinite(alpha) or not 0.0 < alpha < 1.0:
        raise ContractValidationError("alpha must be in (0, 1)")
    if isinstance(minimum_regime_support, bool) or not isinstance(minimum_regime_support, int) or minimum_regime_support < 100:
        raise ContractValidationError("minimum regime support must be at least 100")
    if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)) or not rows:
        raise ContractValidationError("paired shadow rows are required")
    if hashlib.sha256(canonical(rows)).hexdigest() != dataset_sha256:
        raise ContractValidationError("shadow dataset content does not match its identity")

    differences = defaultdict(list)
    seen = set()
    safety_preserved = True
    for row in rows:
        if not isinstance(row, Mapping) or set(row) != ROW_KEYS:
            raise ContractValidationError("shadow row schema is invalid")
        trajectory_id = row["trajectory_id"]
        if not _hex(trajectory_id, 16) or trajectory_id in seen:
            raise ContractValidationError("trajectory identities must be unique hexadecimal values")
        seen.add(trajectory_id)
        if row["regime"] not in REGIMES or not _hex(row["action_digest"], 64):
            raise ContractValidationError("regime or paired action identity is invalid")
        incumbent_loss = _finite_probability(row["incumbent_loss"], "incumbent loss")
        candidate_loss = _finite_probability(row["candidate_loss"], "candidate loss")
        incumbent_bound = _finite_probability(row["incumbent_safety_bound"], "incumbent safety bound")
        candidate_bound = _finite_probability(row["candidate_safety_bound"], "candidate safety bound")
        if row["candidate_selected_action"] is not False or row["command_executed"] is not False:
            raise ContractValidationError("shadow candidate affected execution")
        differences[row["regime"]].append(candidate_loss - incumbent_loss)
        safety_preserved = safety_preserved and candidate_bound >= incumbent_bound

    regime_results = {}
    all_noninferior = True
    k = len(REGIMES)
    for regime in REGIMES:
        values = differences[regime]
        n = len(values)
        mean = sum(values) / n if n else None
        radius = math.sqrt(2.0 * math.log(k / alpha) / n) if n else None
        upper = mean + radius if n else None
        passed = n >= minimum_regime_support and upper is not None and upper <= 0.0
        regime_results[regime] = {
            "paired_trajectories": n,
            "mean_candidate_minus_incumbent_loss": mean,
            "simultaneous_upper_bound": upper,
            "noninferior": passed,
        }
        all_noninferior = all_noninferior and passed

    qualified = all_noninferior and safety_preserved
    report = {
        "schema_version": "worldmodel-paired-shadow-evaluation/1.0",
        "promotion_id": promotion["promotion_id"],
        "incumbent_calibrator_id": promotion["superseded_calibrator_id"],
        "candidate_calibrator_id": promotion["candidate_calibrator_id"],
        "dataset_sha256": dataset_sha256,
        "evaluator": evaluator,
        "test": {
            "name": "simultaneous_one_sided_hoeffding_paired_noninferiority",
            "familywise_alpha": float(alpha),
            "regimes": k,
            "minimum_regime_support": minimum_regime_support,
            "loss_difference_range": [-1.0, 1.0],
        },
        "regime_results": regime_results,
        "safety_bounds_preserved": safety_preserved,
        "qualified_for_shadow_only": qualified,
        "blockers": [] if qualified else ["shadow_noninferiority_or_safety_failed"],
        "authority": {
            "runtime_active": False, "activation_authorized": False, "rollback_executed": False,
            "command_executed": False, "simulation_eligible": False, "hardware_approved": False,
        },
    }
    report["shadow_evaluation_id"] = _identity(report, "shadow_evaluation_id")
    return report


def qualify_rollback(
    promotion: Mapping,
    evaluation: Mapping,
    incumbent_artifact_sha256: str,
    candidate_artifact_sha256: str,
    drill: Mapping,
    qualifier: Mapping,
    *,
    maximum_recovery_seconds: float = 30.0,
) -> dict:
    """Record a restoration drill without executing or authorizing rollback."""
    promotion = _validate_promotion(promotion)
    qualifier = _actor(qualifier, "independent_rollback_qualifier")
    if qualifier["entity_id"] in {promotion["promoter"]["entity_id"], evaluation.get("evaluator", {}).get("entity_id")}:
        raise ContractValidationError("rollback qualification authority is not independent")
    if not isinstance(evaluation, Mapping) or evaluation.get("shadow_evaluation_id") != _identity(evaluation, "shadow_evaluation_id"):
        raise ContractValidationError("shadow evaluation identity is invalid")
    if evaluation.get("promotion_id") != promotion["promotion_id"] or evaluation.get("qualified_for_shadow_only") is not True:
        raise ContractValidationError("shadow evaluation is not qualified or is misbound")
    if not _hex(incumbent_artifact_sha256, 64) or not _hex(candidate_artifact_sha256, 64):
        raise ContractValidationError("rollback artifact identity is invalid")
    expected_drill = {"restored_artifact_sha256", "expected_incumbent_sha256", "recovery_seconds", "command_executed"}
    if not isinstance(drill, Mapping) or set(drill) != expected_drill:
        raise ContractValidationError("rollback drill schema is invalid")
    recovery = drill["recovery_seconds"]
    if isinstance(recovery, bool) or not isinstance(recovery, (int, float)) or not math.isfinite(recovery) or recovery < 0.0:
        raise ContractValidationError("recovery duration is invalid")
    if isinstance(maximum_recovery_seconds, bool) or not isinstance(maximum_recovery_seconds, (int, float)) or not math.isfinite(maximum_recovery_seconds) or maximum_recovery_seconds <= 0.0:
        raise ContractValidationError("recovery objective is invalid")
    digest_restored = (
        drill["restored_artifact_sha256"] == incumbent_artifact_sha256
        and drill["expected_incumbent_sha256"] == incumbent_artifact_sha256
    )
    qualified = digest_restored and recovery <= maximum_recovery_seconds and drill["command_executed"] is False
    result = {
        "schema_version": "worldmodel-rollback-qualification/1.0",
        "promotion_id": promotion["promotion_id"],
        "shadow_evaluation_id": evaluation["shadow_evaluation_id"],
        "incumbent_artifact_sha256": incumbent_artifact_sha256,
        "candidate_artifact_sha256": candidate_artifact_sha256,
        "qualifier": qualifier,
        "drill": dict(drill),
        "maximum_recovery_seconds": float(maximum_recovery_seconds),
        "rollback_qualified": qualified,
        "rollback_executed": False,
        "activation_authorized": False,
        "blockers": [] if qualified else ["rollback_drill_failed"],
        "authority": {
            "runtime_active": False, "command_executed": False,
            "simulation_eligible": False, "hardware_approved": False,
        },
    }
    result["rollback_qualification_id"] = _identity(result, "rollback_qualification_id")
    return result


def activate(*_):
    raise ContractValidationError("shadow evidence cannot authorize activation")


__all__ = ["REGIMES", "activate", "evaluate_shadow", "qualify_rollback"]
