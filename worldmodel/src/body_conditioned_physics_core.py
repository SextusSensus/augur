"""Canonical variable-body tensors for the Round 631 physics-reasoning core."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError

SCENE_SCHEMA = "worldmodel.body-conditioned-physics-scene.v1"
HEX64 = re.compile(r"[0-9a-f]{64}")
BODY_FEATURES = 24
RELATION_FEATURES = 13
JOINT_FEATURES = 10
CONTACT_FEATURES = 14
GOAL_FEATURES = 16
ACTION_FEATURES = 32


@dataclass(frozen=True)
class CoreCapacity:
    bodies: int = 16
    relations: int = 64
    joints: int = 32
    contacts: int = 32
    action_channels: int = 32


@dataclass(frozen=True)
class CanonicalSceneTensors:
    identity: Mapping[str, Any]
    body: np.ndarray
    body_type: np.ndarray
    body_mask: np.ndarray
    relation: np.ndarray
    relation_index: np.ndarray
    relation_type: np.ndarray
    relation_mask: np.ndarray
    joint: np.ndarray
    joint_index: np.ndarray
    joint_type: np.ndarray
    joint_mask: np.ndarray
    contact: np.ndarray
    contact_index: np.ndarray
    contact_mask: np.ndarray
    goal: np.ndarray
    goal_tolerance: np.ndarray
    goal_mask: np.ndarray
    action: np.ndarray
    action_mask: np.ndarray
    duration_s: np.ndarray
    canonical_sha256: str

    def arrays(self) -> dict[str, np.ndarray]:
        return {
            "body": self.body,
            "body_type": self.body_type,
            "body_mask": self.body_mask,
            "relation": self.relation,
            "relation_index": self.relation_index,
            "relation_type": self.relation_type,
            "relation_mask": self.relation_mask,
            "joint": self.joint,
            "joint_index": self.joint_index,
            "joint_type": self.joint_type,
            "joint_mask": self.joint_mask,
            "contact": self.contact,
            "contact_index": self.contact_index,
            "contact_mask": self.contact_mask,
            "goal": self.goal,
            "goal_tolerance": self.goal_tolerance,
            "goal_mask": self.goal_mask,
            "action": self.action,
            "action_mask": self.action_mask,
            "duration_s": self.duration_s,
        }


@dataclass(frozen=True)
class CanonicalSceneSequence:
    identity: Mapping[str, Any]
    state_receipts: tuple[str, ...]
    timestamps_ns: np.ndarray
    tensors: Mapping[str, np.ndarray]
    canonical_sha256: str


def _reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def _object(value: Any, fields: set[str], label: str) -> Mapping[str, Any]:
    _reject(not isinstance(value, Mapping) or set(value) != fields, f"{label} fields differ")
    return value


def _finite_vector(value: Any, size: int, label: str) -> list[float]:
    _reject(
        not isinstance(value, list)
        or len(value) != size
        or any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) for x in value),
        f"{label} must be a finite length-{size} vector",
    )
    return [float(x) for x in value]


def _integer(value: Any, minimum: int, label: str) -> int:
    _reject(not isinstance(value, int) or isinstance(value, bool) or value < minimum, f"{label} is invalid")
    return int(value)


def _type(value: Any, label: str) -> int:
    result = _integer(value, 0, label)
    _reject(result > 255, f"{label} exceeds uint8 taxonomy")
    return result


def _index_pair(value: Any, body_count: int, label: str) -> tuple[int, int]:
    _reject(not isinstance(value, list) or len(value) != 2, f"{label} must contain two body indices")
    left, right = (_integer(value[0], 0, label), _integer(value[1], 0, label))
    _reject(left >= body_count or right >= body_count, f"{label} references a missing body")
    return left, right


def _normalized_quaternion(value: Any, label: str) -> list[float]:
    q = _finite_vector(value, 4, label)
    norm = math.sqrt(sum(x * x for x in q))
    _reject(abs(norm - 1.0) > 1e-4, f"{label} is not normalized")
    q = [x / norm for x in q]
    if q[3] < 0.0:
        q = [-x for x in q]
    return q


def _positive_definite_inertia(value: Any, label: str) -> list[float]:
    v = _finite_vector(value, 6, label)
    xx, yy, zz, xy, xz, yz = v
    matrix = np.asarray([[xx, xy, xz], [xy, yy, yz], [xz, yz, zz]], dtype=np.float64)
    _reject(float(np.min(np.linalg.eigvalsh(matrix))) <= 0.0, f"{label} is not positive definite")
    return v


def _identity(value: Any) -> dict[str, Any]:
    fields = {
        "protocol_identity", "embodiment_id", "capability_manifest_sha256",
        "state_receipt", "session_id", "epoch", "timestamp_ns", "frame_id", "units",
    }
    item = _object(value, fields, "identity")
    for key in ("protocol_identity", "embodiment_id", "session_id", "frame_id"):
        _reject(not isinstance(item[key], str) or not item[key], f"identity {key} is invalid")
    for key in ("capability_manifest_sha256", "state_receipt"):
        _reject(not isinstance(item[key], str) or HEX64.fullmatch(item[key]) is None, f"identity {key} is invalid")
    epoch = _integer(item["epoch"], 0, "identity epoch")
    timestamp = _integer(item["timestamp_ns"], 0, "identity timestamp")
    expected_units = {
        "length": "m", "velocity": "m/s", "angle": "rad", "angular_velocity": "rad/s",
        "mass": "kg", "force": "N", "effort": "N*m", "impulse": "N*s", "time": "s",
    }
    _reject(item["units"] != expected_units, "identity units differ")
    return {**dict(item), "epoch": epoch, "timestamp_ns": timestamp}


def tensorize_scene(payload: Mapping[str, Any], capacity: CoreCapacity = CoreCapacity()) -> CanonicalSceneTensors:
    root_fields = {"schema", "identity", "bodies", "relations", "joints", "contacts", "goal", "action"}
    root = _object(payload, root_fields, "scene")
    _reject(root["schema"] != SCENE_SCHEMA, "scene schema differs")
    identity = _identity(root["identity"])
    bodies = root["bodies"]
    _reject(not isinstance(bodies, list) or not bodies or len(bodies) > capacity.bodies, "body count is invalid")

    body = np.zeros((capacity.bodies, BODY_FEATURES), dtype=np.float32)
    body_type = np.zeros(capacity.bodies, dtype=np.int64)
    body_mask = np.zeros(capacity.bodies, dtype=np.bool_)
    body_ids: set[str] = set()
    body_fields = {"id", "type", "position", "orientation_xyzw", "linear_velocity", "angular_velocity", "mass", "inertia", "geometry_summary", "valid"}
    for i, raw in enumerate(bodies):
        item = _object(raw, body_fields, f"body[{i}]")
        _reject(item["valid"] is not True, f"body[{i}] must be valid")
        _reject(not isinstance(item["id"], str) or not item["id"] or item["id"] in body_ids, f"body[{i}] id is invalid")
        body_ids.add(item["id"])
        mass = item["mass"]
        _reject(not isinstance(mass, (int, float)) or isinstance(mass, bool) or not math.isfinite(mass) or mass <= 0.0, f"body[{i}] mass is invalid")
        geometry = _finite_vector(item["geometry_summary"], 4, f"body[{i}] geometry")
        _reject(any(x < 0.0 for x in geometry), f"body[{i}] geometry is negative")
        values = (
            _finite_vector(item["position"], 3, f"body[{i}] position")
            + _normalized_quaternion(item["orientation_xyzw"], f"body[{i}] orientation")
            + _finite_vector(item["linear_velocity"], 3, f"body[{i}] linear velocity")
            + _finite_vector(item["angular_velocity"], 3, f"body[{i}] angular velocity")
            + [float(mass)]
            + _positive_definite_inertia(item["inertia"], f"body[{i}] inertia")
            + geometry
        )
        body[i] = np.asarray(values, dtype=np.float32)
        body_type[i] = _type(item["type"], f"body[{i}] type")
        body_mask[i] = True

    relation, relation_index, relation_type, relation_mask = _edge_tensors(
        root["relations"], capacity.relations, RELATION_FEATURES, len(bodies), "relation"
    )
    joint, joint_index, joint_type, joint_mask = _joint_tensors(root["joints"], capacity.joints, len(bodies))
    contact, contact_index, contact_mask = _contact_tensors(root["contacts"], capacity.contacts, len(bodies))
    goal, goal_tolerance, goal_mask = _goal_tensors(root["goal"])
    action, action_mask, duration = _action_tensors(root["action"], capacity.action_channels)

    arrays = {
        "body": body, "body_type": body_type, "body_mask": body_mask,
        "relation": relation, "relation_index": relation_index, "relation_type": relation_type,
        "relation_mask": relation_mask, "joint": joint, "joint_index": joint_index,
        "joint_type": joint_type, "joint_mask": joint_mask, "contact": contact,
        "contact_index": contact_index, "contact_mask": contact_mask, "goal": goal,
        "goal_tolerance": goal_tolerance, "goal_mask": goal_mask, "action": action,
        "action_mask": action_mask, "duration_s": duration,
    }
    digest = canonical_tensor_sha256(identity, arrays)
    return CanonicalSceneTensors(identity=identity, canonical_sha256=digest, **arrays)


def _edge_tensors(raw: Any, maximum: int, width: int, body_count: int, label: str):
    _reject(not isinstance(raw, list) or len(raw) > maximum, f"{label} count is invalid")
    values = np.zeros((maximum, width), np.float32); indices = np.zeros((maximum, 2), np.int64)
    types = np.zeros(maximum, np.int64); mask = np.zeros(maximum, np.bool_)
    fields = {"body_indices", "type", "relative_position", "relative_orientation_xyzw", "relative_linear_velocity", "relative_angular_velocity", "valid"}
    for i, candidate in enumerate(raw):
        item = _object(candidate, fields, f"{label}[{i}]")
        _reject(item["valid"] is not True, f"{label}[{i}] must be valid")
        indices[i] = _index_pair(item["body_indices"], body_count, f"{label}[{i}] indices")
        values[i] = np.asarray(_finite_vector(item["relative_position"], 3, f"{label}[{i}] position") + _normalized_quaternion(item["relative_orientation_xyzw"], f"{label}[{i}] orientation") + _finite_vector(item["relative_linear_velocity"], 3, f"{label}[{i}] linear velocity") + _finite_vector(item["relative_angular_velocity"], 3, f"{label}[{i}] angular velocity"), np.float32)
        types[i] = _type(item["type"], f"{label}[{i}] type"); mask[i] = True
    return values, indices, types, mask


def _joint_tensors(raw: Any, maximum: int, body_count: int):
    _reject(not isinstance(raw, list) or len(raw) > maximum, "joint count is invalid")
    values = np.zeros((maximum, JOINT_FEATURES), np.float32); indices = np.zeros((maximum, 2), np.int64)
    types = np.zeros(maximum, np.int64); mask = np.zeros(maximum, np.bool_)
    fields = {"body_indices", "type", "axis", "position", "velocity", "effort", "lower", "upper", "velocity_limit", "effort_limit", "valid"}
    for i, candidate in enumerate(raw):
        item = _object(candidate, fields, f"joint[{i}]"); _reject(item["valid"] is not True, f"joint[{i}] must be valid")
        indices[i] = _index_pair(item["body_indices"], body_count, f"joint[{i}] indices")
        axis = _finite_vector(item["axis"], 3, f"joint[{i}] axis"); norm = math.sqrt(sum(x*x for x in axis)); _reject(abs(norm-1.0)>1e-4, f"joint[{i}] axis is not normalized")
        scalars = _finite_vector([item[k] for k in ("position","velocity","effort","lower","upper","velocity_limit","effort_limit")], 7, f"joint[{i}] scalars")
        _reject(scalars[3] > scalars[4] or scalars[5] <= 0.0 or scalars[6] <= 0.0, f"joint[{i}] limits are invalid")
        values[i] = np.asarray([x/norm for x in axis] + scalars, np.float32); types[i] = _type(item["type"], f"joint[{i}] type"); mask[i] = True
    return values, indices, types, mask


def _contact_tensors(raw: Any, maximum: int, body_count: int):
    _reject(not isinstance(raw, list) or len(raw) > maximum, "contact count is invalid")
    values = np.zeros((maximum, CONTACT_FEATURES), np.float32); indices = np.zeros((maximum, 2), np.int64); mask = np.zeros(maximum, np.bool_)
    fields = {"body_indices", "point", "normal", "gap", "relative_velocity", "impulse", "friction", "valid"}
    for i, candidate in enumerate(raw):
        item = _object(candidate, fields, f"contact[{i}]"); _reject(item["valid"] is not True, f"contact[{i}] must be valid")
        indices[i] = _index_pair(item["body_indices"], body_count, f"contact[{i}] indices")
        normal = _finite_vector(item["normal"], 3, f"contact[{i}] normal"); norm = math.sqrt(sum(x*x for x in normal)); _reject(abs(norm-1.0)>1e-4, f"contact[{i}] normal is not normalized")
        gap = _finite_vector([item["gap"]], 1, f"contact[{i}] gap")
        friction = _finite_vector([item["friction"]], 1, f"contact[{i}] friction"); _reject(friction[0] < 0.0, f"contact[{i}] friction is negative")
        values[i] = np.asarray(_finite_vector(item["point"],3,f"contact[{i}] point") + [x/norm for x in normal] + gap + _finite_vector(item["relative_velocity"],3,f"contact[{i}] relative velocity") + _finite_vector(item["impulse"],3,f"contact[{i}] impulse") + friction, np.float32); mask[i] = True
    return values, indices, mask


def _goal_tensors(raw: Any):
    item = _object(raw, {"target", "tolerance", "mask"}, "goal")
    target = np.asarray(_finite_vector(item["target"], GOAL_FEATURES, "goal target"), np.float32)
    tolerance = np.asarray(_finite_vector(item["tolerance"], GOAL_FEATURES, "goal tolerance"), np.float32)
    _reject(any(x < 0.0 for x in tolerance), "goal tolerance is negative")
    mask = _binary_mask(item["mask"], GOAL_FEATURES, "goal mask")
    _reject(bool(np.any((~mask) & ((target != 0.0) | (tolerance != 0.0)))), "masked goal channels must be zero")
    return target, tolerance, mask


def _binary_mask(raw: Any, size: int, label: str) -> np.ndarray:
    _reject(not isinstance(raw, list) or len(raw) != size or any(type(x) is not bool for x in raw), f"{label} differs")
    return np.asarray(raw, np.bool_)


def _action_tensors(raw: Any, size: int):
    item = _object(raw, {"values", "mask", "duration_s"}, "action")
    values = np.asarray(_finite_vector(item["values"], size, "action values"), np.float32)
    mask = _binary_mask(item["mask"], size, "action mask")
    _reject(bool(np.any((~mask) & (values != 0.0))), "masked action channels must be zero")
    duration = _finite_vector([item["duration_s"]], 1, "action duration")[0]
    _reject(duration <= 0.0 or duration > 10.0, "action duration is outside the bounded contract")
    return values, mask, np.asarray([duration], np.float32)


def canonical_tensor_sha256(identity: Mapping[str, Any], arrays: Mapping[str, np.ndarray]) -> str:
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())
    for name in sorted(arrays):
        value = np.ascontiguousarray(arrays[name])
        digest.update(name.encode()); digest.update(b"\0"); digest.update(value.dtype.str.encode()); digest.update(b"\0")
        digest.update(json.dumps(list(value.shape), separators=(",", ":")).encode()); digest.update(b"\0"); digest.update(value.tobytes(order="C"))
    return digest.hexdigest()


def stack_scene_sequence(scenes: Sequence[CanonicalSceneTensors]) -> CanonicalSceneSequence:
    """Stack one causal episode while refusing cross-identity or replay composition."""
    _reject(not isinstance(scenes, Sequence) or isinstance(scenes, (str, bytes)) or not scenes, "scene sequence is empty")
    _reject(any(not isinstance(scene, CanonicalSceneTensors) for scene in scenes), "scene sequence contains a noncanonical item")
    first = scenes[0].identity
    bound = ("protocol_identity", "embodiment_id", "capability_manifest_sha256", "session_id", "epoch", "frame_id", "units")
    for index, scene in enumerate(scenes[1:], start=1):
        for field in bound:
            _reject(scene.identity[field] != first[field], f"sequence identity mismatch at {index}:{field}")
    receipts = tuple(str(scene.identity["state_receipt"]) for scene in scenes)
    _reject(len(set(receipts)) != len(receipts), "sequence reuses a state receipt")
    timestamps = np.asarray([int(scene.identity["timestamp_ns"]) for scene in scenes], dtype=np.int64)
    _reject(any(int(timestamps[i]) >= int(timestamps[i + 1]) for i in range(len(timestamps) - 1)), "sequence timestamps are not strictly increasing")
    names = tuple(scenes[0].arrays())
    _reject(any(tuple(scene.arrays()) != names for scene in scenes), "sequence tensor fields differ")
    stacked = {name: np.stack([scene.arrays()[name] for scene in scenes], axis=0) for name in names}
    sequence_identity = {key:first[key] for key in bound}
    receipt_payload = {**sequence_identity, "state_receipts":list(receipts), "timestamps_ns":[int(x) for x in timestamps]}
    digest = canonical_tensor_sha256(receipt_payload, stacked)
    return CanonicalSceneSequence(identity=sequence_identity, state_receipts=receipts, timestamps_ns=timestamps, tensors=stacked, canonical_sha256=digest)


def load_round631_spec(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    _reject(value.get("schema") != "worldmodel.round631.body-conditioned-physics-reasoning-core.v1", "Round 631 spec differs")
    expected = {"body_features":BODY_FEATURES,"relation_features":RELATION_FEATURES,"joint_features":JOINT_FEATURES,"contact_features":CONTACT_FEATURES,"goal_features":GOAL_FEATURES,"action_features":ACTION_FEATURES}
    _reject(value.get("tensor_dimensions") != expected, "Round 631 tensor dimensions differ")
    return value


__all__ = ["ACTION_FEATURES", "BODY_FEATURES", "CONTACT_FEATURES", "CanonicalSceneSequence", "CanonicalSceneTensors", "CoreCapacity", "GOAL_FEATURES", "JOINT_FEATURES", "RELATION_FEATURES", "SCENE_SCHEMA", "canonical_tensor_sha256", "load_round631_spec", "stack_scene_sequence", "tensorize_scene"]
