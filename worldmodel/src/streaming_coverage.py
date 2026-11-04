"""Bounded-memory record-derived coverage for recursive physical datasets."""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any, Iterator, Mapping

from .contracts import ContractValidationError


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stream_top_level_array(path: Path, key: str = "rows", chunk_bytes: int = 65536) -> Iterator[tuple[dict[str, Any], int]]:
    """Yield objects from one named top-level JSON array with bounded buffering."""
    decoder = json.JSONDecoder()
    marker = f'"{key}"'
    with path.open("r", encoding="utf-8") as handle:
        buffer = ""; found = False; eof = False; maximum = 0
        while not found:
            chunk = handle.read(chunk_bytes)
            if not chunk:
                raise ContractValidationError(f"JSON does not contain top-level {key!r} array")
            buffer += chunk; maximum = max(maximum, len(buffer.encode("utf-8")))
            index = buffer.find(marker)
            if index < 0:
                buffer = buffer[-len(marker):]
                continue
            bracket = buffer.find("[", index + len(marker))
            if bracket < 0:
                buffer = buffer[index:]
                continue
            buffer = buffer[bracket + 1:]; found = True
        while True:
            buffer = buffer.lstrip()
            if buffer.startswith("]"):
                return
            if buffer.startswith(","):
                buffer = buffer[1:].lstrip()
                if buffer.startswith("]"):
                    return
            while True:
                try:
                    value, end = decoder.raw_decode(buffer)
                    break
                except json.JSONDecodeError:
                    chunk = handle.read(chunk_bytes)
                    if not chunk:
                        eof = True
                        break
                    buffer += chunk; maximum = max(maximum, len(buffer.encode("utf-8")))
                    buffer = buffer.lstrip()
                    if buffer.startswith(","):
                        buffer = buffer[1:].lstrip()
                    if buffer.startswith("]"):
                        return
            if eof:
                raise ContractValidationError(f"truncated or invalid {key!r} array near {buffer[:120]!r}")
            if not isinstance(value, dict):
                raise ContractValidationError(f"{key!r} entries must be objects")
            yield value, maximum
            buffer = buffer[end:]


def _finite(values, label):
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in values):
        raise ContractValidationError(f"{label} contains nonfinite or nonnumeric values")


def derive_coverage(round144: Path, role_manifest: Path, round149: Path, maximum_buffer_bytes: int) -> dict[str, Any]:
    roles_doc = json.loads(role_manifest.read_text(encoding="utf-8"))
    roles = {(g["iterations"], g["cone_friction"], g["friction"]): g["role"] for g in roles_doc["groups"]}
    role_programs = Counter(); role_transitions = Counter(); actions = set(); settings = set(); depths = set()
    contacts = Counter(); max_position = 0.0; max_speed = 0.0; parser_max = 0; rows144 = 0
    for row, used in stream_top_level_array(round144):
        parser_max = max(parser_max, used); rows144 += 1
        role = roles.get((row.get("iterations"), row.get("cone_friction"), row.get("friction")))
        if role not in {"fit", "calibration"}:
            raise ContractValidationError("Round 144 row lacks an authorized role")
        trace = row.get("transition_trace")
        if not isinstance(trace, list) or len(trace) != 10:
            raise ContractValidationError("Round 144 transition trace must have depth ten")
        role_programs[role] += 1; role_transitions[role] += len(trace); settings.add((row["iterations"], row["cone_friction"]))
        for index, step in enumerate(trace):
            action = step.get("action"); actions.add(action); depths.add(index)
            pre, post = step.get("pre_state", {}), step.get("post_state", {})
            vectors = [pre.get("robot_position_m"), pre.get("object_position_m"), pre.get("object_velocity_m_s"), post.get("robot_position_m"), post.get("object_position_m"), post.get("object_velocity_m_s"), step.get("action_vector_m_s")]
            if any(not isinstance(v, list) or len(v) != 2 for v in vectors): raise ContractValidationError("Round 144 state/action vector shape is invalid")
            for vector in vectors: _finite(vector, "Round 144 vector")
            max_position = max(max_position, *(abs(x) for v in vectors[:2]+vectors[3:5] for x in v))
            max_speed = max(max_speed, math.hypot(*pre["object_velocity_m_s"]), math.hypot(*post["object_velocity_m_s"]))
            contacts["contact" if step.get("contact_occurred") is True else "noncontact"] += 1
    rows149 = 0; branch_counts = Counter()
    for row, used in stream_top_level_array(round149):
        parser_max = max(parser_max, used); rows149 += 1
        key = row.get("source_key", {}); branch = key.get("branch_step"); branch_counts[branch] += 1; depths.add(branch)
        if roles.get((key.get("iterations"), key.get("cone_friction"), key.get("friction"))) != "fit":
            raise ContractValidationError("Round 149 row is not source-fit")
        actions.add(row.get("action")); settings.add((key.get("iterations"), key.get("cone_friction")))
        request = row.get("initialization_request", {}); realized = row.get("realized_transition", {}); post = realized.get("post_state", {})
        vectors = [request.get("robot_position_m"), request.get("object_position_m"), request.get("object_velocity_m_s"), post.get("robot_position_m"), post.get("object_position_m"), post.get("object_velocity_m_s"), row.get("action_vector_m_s")]
        if any(not isinstance(v, list) or len(v) != 2 for v in vectors): raise ContractValidationError("Round 149 state/action vector shape is invalid")
        for vector in vectors: _finite(vector, "Round 149 vector")
        max_position = max(max_position, *(abs(x) for v in vectors[:2]+vectors[3:5] for x in v))
        max_speed = max(max_speed, math.hypot(*request["object_velocity_m_s"]), math.hypot(*post["object_velocity_m_s"]))
        contacts["contact" if realized.get("contact_occurred") is True else "noncontact"] += 1
    if parser_max > maximum_buffer_bytes:
        raise ContractValidationError(f"streaming parser buffer {parser_max} exceeds limit {maximum_buffer_bytes}")
    if rows144 != 17280 or role_programs != Counter({"fit": 9720, "calibration": 7560}) or role_transitions != Counter({"fit": 97200, "calibration": 75600}):
        raise ContractValidationError("Round 144 role-derived counts are incompatible")
    if rows149 != 87480 or branch_counts != Counter({x: 9720 for x in range(1, 10)}):
        raise ContractValidationError("Round 149 record-derived branch counts are incompatible")
    if None in actions or depths != set(range(10)):
        raise ContractValidationError("action or depth coverage is incomplete")
    return {
        "rows_streamed": {"round144_programs": rows144, "round149_interventions": rows149},
        "roles": {"fit_observational": role_transitions["fit"], "fit_on_policy": rows149, "calibration": role_transitions["calibration"], "test": 0},
        "coverage": {
            "programs": rows144,
            "distinct_actions": len(actions),
            "mechanism_settings": len(settings),
            "branch_depths": list(range(1, 10)),
            "contact_records": contacts["contact"],
            "noncontact_records": contacts["noncontact"],
            "maximum_abs_position_m": max_position,
            "maximum_object_speed_m_s": max_speed,
        },
        "action_names": sorted(actions),
        "setting_names": [f"i{x[0]}-c{x[1]}" for x in sorted(settings)],
        "parser": {"maximum_buffer_bytes": parser_max, "configured_limit_bytes": maximum_buffer_bytes, "full_population_bytes": round144.stat().st_size + round149.stat().st_size},
    }


def dataset_manifest(identity: Mapping[str, Any], coverage: Mapping[str, Any], hashes: Mapping[str, str]) -> dict[str, Any]:
    return {
        "schema_version": "worldmodel-recursive-dataset-manifest/1.0",
        "dataset": dict(identity),
        "contract": {"state_schema": "structured-planar-physical-state/1.0", "action_schema": "cartesian-velocity-action/1.0", "frame": "world", "length_unit": "m", "velocity_unit": "m/s", "time_unit": "s", "impulse_unit": "N*s", "control_dt_s": 0.2},
        "required_fields": ["robot_position_m", "object_position_m", "object_velocity_m_s", "action_vector_m_s", "duration_s", "contact_occurred", "normal_impulse_n_s", "mechanism_fingerprint"],
        "roles": coverage["roles"], "coverage": coverage["coverage"],
        "artifacts": [
            {"role": "observational_and_calibration", "sha256": hashes["round144_population"]},
            {"role": "fit_on_policy", "sha256": hashes["round149_population"]},
        ],
    }


__all__ = ["dataset_manifest", "derive_coverage", "stream_top_level_array"]
