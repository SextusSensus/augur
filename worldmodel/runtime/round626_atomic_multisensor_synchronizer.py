#!/usr/bin/env python3
"""Fail-closed atomic fusion of asynchronous Round 626 nonvisual telemetry."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping


FRAME_FIELDS = {
    "schema", "protocol_identity", "source_id", "modality", "sequence",
    "source_time_s", "receive_time_s", "frame_id", "payload", "payload_digest",
    "physical_execution_authorized",
}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Mapping[str, Any], excluded: tuple[str, ...] = ()) -> str:
    return hashlib.sha256(canonical({key: item for key, item in value.items() if key not in excluded})).hexdigest()


def finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def finite_vector(value: Any, size: int) -> bool:
    return isinstance(value, list) and len(value) == size and all(finite(item) for item in value)


def covariance_psd(value: Any) -> bool:
    if not finite_vector(value, 6):
        return False
    xx, xy, xz, yy, yz, zz = (float(item) for item in value)
    tolerance = 1e-15
    principal_2 = (xx * yy - xy * xy, xx * zz - xz * xz, yy * zz - yz * yz)
    determinant = xx * yy * zz + 2.0 * xy * xz * yz - xx * yz * yz - yy * xz * xz - zz * xy * xy
    return xx >= 0.0 and yy >= 0.0 and zz >= 0.0 and all(item >= -tolerance for item in principal_2) and determinant >= -tolerance


def norm(values: list[float]) -> float:
    return math.sqrt(sum(float(value) ** 2 for value in values))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def respond(value: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


class Synchronizer:
    def __init__(self, protocol: Mapping[str, Any], session_id: str) -> None:
        require(bool(session_id), "session id")
        self.protocol = protocol
        self.session_id = session_id
        self.frames: dict[str, dict[str, Any]] = {}
        self.sequences: dict[str, int] = {}
        self.offsets: dict[str, float] = {}
        self.offset_samples: dict[str, tuple[float, float]] = {}
        self.objects: dict[str, dict[str, Any]] = {}
        self.snapshot_sequence = -1
        self.last_snapshot_time = -math.inf

    def validate_payload(self, modality: str, payload: Any) -> None:
        require(isinstance(payload, dict), "payload schema")
        limits = self.protocol["limits"]
        if modality == "encoder":
            require(set(payload) == {"joint_position_m", "joint_velocity_m_s", "joint_effort_n"}, "encoder fields")
            require(all(finite(payload[key]) for key in payload), "encoder finite")
            require(abs(float(payload["joint_position_m"])) <= limits["joint_position_abs_m"], "joint position")
            require(abs(float(payload["joint_velocity_m_s"])) <= limits["joint_velocity_abs_m_s"], "joint velocity")
            require(abs(float(payload["joint_effort_n"])) <= limits["joint_effort_abs_n"], "joint effort")
        elif modality == "imu":
            expected = {"base_orientation_xyzw", "base_linear_velocity_world_m_s", "base_angular_velocity_world_rad_s",
                        "linear_velocity_covariance", "angular_velocity_covariance"}
            require(set(payload) == expected, "imu fields")
            require(finite_vector(payload["base_orientation_xyzw"], 4), "orientation")
            require(abs(norm(payload["base_orientation_xyzw"]) - 1.0) <= 1e-9, "orientation norm")
            require(finite_vector(payload["base_linear_velocity_world_m_s"], 3), "linear velocity")
            require(finite_vector(payload["base_angular_velocity_world_rad_s"], 3), "angular velocity")
            require(norm(payload["base_linear_velocity_world_m_s"]) <= limits["base_linear_speed_abs_m_s"], "linear speed")
            require(norm(payload["base_angular_velocity_world_rad_s"]) <= limits["base_angular_speed_abs_rad_s"], "angular speed")
            require(covariance_psd(payload["linear_velocity_covariance"]), "linear covariance PSD")
            require(covariance_psd(payload["angular_velocity_covariance"]), "angular covariance PSD")
        elif modality == "contact":
            require(set(payload) == {"contact_id", "active", "normal_impulse_n_s", "friction_coefficient"}, "contact fields")
            require(isinstance(payload["contact_id"], str) and isinstance(payload["active"], bool), "contact identity")
            require(finite(payload["normal_impulse_n_s"]) and finite(payload["friction_coefficient"]), "contact finite")
            require(0.0 <= float(payload["normal_impulse_n_s"]) <= limits["contact_impulse_abs_n_s"], "contact impulse")
            require(limits["friction_min"] <= float(payload["friction_coefficient"]) <= limits["friction_max"], "friction")
        elif modality == "proximity_object":
            require(set(payload) == {"objects"} and isinstance(payload["objects"], list), "proximity fields")
            require(len(payload["objects"]) <= limits["maximum_objects"], "object count")
            seen: set[str] = set()
            fields = {"object_id", "position_world_m", "velocity_world_m_s", "extent_m", "visible",
                      "position_covariance", "velocity_covariance"}
            for item in payload["objects"]:
                require(isinstance(item, dict) and set(item) == fields, "object fields")
                object_id = item["object_id"]
                require(isinstance(object_id, str) and object_id and object_id not in seen, "object identity")
                seen.add(object_id)
                require(finite_vector(item["position_world_m"], 3) and finite_vector(item["velocity_world_m_s"], 3), "object kinematics")
                require(finite_vector(item["extent_m"], 3) and isinstance(item["visible"], bool), "object geometry")
                require(max(abs(float(value)) for value in item["position_world_m"]) <= limits["object_position_abs_m"], "object position")
                require(norm(item["velocity_world_m_s"]) <= limits["object_velocity_abs_m_s"], "object velocity")
                require(all(limits["object_extent_min_m"] <= float(value) <= limits["object_extent_max_m"] for value in item["extent_m"]), "object extent")
                require(covariance_psd(item["position_covariance"]) and covariance_psd(item["velocity_covariance"]), "object covariance PSD")
        else:
            raise ValueError("modality")

    def ingest(self, frame: Any) -> dict[str, Any]:
        require(isinstance(frame, dict) and set(frame) == FRAME_FIELDS, "frame fields")
        require(frame["schema"] == "worldmodel.live-sensor-frame.v1", "frame schema")
        require(frame["protocol_identity"] == self.protocol["protocol_identity"], "protocol identity")
        require(frame["physical_execution_authorized"] is False, "frame authority")
        modality = frame["modality"]
        require(modality in self.protocol["rates_hz"], "modality")
        require(frame["source_id"] == f"virtual-{modality}-1", "source identity")
        require(frame["frame_id"] == ("base" if modality == "encoder" else "world"), "coordinate frame")
        require(isinstance(frame["sequence"], int) and not isinstance(frame["sequence"], bool), "sequence type")
        require(frame["sequence"] == self.sequences.get(modality, -1) + 1, "sequence continuity")
        require(finite(frame["source_time_s"]) and finite(frame["receive_time_s"]), "frame time")
        require(frame["payload_digest"] == digest(frame, ("payload_digest",)), "payload digest")
        self.validate_payload(modality, frame["payload"])
        source_time = float(frame["source_time_s"])
        receive_time = float(frame["receive_time_s"])
        observed_offset = receive_time - source_time
        clock = self.protocol["clock"]
        require(abs(observed_offset) <= float(clock["maximum_clock_offset_abs_s"]), "clock offset")
        if modality in self.offset_samples:
            previous_source, previous_offset = self.offset_samples[modality]
            elapsed = source_time - previous_source
            require(elapsed > 0.0, "source time reorder")
            drift = (observed_offset - previous_offset) / elapsed
            require(abs(drift) <= float(clock["maximum_clock_drift_abs_s_per_s"]) + 1e-15, "clock drift")
        candidate_objects = copy.deepcopy(self.objects)
        if modality == "proximity_object":
            for item in frame["payload"]["objects"]:
                candidate_objects[item["object_id"]] = {
                    **copy.deepcopy(item), "measurement_time_s": receive_time,
                    "measurement_sequence": frame["sequence"],
                }
        self.frames[modality] = copy.deepcopy(frame)
        self.sequences[modality] = frame["sequence"]
        self.offsets[modality] = observed_offset
        self.offset_samples[modality] = (source_time, observed_offset)
        self.objects = candidate_objects
        return {"status": "accepted", "modality": modality, "sequence": frame["sequence"],
                "state_advanced": True, "physical_execution_authorized": False}

    def snapshot(self, sequence: Any, target_time: Any) -> dict[str, Any]:
        require(isinstance(sequence, int) and not isinstance(sequence, bool), "snapshot sequence")
        require(sequence == self.snapshot_sequence + 1, "snapshot sequence continuity")
        require(finite(target_time) and float(target_time) > self.last_snapshot_time, "snapshot time")
        target = float(target_time)
        required = set(self.protocol["rates_hz"])
        require(set(self.frames) == required, "missing channel")
        corrected_times: dict[str, float] = {}
        ages: dict[str, float] = {}
        for modality, frame in self.frames.items():
            corrected = float(frame["source_time_s"]) + self.offsets[modality]
            age = target - corrected
            require(age >= -float(self.protocol["clock"]["maximum_future_lead_s"]), "future frame")
            require(age <= float(self.protocol["clock"]["maximum_source_age_s"]) + 1e-15, "stale frame")
            corrected_times[modality] = corrected
            ages[modality] = max(0.0, age)
        require(max(corrected_times.values()) - min(corrected_times.values()) <=
                float(self.protocol["clock"]["maximum_cross_channel_skew_s"]) + 1e-15, "cross-channel skew")
        encoder = self.frames["encoder"]["payload"]
        imu = self.frames["imu"]["payload"]
        contact = self.frames["contact"]["payload"]
        encoder_age = ages["encoder"]
        joint_position = float(encoder["joint_position_m"]) + float(encoder["joint_velocity_m_s"]) * encoder_age
        objects: list[dict[str, Any]] = []
        for object_id in sorted(self.objects):
            item = self.objects[object_id]
            age = target - float(item["measurement_time_s"])
            if age > float(self.protocol["limits"]["maximum_occlusion_age_s"]) + 1e-15:
                continue
            position = [float(p) + age * float(v) for p, v in zip(item["position_world_m"], item["velocity_world_m_s"])]
            position_covariance = [float(p) + age * age * float(v) for p, v in
                                   zip(item["position_covariance"], item["velocity_covariance"])]
            objects.append({
                "object_id": object_id, "position_world_m": position,
                "velocity_world_m_s": item["velocity_world_m_s"], "extent_m": item["extent_m"],
                "visible": bool(age <= 1e-15 and item["visible"]), "age_s": age,
                "provenance": "measured" if age <= 1e-15 else "propagated",
                "position_covariance": position_covariance,
                "velocity_covariance": item["velocity_covariance"],
            })
        require(bool(objects), "unresolved object support")
        state = {
            "schema": "worldmodel.synchronized-environment-state.v1",
            "protocol_identity": self.protocol["protocol_identity"], "session_id": self.session_id,
            "sequence": sequence, "target_time_s": target,
            "base_position_world_m": [0.0, 0.0, 0.0],
            "base_orientation_xyzw": imu["base_orientation_xyzw"],
            "base_linear_velocity_world_m_s": imu["base_linear_velocity_world_m_s"],
            "base_angular_velocity_world_rad_s": imu["base_angular_velocity_world_rad_s"],
            "joint_position_m": joint_position, "joint_velocity_m_s": encoder["joint_velocity_m_s"],
            "joint_effort_n": encoder["joint_effort_n"], "contact": contact,
            "objects": objects, "channel_age_s": ages,
            "channel_provenance": {key: ("measured" if value <= 1e-15 else "propagated") for key, value in ages.items()},
            "source_frame_digests": {key: self.frames[key]["payload_digest"] for key in sorted(self.frames)},
            "fusion_execution_authorized": False, "physical_execution_authorized": False,
        }
        sealed = {**state, "state_identity": digest(state)}
        self.snapshot_sequence = sequence
        self.last_snapshot_time = target
        return {"status": "snapshot", "state": sealed, "physical_execution_authorized": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=Path)
    args = parser.parse_args()
    try:
        protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
        require(protocol.get("schema") == "worldmodel.live-multisensor-environment-state-ingestion.v1", "protocol schema")
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        respond({"status": "fatal", "error": str(error), "physical_execution_authorized": False})
        return 2
    synchronizer: Synchronizer | None = None
    for raw in sys.stdin.buffer:
        try:
            if len(raw) > int(protocol["limits"]["maximum_frame_bytes"]):
                raise ValueError("oversized request")
            request = json.loads(raw)
            require(isinstance(request, dict), "request schema")
            operation = request.get("op")
            if operation == "initialize":
                require(synchronizer is None and set(request) == {"op", "protocol_identity", "session_id"}, "initialize schema")
                require(request["protocol_identity"] == protocol["protocol_identity"], "initialize identity")
                synchronizer = Synchronizer(protocol, str(request["session_id"]))
                respond({"status": "ready", "session_id": synchronizer.session_id, "physical_execution_authorized": False})
            elif operation == "ingest":
                require(synchronizer is not None and set(request) == {"op", "frame"}, "ingest schema")
                respond(synchronizer.ingest(request["frame"]))
            elif operation == "snapshot":
                require(synchronizer is not None and set(request) == {"op", "sequence", "target_time_s"}, "snapshot schema")
                respond(synchronizer.snapshot(request["sequence"], request["target_time_s"]))
            elif operation == "shutdown":
                require(synchronizer is not None and set(request) == {"op"}, "shutdown schema")
                respond({"status": "closed", "physical_execution_authorized": False})
                return 0
            else:
                raise ValueError("unsupported operation")
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
            respond({"status": "refused", "error": str(error), "state_advanced": False,
                     "physical_execution_authorized": False})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
