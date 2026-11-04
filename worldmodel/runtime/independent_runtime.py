"""Independent JSON-lines runtime for an exported structured worldmodel package.

This process deliberately imports no project modules. It treats the package as
untrusted data, verifies its hashes and versions, performs inference, and owns
an independent pre-execution safety decision and tamper-evident telemetry.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

PROTOCOL = "worldmodel-runtime-jsonl/1.0"
SAFETY_OWNER = "independent-runtime-safety-controller"
EXPECTED_RECIPE = "structured-transfer-residual-ridge@1.0.0"
EXPECTED_FEATURES = 24

session: dict[str, Any] | None = None


def respond(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_package(directory_value: str) -> dict[str, Any]:
    directory = Path(directory_value).resolve()
    if not directory.is_dir(): raise ValueError("package directory does not exist")
    manifest = read_json(directory / "artifact_manifest.json")
    if manifest.get("schema_version") != "worldmodel-package-manifest/1.0": raise ValueError("unsupported package manifest")
    expected = manifest.get("files")
    if not isinstance(expected, dict): raise ValueError("package file hashes are missing")
    actual_paths = {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file() and p.name != "artifact_manifest.json"}
    if actual_paths != set(expected): raise ValueError("package file set differs from manifest")
    for relative, digest in expected.items():
        if hashlib.sha256((directory / relative).read_bytes()).hexdigest() != digest: raise ValueError(f"package hash mismatch: {relative}")
    runtime = read_json(directory / "configuration" / "runtime_config.json")
    safety = read_json(directory / "configuration" / "safety_envelope.json")
    model = read_json(directory / runtime["checkpoint"])
    if runtime.get("recipe") != EXPECTED_RECIPE or runtime.get("simulation_eligible") is not True: raise ValueError("package is not compatible or simulation eligible")
    if runtime.get("hardware_eligible") is not False: raise ValueError("unexpected hardware eligibility declaration")
    if model.get("model_type") != "embodiment_conditioned_residual_ridge" or model.get("conditioned") is not True: raise ValueError("unsupported model checkpoint")
    if len(model.get("feature_names", ())) != EXPECTED_FEATURES: raise ValueError("runtime feature schema mismatch")
    weights = model.get("weights"); normalizer = model.get("normalizer", {})
    if not isinstance(weights, list) or len(weights) != EXPECTED_FEATURES or any(not isinstance(row, list) or len(row) != 2 for row in weights): raise ValueError("invalid model weight shape")
    if len(normalizer.get("mean", ())) != EXPECTED_FEATURES or len(normalizer.get("scale", ())) != EXPECTED_FEATURES: raise ValueError("invalid normalizer shape")
    numeric = [*model["intercept"], *normalizer["mean"], *normalizer["scale"], *(x for row in weights for x in row)]
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in numeric) or any(x <= 0 for x in normalizer["scale"]): raise ValueError("model contains invalid numerics")
    return {"directory": str(directory), "runtime": runtime, "safety": safety, "model": model}


def vector(state: dict[str, Any], action: dict[str, Any], embodiment: dict[str, Any], task: str) -> list[float]:
    robot = state["robot_position_m"]
    controlled = state.get("object_position_m") if task == "push" else robot
    if controlled is None: raise ValueError("push state requires object_position_m")
    vx, vy = action["velocity_m_s"]; duration = action["duration_s"]
    dx, dy = vx * duration, vy * duration
    is_push = float(task == "push"); distance = math.dist(robot, controlled) if is_push else 0.0
    contact = float(bool(is_push and distance <= 0.08)); gain = embodiment["actuator_gain"]; payload = embodiment["payload_ratio"]
    return [is_push, robot[0], robot[1], controlled[0], controlled[1], vx, vy, duration, dx, dy, distance, contact, is_push*dx, is_push*dy, is_push*contact*dx, is_push*contact*dy, gain, payload, gain*dx, gain*dy, is_push*payload*dx, is_push*payload*dy, is_push*gain*payload*dx, is_push*gain*payload*dy]


def predict(package: dict[str, Any], state: dict[str, Any], action: dict[str, Any], embodiment: dict[str, Any], task: str) -> list[float]:
    model = package["model"]; features = vector(state, action, embodiment, task)
    normalized = [(x-m)/s for x,m,s in zip(features, model["normalizer"]["mean"], model["normalizer"]["scale"])]
    residual = [model["intercept"][column] + sum(normalized[row] * model["weights"][row][column] for row in range(EXPECTED_FEATURES)) for column in range(2)]
    current = state["object_position_m"] if task == "push" else state["robot_position_m"]
    return [current[0] + action["velocity_m_s"][0]*action["duration_s"] + residual[0], current[1] + action["velocity_m_s"][1]*action["duration_s"] + residual[1]]


def candidate_action(state: dict[str, Any], goal: list[float], task: str, package: dict[str, Any], embodiment: dict[str, Any], environment: dict[str, Any]) -> tuple[dict[str, Any], list[float]]:
    robot = state["robot_position_m"]; controlled = state.get("object_position_m") if task == "push" else robot
    if controlled is None: raise ValueError("push requires object state")
    # Recovery begins only after contact is actually lost. Entering recovery
    # inside the simulator's 0.08 m contact band can push the object backwards.
    contact_geometry = environment.get("contact_geometry")
    if contact_geometry not in ("point-contact", "sphere-contact"):
        raise ValueError("environment contact_geometry is unsupported")
    desired_contact = controlled
    if task == "push" and contact_geometry == "sphere-contact":
        goal_delta = [goal[0]-controlled[0], goal[1]-controlled[1]]
        goal_norm = max(math.hypot(*goal_delta), 1e-12)
        # Approach behind the object along the desired push line. This makes
        # contact geometry explicit and transfers beyond point-contact laws.
        # Sphere radii sum to 0.08 m in the supported bridge. A 0.065 m
        # target provides controlled overlap for reliable solver contact.
        desired_contact = [controlled[0]-0.065*goal_delta[0]/goal_norm, controlled[1]-0.065*goal_delta[1]/goal_norm]
    contact_distance = math.dist(robot, controlled) if task == "push" else 0.0
    contact_pose_error = math.dist(robot, desired_contact) if task == "push" else 0.0
    separating = task == "push" and contact_geometry == "sphere-contact" and contact_distance <= 0.08 and contact_pose_error > 0.025
    recovering = task == "push" and (contact_pose_error > 0.025 if contact_geometry == "sphere-contact" else contact_distance > 0.08)
    if separating:
        away = [robot[0]-controlled[0], robot[1]-controlled[1]]
        away_norm = math.hypot(*away)
        if away_norm < 1e-12:
            away = [controlled[0]-goal[0], controlled[1]-goal[1]]; away_norm = max(math.hypot(*away), 1e-12)
        target = [robot[0]+0.10*away[0]/away_norm, robot[1]+0.10*away[1]/away_norm]
    else:
        target = desired_contact if recovering else goal
    origin = robot if recovering else controlled
    angle = math.atan2(target[1]-origin[1], target[0]-origin[0])
    candidates = []
    speeds = (0.2, 0.4) if task == "push" and contact_geometry == "sphere-contact" and not recovering else (0.2, 0.4, 0.6, 0.8)
    for offset in (0.0, -0.25, 0.25, -0.5, 0.5, math.pi):
        for speed in speeds:
            action = {"velocity_m_s": [speed*math.cos(angle+offset), speed*math.sin(angle+offset)], "duration_s": 0.1}
            predicted = predict(package, state, action, embodiment, task)
            score_target = target if recovering else goal
            projected_robot = [robot[0]+action["velocity_m_s"][0]*0.1*embodiment["actuator_gain"], robot[1]+action["velocity_m_s"][1]*0.1*embodiment["actuator_gain"]]
            score = math.dist(predicted if not recovering else projected_robot, score_target) + 0.001*speed
            candidates.append((score, speed, action, predicted))
    _, _, action, predicted = min(candidates, key=lambda item: (item[0], item[1]))
    return action, predicted


def safety_decision(state: dict[str, Any], action: dict[str, Any], package: dict[str, Any], latency_ms: float, budget_ms: float) -> tuple[str, str | None]:
    if latency_ms > budget_ms: return "safe_stop", "latency_budget_exceeded"
    vx, vy = action["velocity_m_s"]; duration = action["duration_s"]
    speed = math.hypot(vx, vy); maximum_speed = package["safety"]["maximum_action_speed_m_s"]
    if not math.isfinite(speed) or not math.isfinite(duration) or duration <= 0 or speed > maximum_speed: return "safe_stop", "action_envelope"
    low, high = package["safety"]["workspace_bounds_m"]
    robot = state["robot_position_m"]; projected = [robot[0]+vx*duration, robot[1]+vy*duration]
    if not (low[0] <= projected[0] <= high[0] and low[1] <= projected[1] <= high[1]): return "safe_stop", "workspace_envelope"
    return "approved", None


def log_event(kind: str, fields: dict[str, Any]) -> dict[str, Any]:
    assert session is not None
    event = {"sequence": len(session["telemetry"]), "kind": kind, **fields, "previous_hash": session["last_hash"]}
    digest = hashlib.sha256(json.dumps(event, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    event["event_hash"] = digest; session["last_hash"] = digest; session["telemetry"].append(event)
    return event


for line in sys.stdin:
    try:
        request = json.loads(line); operation = request.get("op")
        if operation == "init":
            if request.get("protocol") != PROTOCOL: raise ValueError("protocol mismatch")
            if request.get("deployment_target") != "virtual": raise ValueError("only virtual deployment is supported")
            if request.get("safety_owner") != SAFETY_OWNER: raise ValueError("independent safety owner is required")
            package = verify_package(request["package_directory"])
            budget = float(request.get("latency_budget_ms", 20.0))
            if not math.isfinite(budget) or budget <= 0: raise ValueError("latency budget must be positive")
            session = {"package": package, "history": [], "mode": request.get("mode"), "latency_budget_ms": budget, "telemetry": [], "last_hash": "0"*64}
            if session["mode"] not in ("shadow", "active"): raise ValueError("mode must be shadow or active")
            log_event("runtime_initialized", {"run_id": package["runtime"]["run_id"], "mode": session["mode"]})
            respond({"ok": True, "protocol": PROTOCOL, "run_id": package["runtime"]["run_id"], "mode": session["mode"], "hardware_eligible": False})
        elif operation == "propose":
            if session is None: raise ValueError("runtime is not initialized")
            started = time.perf_counter_ns()
            delay = float(request.get("fault_inference_delay_ms", 0.0))
            if delay > 0: time.sleep(delay/1000.0)
            action, predicted = candidate_action(request["state"], request["goal_position_m"], request["task_family"], session["package"], request["embodiment"], request["environment"])
            latency = (time.perf_counter_ns()-started)/1_000_000
            status, reason = safety_decision(request["state"], action, session["package"], latency, session["latency_budget_ms"])
            execute = session["mode"] == "active" and status == "approved"
            event = log_event("proposal", {"cycle": request["cycle"], "status": status, "reason": reason, "execute": execute, "latency_ms": latency, "action": action, "predicted_controlled_position_m": predicted})
            respond({"ok": True, "status": status if session["mode"] == "active" else "shadow", "reason": reason, "execute": execute, "action": action, "predicted_controlled_position_m": predicted, "latency_ms": latency, "telemetry_hash": event["event_hash"], "safety_owner": SAFETY_OWNER})
        elif operation == "evaluate_candidates":
            if session is None: raise ValueError("runtime is not initialized")
            candidates = request.get("candidates")
            if not isinstance(candidates, list) or not 3 <= len(candidates) <= 32: raise ValueError("candidate count must be in [3, 32]")
            if request.get("task_family") not in ("reach", "push"): raise ValueError("task_family is unsupported")
            state = request.get("state");embodiment = request.get("embodiment");environment = request.get("environment")
            if not isinstance(state, dict) or not isinstance(embodiment, dict) or not isinstance(environment, dict): raise ValueError("state, embodiment, and environment must be objects")
            required_positions = [state.get("robot_position_m"), *( [state.get("object_position_m")] if request["task_family"] == "push" else [] )]
            if any(not isinstance(position, list) or len(position) != 2 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in position) for position in required_positions): raise ValueError("state positions must contain two finite numbers")
            if any(not isinstance(embodiment.get(name), (int, float)) or isinstance(embodiment.get(name), bool) or not math.isfinite(embodiment[name]) or embodiment[name] <= 0 for name in ("actuator_gain", "payload_ratio")): raise ValueError("embodiment values must be finite and positive")
            if environment.get("contact_geometry") not in ("point-contact", "sphere-contact"): raise ValueError("environment contact_geometry is unsupported")
            identifiers = [item.get("action_id") if isinstance(item, dict) else None for item in candidates]
            if any(not isinstance(value, str) or not value for value in identifiers) or len(set(identifiers)) != len(identifiers): raise ValueError("candidate action identifiers must be unique non-empty strings")
            goal = request.get("goal_position_m")
            if not isinstance(goal, list) or len(goal) != 2 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in goal): raise ValueError("goal_position_m must contain two finite numbers")
            started = time.perf_counter_ns();records = []
            for item in candidates:
                if set(item) != {"action_id", "velocity_m_s", "duration_s"}: raise ValueError("candidate fields differ from protocol")
                velocity = item.get("velocity_m_s");duration = item.get("duration_s")
                if not isinstance(velocity, list) or len(velocity) != 2 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in velocity): raise ValueError("candidate velocity must contain two finite numbers")
                if not isinstance(duration, (int, float)) or isinstance(duration, bool) or not math.isfinite(duration) or duration <= 0: raise ValueError("candidate duration must be finite and positive")
                action = {"velocity_m_s": item.get("velocity_m_s"), "duration_s": item.get("duration_s")}
                predicted = predict(session["package"], request["state"], action, request["embodiment"], request["task_family"])
                status, reason = safety_decision(request["state"], action, session["package"], 0.0, session["latency_budget_ms"])
                speed = math.hypot(*action["velocity_m_s"]);cost = speed * action["duration_s"]
                distance = math.dist(predicted, goal);score = distance + 0.01 * cost if status == "approved" else None
                records.append({"action_id": item["action_id"], "predicted_controlled_position_m": predicted, "goal_distance_m": distance, "action_cost": cost, "safety_disposition": status, "score": score, "reasons": [] if reason is None else [reason]})
            latency = (time.perf_counter_ns()-started)/1_000_000
            event = log_event("candidate_evaluation", {"query_id": request.get("query_id"), "candidate_count": len(records), "latency_ms": latency, "selected_by_runtime": False})
            respond({"ok": True, "records": records, "latency_ms": latency, "telemetry_hash": event["event_hash"], "safety_owner": SAFETY_OWNER})
        elif operation == "stage_candidate":
            if session is None: raise ValueError("runtime is not initialized")
            candidate = verify_package(request["package_directory"])
            session["history"].append(session["package"]); session["package"] = candidate
            log_event("package_staged", {"run_id": candidate["runtime"]["run_id"]})
            respond({"ok": True, "run_id": candidate["runtime"]["run_id"]})
        elif operation == "rollback":
            if session is None or not session["history"]: raise ValueError("no rollback package is available")
            session["package"] = session["history"].pop(); run_id = session["package"]["runtime"]["run_id"]
            log_event("package_rollback", {"run_id": run_id}); respond({"ok": True, "run_id": run_id})
        elif operation == "telemetry":
            if session is None: raise ValueError("runtime is not initialized")
            respond({"ok": True, "events": session["telemetry"], "chain_head": session["last_hash"]})
        elif operation == "shutdown":
            if session is not None: log_event("runtime_shutdown", {})
            respond({"ok": True, "status": "shutdown"}); break
        else: raise ValueError(f"unknown operation {operation!r}")
    except Exception as error:
        respond({"ok": False, "error": f"{type(error).__name__}: {error}"})
