#!/usr/bin/env python3
"""Independent deterministic asynchronous nonvisual telemetry producer."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical({key: item for key, item in value.items() if key != "payload_digest"})).hexdigest()


def respond(value: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


class Producer:
    OFFSETS = {"encoder": 0.004, "imu": -0.003, "contact": 0.007, "proximity_object": -0.006}

    def __init__(self, protocol: Mapping[str, Any], session_id: str) -> None:
        self.protocol = protocol
        self.session_id = session_id
        self.events: list[dict[str, Any]] = []
        self.index = 0
        self._construct()

    @staticmethod
    def truth(time_s: float) -> dict[str, Any]:
        joint_position = 0.02 * math.sin(2.0 * time_s)
        joint_velocity = 0.04 * math.cos(2.0 * time_s)
        base_velocity = [0.01 * math.cos(time_s), 0.01 * math.sin(time_s), 0.0]
        yaw = 0.05 * time_s
        return {
            "joint_position_m": joint_position,
            "joint_velocity_m_s": joint_velocity,
            "joint_effort_n": 0.03 * math.sin(time_s),
            "base_orientation_xyzw": [0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0)],
            "base_linear_velocity_world_m_s": base_velocity,
            "base_angular_velocity_world_rad_s": [0.0, 0.0, 0.05],
            "object_position_world_m": [0.30 - 0.02 * time_s, 0.10, 0.05],
            "object_velocity_world_m_s": [-0.02, 0.0, 0.0],
        }

    def frame(self, modality: str, sequence: int, sample_time: float) -> dict[str, Any]:
        truth = self.truth(sample_time)
        if modality == "encoder":
            payload = {key: truth[key] for key in ("joint_position_m", "joint_velocity_m_s", "joint_effort_n")}
        elif modality == "imu":
            linear_noise = [0.0005 * math.sin(sequence + axis) for axis in range(3)]
            angular_noise = [0.0005 * math.cos(sequence + axis) for axis in range(3)]
            payload = {
                "base_orientation_xyzw": truth["base_orientation_xyzw"],
                "base_linear_velocity_world_m_s": [value + noise for value, noise in zip(truth["base_linear_velocity_world_m_s"], linear_noise)],
                "base_angular_velocity_world_rad_s": [value + noise for value, noise in zip(truth["base_angular_velocity_world_rad_s"], angular_noise)],
                "linear_velocity_covariance": [1e-6, 0.0, 0.0, 1e-6, 0.0, 1e-6],
                "angular_velocity_covariance": [4e-6, 0.0, 0.0, 4e-6, 0.0, 4e-6],
            }
        elif modality == "contact":
            active = 0.32 <= sample_time <= 0.40
            payload = {
                "contact_id": "terminal-support" if active else "none",
                "active": active,
                "normal_impulse_n_s": 0.08 if active else 0.0,
                "friction_coefficient": 0.2,
            }
        else:
            occluded = 0.24 <= sample_time < 0.28
            position_noise = [0.002 * math.sin(sequence + axis) for axis in range(3)]
            velocity_noise = [0.002 * math.cos(sequence + axis) for axis in range(3)]
            payload = {"objects": [] if occluded else [{
                "object_id": "object-1", "position_world_m": [value + noise for value, noise in zip(truth["object_position_world_m"], position_noise)],
                "velocity_world_m_s": [value + noise for value, noise in zip(truth["object_velocity_world_m_s"], velocity_noise)],
                "extent_m": [0.04, 0.03, 0.05], "visible": True,
                "position_covariance": [2.5e-5, 0.0, 0.0, 2.5e-5, 0.0, 2.5e-5],
                "velocity_covariance": [1e-4, 0.0, 0.0, 1e-4, 0.0, 1e-4],
            }]}
        offset = self.OFFSETS[modality]
        frame = {
            "schema": "worldmodel.live-sensor-frame.v1",
            "protocol_identity": self.protocol["protocol_identity"],
            "source_id": f"virtual-{modality}-1", "modality": modality,
            "sequence": sequence, "source_time_s": sample_time - offset,
            "receive_time_s": sample_time, "frame_id": "world" if modality != "encoder" else "base",
            "payload": payload, "physical_execution_authorized": False,
        }
        return {**frame, "payload_digest": digest(frame)}

    def _construct(self) -> None:
        duration = 0.62
        for modality, rate in self.protocol["rates_hz"].items():
            for sequence in range(int(duration * float(rate)) + 1):
                sample_time = sequence / float(rate)
                self.events.append(self.frame(modality, sequence, sample_time))
        self.events.sort(key=lambda item: (item["receive_time_s"], item["modality"], item["sequence"]))

    def next(self) -> dict[str, Any]:
        if self.index >= len(self.events):
            return {"status": "eof", "physical_execution_authorized": False}
        frame = self.events[self.index]
        self.index += 1
        return {"status": "frame", "frame": frame, "physical_execution_authorized": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", required=True, type=Path)
    args = parser.parse_args()
    try:
        protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
        if protocol.get("schema") != "worldmodel.live-multisensor-environment-state-ingestion.v1":
            raise ValueError("protocol schema")
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        respond({"status": "fatal", "error": str(error), "physical_execution_authorized": False})
        return 2
    producer: Producer | None = None
    for raw in sys.stdin.buffer:
        try:
            if len(raw) > int(protocol["limits"]["maximum_frame_bytes"]):
                raise ValueError("oversized request")
            request = json.loads(raw)
            if not isinstance(request, dict):
                raise ValueError("request schema")
            if request.get("op") == "initialize":
                if producer is not None or set(request) != {"op", "protocol_identity", "session_id"}:
                    raise ValueError("initialize schema")
                if request["protocol_identity"] != protocol["protocol_identity"]:
                    raise ValueError("protocol identity")
                producer = Producer(protocol, str(request["session_id"]))
                respond({"status": "ready", "events": len(producer.events), "session_id": producer.session_id,
                         "physical_execution_authorized": False})
            elif request.get("op") == "next":
                if producer is None or set(request) != {"op"}:
                    raise ValueError("next schema")
                respond(producer.next())
            elif request.get("op") == "shutdown":
                if producer is None or set(request) != {"op"}:
                    raise ValueError("shutdown schema")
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
