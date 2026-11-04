"""Independent software controller/plant emulator for Round 22.

This is not physical hardware-in-the-loop and imports no WorldModel modules.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from typing import Any


def canonical(payload: Any) -> bytes:
    return (json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def sign(payload: dict[str, Any]) -> dict[str, Any]:
    result = json.loads(json.dumps(payload))
    result["payload_digest"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


class Emulator:
    def __init__(self, request: dict[str, Any]) -> None:
        self.protocol = request["protocol_version"]
        self.controller = request["controller_id"]
        self.embodiment = request["embodiment_id"]
        self.envelope_id = request["envelope_id"]
        self.envelope_digest = request["envelope_digest"]
        self.joint_names = list(request["joint_names"])
        self.braking = list(request["joint_braking_deceleration_rad_s2"])
        self.sequence = -1
        self.time = 1.0
        self.position = [0.0] * len(self.joint_names)
        self.velocity = [0.0] * len(self.joint_names)
        self.last_frame: dict[str, Any] | None = None
        self.ack_count = 0

    def frame(self, fault: str = "none") -> dict[str, Any]:
        if fault != "duplicate":
            self.sequence += 2 if fault == "skip" else 1
            self.time += 0.01
        sequence = self.sequence - 1 if fault == "reorder" else self.sequence
        hardware_time = self.time
        received_time = self.time + 0.01
        if fault == "stale": hardware_time -= 0.2
        if fault == "future": hardware_time += 0.2
        if fault == "nonmonotonic": hardware_time -= 0.02
        position = list(self.position)
        velocity = list(self.velocity)
        if fault == "stuck" and self.last_frame is not None:
            position = list(self.last_frame["joint_position_rad"])
            velocity = list(self.last_frame["joint_velocity_rad_s"])
        frame = {
            "protocol_version": self.protocol,
            "controller_id": self.controller,
            "frame_id": f"frame-{self.sequence}",
            "sequence": sequence,
            "hardware_time_s": hardware_time,
            "received_time_s": received_time,
            "heartbeat": fault != "heartbeat_loss",
            "embodiment_id": self.embodiment,
            "envelope_id": self.envelope_id,
            "envelope_digest": self.envelope_digest,
            "joint_names": list(self.joint_names),
            "joint_position_rad": position,
            "joint_velocity_rad_s": velocity,
            "joint_torque_nm": [0.5] * len(self.joint_names),
            "end_effector_speed_m_s": math.sqrt(sum(x * x for x in velocity)) * 0.1,
            "external_force_n": 1.0,
            "obstacle_separation_m": 1.0,
            "obstacle_closing_speed_m_s": 0.0,
            "human_separation_m": 2.0,
            "human_closing_speed_m_s": 0.0,
            "emergency_a": fault == "emergency_disagreement",
            "emergency_b": False,
            "protective_clear_a": True,
            "protective_clear_b": fault != "protective_disagreement",
            "drives_healthy": True,
            "drives_enabled": True,
            "sensors_valid": fault != "invalid_sensor",
        }
        if fault == "dimension": frame["joint_position_rad"] = frame["joint_position_rad"][:-1]
        if fault == "nonfinite": frame["external_force_n"] = "nonfinite"
        if fault == "wrong_controller": frame["controller_id"] = "other-controller"
        signed = sign(frame)
        if fault == "corrupt_digest": signed["payload_digest"] = "0" * 64
        self.last_frame = frame
        return signed

    def dispatch(self, dispatch: dict[str, Any], fault: str = "none") -> dict[str, Any] | None:
        if fault == "missing_ack": return None
        command = list(dispatch["command"]["joint_velocity_rad_s"])
        elapsed = 0.01 if fault != "late_ack" else 0.1
        if dispatch["protective_stop_request"]:
            if fault == "stuck_actuator":
                pass
            elif fault == "weak_braking":
                self.velocity = [math.copysign(max(0.0, abs(v) - 0.1 * elapsed), v) for v in self.velocity]
            else:
                self.velocity = [math.copysign(max(0.0, abs(v) - a * elapsed), v) if v else 0.0 for v, a in zip(self.velocity, self.braking)]
        else:
            self.velocity = command
        self.position = [q + v * elapsed for q, v in zip(self.position, self.velocity)]
        self.time = max(self.time, float(dispatch["dispatched_at_s"])) + elapsed
        self.ack_count += 1
        ack = {
            "protocol_version": self.protocol,
            "controller_id": self.controller,
            "ack_id": f"ack-{self.ack_count}",
            "frame_sequence": dispatch["frame_sequence"],
            "decision_id": dispatch["decision_id"],
            "command_accepted": fault != "reject_command",
            "protective_stop_observed": dispatch["protective_stop_request"] and fault != "ignore_stop",
            "controller_time_s": self.time,
            "measured_joint_velocity_rad_s": list(self.velocity),
        }
        if fault == "wrong_ack": ack["decision_id"] = "wrong-decision"
        result = sign(ack)
        if fault == "corrupt_ack": result["payload_digest"] = "0" * 64
        if fault == "duplicate_ack": result["ack_id"] = "ack-duplicate"
        return result


def main() -> int:
    emulator: Emulator | None = None
    for line in sys.stdin:
        try:
            request = json.loads(line)
            if request["op"] == "initialize":
                emulator = Emulator(request)
                response = {"status": "ready"}
            elif request["op"] == "frame" and emulator:
                response = {"status": "ok", "frame": emulator.frame(request.get("fault", "none"))}
            elif request["op"] == "dispatch" and emulator:
                ack = emulator.dispatch(request["dispatch"], request.get("fault", "none"))
                response = {"status": "dropped"} if ack is None else {"status": "ok", "ack": ack}
            elif request["op"] == "shutdown":
                print(json.dumps({"status": "stopped"}, sort_keys=True), flush=True)
                return 0
            else:
                response = {"status": "refused", "error": "unsupported or uninitialized operation"}
        except Exception as exc:
            response = {"status": "refused", "error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(response, sort_keys=True, allow_nan=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
