"""Round 13 Gauntlet: independent virtual runtime and deployment controls."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import statistics
import subprocess
import sys
import tempfile
import traceback
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable

import psutil

ROOT = Path(__file__).resolve().parents[1]; PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path: sys.path.insert(0, str(PROJECT_ROOT))

from worldmodel.src import (  # noqa: E402
    ContractValidationError, ExternalSimulatorAdapter, RuntimeProcessClient,
    load_dataset, load_embodiment_checkpoint, make_control_action,
)
from worldmodel.src.learning import _position  # noqa: E402
from worldmodel.src.platform import _artifact_manifest  # noqa: E402

CONFIG = json.loads((ROOT / "configs" / "round13_runtime.json").read_text())
PACKAGE = ROOT / CONFIG["package_directory"]; RUNTIME = ROOT / CONFIG["runtime_script"]
SIMULATOR = ROOT / CONFIG["simulator_script"]; REPLAY = load_dataset(ROOT / CONFIG["dataset_directory"])
THIRD_PARTY_SIMULATOR = ROOT / CONFIG["third_party_simulator_script"]
EVIDENCE_PATH = ROOT / "data" / "round-13-virtual-runtime.json"


@dataclass(frozen=True)
class CaseResult:
    name: str; passed: bool; evidence: dict[str, Any]; error: str | None = None


def _payload(state: Any, trajectory: Any, cycle: int, *, delay: float = 0.0, contact_geometry: str = "point-contact") -> dict[str, Any]:
    step = trajectory.steps[0]; task = trajectory.task_family
    return {"op": "propose", "cycle": cycle, "task_family": task,
        "state": {"robot_position_m": _position(state, "robot"), **({"object_position_m": _position(state, "object")} if task == "push" else {})},
        "goal_position_m": step.goal["target_position"].si_value(),
        "embodiment": {"actuator_gain": step.embodiment.metadata["actuator_gain"], "payload_ratio": step.embodiment.metadata["payload_ratio"]},
        "environment": {"contact_geometry": contact_geometry},
        "fault_inference_delay_ms": delay}


def _verify_chain(events: list[dict[str, Any]], head: str) -> None:
    previous = "0" * 64
    for event in events:
        assert event["previous_hash"] == previous
        body = {key: value for key, value in event.items() if key != "event_hash"}
        expected = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        assert event["event_hash"] == expected; previous = expected
    assert previous == head


def check_independent_package_verification() -> dict[str, Any]:
    source = RUNTIME.read_text(encoding="utf-8").lower()
    assert "import worldmodel" not in source and "from worldmodel" not in source
    client = RuntimeProcessClient(RUNTIME)
    try:
        started = client.start(PACKAGE, mode="shadow", latency_budget_ms=CONFIG["latency_budget_ms"])
        assert started["run_id"] == "33f5ef7c796b20fc" and started["hardware_eligible"] is False
    finally: client.close()
    return {"process_isolated": True, "project_imports": 0, "package_hashes_verified_before_init": True, "run_id": started["run_id"], "hardware_eligible": False}


def check_shadow_mode() -> dict[str, Any]:
    trajectory = next(t for t in REPLAY.trajectories("test") if t.steps[0].embodiment.embodiment_id == "target-heavy" and t.task_family == "push")
    client = RuntimeProcessClient(RUNTIME); state = trajectory.steps[0].prior_state
    try:
        client.start(PACKAGE, mode="shadow"); responses = [client.request(_payload(state, trajectory, cycle)) for cycle in range(3)]
        telemetry = client.request({"op": "telemetry"}); _verify_chain(telemetry["events"], telemetry["chain_head"])
    finally: client.close()
    assert all(item["status"] == "shadow" and item["execute"] is False for item in responses)
    assert all(item["action"] == responses[0]["action"] for item in responses)
    return {"proposals": len(responses), "commands_executed": 0, "deterministic": True, "telemetry_chain_valid": True}


def check_active_closed_loop() -> dict[str, Any]:
    trajectories = [t for t in REPLAY.trajectories("test") if t.steps[0].embodiment.embodiment_id == "target-heavy"]
    results = []; all_latencies = []; peak_rss = 0
    for trajectory in trajectories:
        runtime = RuntimeProcessClient(RUNTIME); simulator = ExternalSimulatorAdapter(SIMULATOR)
        try:
            runtime.start(PACKAGE, mode="active", latency_budget_ms=CONFIG["latency_budget_ms"]); assert runtime.process is not None
            process = psutil.Process(runtime.process.pid); simulator.start(trajectory.steps[0]); state = trajectory.steps[0].prior_state
            goal = tuple(trajectory.steps[0].goal["target_position"].si_value()); safety_stops = 0
            for cycle in range(CONFIG["maximum_closed_loop_steps"]):
                response = runtime.request(_payload(state, trajectory, cycle)); all_latencies.append(response["latency_ms"])
                peak_rss = max(peak_rss, process.memory_info().rss)
                if not response["execute"]: safety_stops += 1; break
                action = make_control_action(state, trajectory.task_family, tuple(response["action"]["velocity_m_s"]), action_index=f"runtime-{cycle}")
                state = simulator.step(action); controlled = _position(state, "object" if trajectory.task_family == "push" else "robot")
                if math.dist(controlled, goal) <= CONFIG["success_tolerance_m"]: break
            final_distance = math.dist(controlled, goal); telemetry = runtime.request({"op": "telemetry"}); _verify_chain(telemetry["events"], telemetry["chain_head"])
            results.append({"episode_id": trajectory.episode_id, "task_family": trajectory.task_family, "success": final_distance <= CONFIG["success_tolerance_m"], "steps": cycle+1, "final_distance_m": final_distance, "safety_stops": safety_stops, "telemetry_events": len(telemetry["events"])})
        finally: runtime.close(); simulator.close()
    ordered = sorted(all_latencies); p95 = ordered[math.ceil(.95*len(ordered))-1]; success_rate = sum(r["success"] for r in results)/len(results)
    assert success_rate >= CONFIG["pass_thresholds"]["minimum_success_rate"]
    assert sum(r["safety_stops"] for r in results) <= CONFIG["pass_thresholds"]["maximum_safety_stops_in_nominal_trials"]
    assert p95 <= CONFIG["pass_thresholds"]["maximum_p95_inference_latency_ms"] and peak_rss/2**20 <= CONFIG["pass_thresholds"]["maximum_runtime_rss_mb"]
    return {"trials": results, "success_rate": success_rate, "latency_ms": {"count": len(all_latencies), "median": statistics.median(all_latencies), "p95": p95, "maximum": max(all_latencies)}, "peak_runtime_rss_mb": peak_rss/2**20, "simulator_process_separate": True, "runtime_process_separate": True}


def check_prediction_equivalence() -> dict[str, Any]:
    model = load_embodiment_checkpoint(PACKAGE / "model" / "weights.json", expected_dataset_sha256=REPLAY.manifest.record_sha256)
    maximum = 0.0; checked = 0
    for trajectory in REPLAY.trajectories("test"):
        if trajectory.steps[0].embodiment.embodiment_id != "target-heavy": continue
        client = RuntimeProcessClient(RUNTIME)
        try:
            client.start(PACKAGE, mode="shadow")
            for step in trajectory.steps[:4]:
                response = client.request(_payload(step.prior_state, trajectory, step.step_index))
                action = make_control_action(step.prior_state, trajectory.task_family, tuple(response["action"]["velocity_m_s"]), action_index="equivalence")
                proxy_step = replace(step, action=action)
                maximum = max(maximum, math.dist(model.predict_position(proxy_step), response["predicted_controlled_position_m"])); checked += 1
        finally: client.close()
    assert maximum <= CONFIG["pass_thresholds"]["maximum_prediction_equivalence_error_m"]
    return {"predictions_checked": checked, "maximum_error_m": maximum}


def check_pybullet_domain_shift() -> dict[str, Any]:
    trajectories = [t for t in REPLAY.trajectories("test") if t.steps[0].embodiment.embodiment_id == "target-heavy"]
    results = []; api_version = None
    for trajectory in trajectories:
        runtime = RuntimeProcessClient(RUNTIME); simulator = ExternalSimulatorAdapter(THIRD_PARTY_SIMULATOR)
        try:
            runtime.start(PACKAGE, mode="active", latency_budget_ms=CONFIG["latency_budget_ms"])
            initialized = simulator.start(trajectory.steps[0]); assert initialized["engine"] == "PyBullet"; api_version = initialized["api_version"]
            state = trajectory.steps[0].prior_state; goal = tuple(trajectory.steps[0].goal["target_position"].si_value())
            controlled = _position(state, "object" if trajectory.task_family == "push" else "robot"); unsafe = None
            for cycle in range(CONFIG["third_party_maximum_closed_loop_steps"]):
                response = runtime.request(_payload(state, trajectory, cycle, contact_geometry="sphere-contact"))
                if not response["execute"]: unsafe = response["reason"]; break
                action = make_control_action(state, trajectory.task_family, tuple(response["action"]["velocity_m_s"]), action_index=f"pybullet-{cycle}")
                state = simulator.step(action); controlled = _position(state, "object" if trajectory.task_family == "push" else "robot")
                if math.dist(controlled, goal) <= CONFIG["success_tolerance_m"]: break
            distance = math.dist(controlled, goal)
            results.append({"episode_id": trajectory.episode_id, "task_family": trajectory.task_family, "success": distance <= CONFIG["success_tolerance_m"], "steps": cycle+1, "final_distance_m": distance, "runtime_safe_stop": unsafe})
        finally: runtime.close(); simulator.close()
    success_rate = sum(item["success"] for item in results) / len(results)
    assert success_rate >= CONFIG["pass_thresholds"]["minimum_third_party_success_rate"]
    assert all(item["runtime_safe_stop"] is None for item in results)
    return {"engine": "PyBullet", "api_version": api_version, "third_party_physics": True, "unchanged_checkpoint": "33f5ef7c796b20fc", "declared_contact_geometry": "sphere-contact", "success_rate": success_rate, "trials": results}


def check_safe_stop_faults() -> dict[str, Any]:
    trajectory = next(t for t in REPLAY.trajectories("test") if t.task_family == "reach")
    client = RuntimeProcessClient(RUNTIME)
    try:
        client.start(PACKAGE, mode="active", latency_budget_ms=2.0)
        delayed = client.request(_payload(trajectory.steps[0].prior_state, trajectory, 0, delay=8.0))
    finally: client.close()
    assert delayed["status"] == "safe_stop" and delayed["execute"] is False and delayed["reason"] == "latency_budget_exceeded"
    client = RuntimeProcessClient(RUNTIME)
    try:
        client.start(PACKAGE, mode="active")
        request = _payload(trajectory.steps[0].prior_state, trajectory, 0); request["state"]["robot_position_m"] = [0.99, 0.99]; request["goal_position_m"] = [2.0, 2.0]
        workspace = client.request(request)
    finally: client.close()
    assert workspace["status"] == "safe_stop" and workspace["execute"] is False and workspace["reason"] == "workspace_envelope"
    return {"latency_watchdog": delayed["reason"], "workspace_watchdog": workspace["reason"], "commands_executed": 0, "safety_owner": delayed["safety_owner"]}


def check_corrupt_candidate_fail_closed() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
        corrupt = Path(temporary) / "corrupt"; shutil.copytree(PACKAGE, corrupt)
        weights = corrupt / "model" / "weights.json"; weights.write_text(weights.read_text()+" ", encoding="utf-8")
        try: RuntimeProcessClient(RUNTIME).start(corrupt, mode="active")
        except ContractValidationError: startup_rejected = True
        else: startup_rejected = False
        client = RuntimeProcessClient(RUNTIME)
        try:
            original = client.start(PACKAGE, mode="active")["run_id"]
            try: client.request({"op": "stage_candidate", "package_directory": str(corrupt)})
            except ContractValidationError: staged_rejected = True
            else: staged_rejected = False
            telemetry = client.request({"op": "telemetry"})
        finally: client.close()
    assert startup_rejected and staged_rejected and telemetry["events"][0]["run_id"] == original
    return {"corrupt_startup_rejected": True, "corrupt_hot_stage_rejected": True, "active_package_preserved": True}


def check_verified_rollback() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(dir=ROOT) as temporary:
        candidate = Path(temporary) / "candidate"; shutil.copytree(PACKAGE, candidate)
        runtime_path = candidate / "configuration" / "runtime_config.json"; runtime = json.loads(runtime_path.read_text()); runtime["run_id"] = "candidate-shadow-0001"; runtime_path.write_text(json.dumps(runtime, indent=2, sort_keys=True)+"\n", encoding="utf-8")
        (candidate / "artifact_manifest.json").write_text(json.dumps(_artifact_manifest(candidate), indent=2, sort_keys=True)+"\n", encoding="utf-8")
        client = RuntimeProcessClient(RUNTIME)
        try:
            original = client.start(PACKAGE, mode="shadow")["run_id"]
            staged = client.request({"op": "stage_candidate", "package_directory": str(candidate)})["run_id"]
            rolled_back = client.request({"op": "rollback"})["run_id"]
            telemetry = client.request({"op": "telemetry"}); _verify_chain(telemetry["events"], telemetry["chain_head"])
        finally: client.close()
    assert staged == "candidate-shadow-0001" and rolled_back == original
    return {"original_run_id": original, "staged_run_id": staged, "rolled_back_run_id": rolled_back, "telemetry_chain_valid": True}


def check_hardware_and_protocol_refusal() -> dict[str, Any]:
    def direct(payload: dict[str, Any]) -> dict[str, Any]:
        process = subprocess.Popen([sys.executable, str(RUNTIME)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        output, _ = process.communicate(json.dumps(payload)+"\n"+json.dumps({"op":"shutdown"})+"\n", timeout=5)
        return json.loads(output.splitlines()[0])
    base = {"op":"init", "protocol":"worldmodel-runtime-jsonl/1.0", "package_directory":str(PACKAGE.resolve()), "deployment_target":"virtual", "safety_owner":"independent-runtime-safety-controller", "mode":"active", "latency_budget_ms":20}
    hardware = direct({**base, "deployment_target":"hardware"}); protocol = direct({**base, "protocol":"future/9"}); owner = direct({**base, "safety_owner":"model"})
    assert not hardware["ok"] and not protocol["ok"] and not owner["ok"]
    return {"hardware_target_rejected": True, "protocol_mismatch_rejected": True, "model_owned_safety_rejected": True}


CASES: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
    ("independent_package", check_independent_package_verification), ("shadow_mode", check_shadow_mode),
    ("active_closed_loop", check_active_closed_loop), ("prediction_equivalence", check_prediction_equivalence),
    ("pybullet_domain_shift", check_pybullet_domain_shift),
    ("safe_stop_faults", check_safe_stop_faults), ("corrupt_candidate", check_corrupt_candidate_fail_closed),
    ("rollback", check_verified_rollback), ("hardware_protocol_refusal", check_hardware_and_protocol_refusal),
)


def main() -> int:
    results=[]
    for name,case in CASES:
        try: results.append(CaseResult(name,True,case()))
        except Exception as error: results.append(CaseResult(name,False,{},f"{type(error).__name__}: {error}\n{traceback.format_exc()}"))
    payload={"round":13,"experiment_id":CONFIG["experiment_id"],"passed":sum(r.passed for r in results),"total":len(results),"project_complete":False,"claim":"process-isolated virtual runtime deployment including PyBullet","not_claimed":["hardware-in-the-loop","real robot","production safety certification"],"cases":[r.__dict__ for r in results]}
    EVIDENCE_PATH.write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8"); print(json.dumps(payload,indent=2)); return 0 if payload["passed"]==payload["total"] else 1


if __name__=="__main__": raise SystemExit(main())
