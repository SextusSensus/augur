from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.panda_push_typed_transitions import _write
from src.variable_scene_reasoning_contract import canonical


class TrainOnlyDecisionFeasibilityError(ValueError):
    pass


def _candidate_sequences(goal_delta: np.ndarray, horizon: int = 80) -> np.ndarray:
    direction = goal_delta[:2] / max(float(np.linalg.norm(goal_delta[:2])), 1e-12)
    def rotated(angle: float) -> np.ndarray:
        c, s = math.cos(angle), math.sin(angle)
        return np.array([c * direction[0] - s * direction[1], s * direction[0] + c * direction[1]])
    patterns: list[np.ndarray] = []
    for magnitude, angle in ((.003, 0), (.004, 0), (.005, 0), (.004, .15), (.004, -.15), (.004, .4), (.004, -.4), (.004, math.pi / 2), (.004, -math.pi / 2), (.004, math.pi)):
        vector = np.r_[magnitude * rotated(angle), 0.]
        patterns.append(np.repeat(vector[None, :], horizon, axis=0))
    patterns.append(np.zeros((horizon, 3), dtype=np.float64))
    half = np.zeros((horizon, 3), dtype=np.float64); half[: horizon // 2, :2] = .004 * direction; patterns.append(half)
    pulse = np.zeros((horizon, 3), dtype=np.float64); pulse[::2, :2] = .005 * direction; patterns.append(pulse)
    reverse = np.empty((horizon, 3), dtype=np.float64); reverse[:, 2] = 0.; reverse[: horizon // 2, :2] = .004 * direction; reverse[horizon // 2 :, :2] = -.003 * direction; patterns.append(reverse)
    dogleg = np.empty((horizon, 3), dtype=np.float64); dogleg[:, 2] = 0.; dogleg[: horizon // 3, :2] = .004 * rotated(.55); dogleg[horizon // 3 :, :2] = .004 * rotated(-.2); patterns.append(dogleg)
    x_only = np.zeros((horizon, 3), dtype=np.float64); x_only[:, 0] = .004 * np.sign(direction[0]); patterns.append(x_only)
    return np.stack(patterns).astype(np.float64)


def execute_train_only_feasibility(*, scene_count: int, seed_start: int, output_npz: Path, output_json: Path) -> dict[str, Any]:
    if scene_count < 1 or seed_start < 0:
        raise TrainOnlyDecisionFeasibilityError("scene count or seed differs")
    try:
        import pybullet as bullet
        import pybullet_data
    except ImportError as error:
        raise TrainOnlyDecisionFeasibilityError("PyBullet unavailable") from error
    horizons = (20, 40, 80); candidate_count = 16
    distances = np.empty((scene_count, candidate_count, len(horizons)), np.float64)
    finals = np.empty((scene_count, candidate_count, len(horizons), 3), np.float64)
    starts = np.empty((scene_count, 3), np.float64); goals = np.empty((scene_count, 3), np.float64)
    candidates = np.empty((scene_count, candidate_count, horizons[-1], 3), np.float64)
    seeds = np.arange(seed_start, seed_start + scene_count, dtype=np.int64)
    client = bullet.connect(bullet.DIRECT)
    if client < 0: raise TrainOnlyDecisionFeasibilityError("DIRECT connection failed")
    try:
        bullet.setAdditionalSearchPath(pybullet_data.getDataPath(), physicsClientId=client)
        orientation = bullet.getQuaternionFromEuler([np.pi, 0., 0.]); joints = list(range(7)); forces = [87., 87., 87., 87., 12., 12., 12.]
        for scene, seed in enumerate(seeds):
            rng = np.random.default_rng(int(seed)); bullet.resetSimulation(physicsClientId=client)
            bullet.setPhysicsEngineParameter(deterministicOverlappingPairs=1, numSolverIterations=100, physicsClientId=client)
            bullet.setTimeStep(1 / 240, physicsClientId=client); bullet.setGravity(0, 0, -9.81, physicsClientId=client); bullet.loadURDF("plane.urdf", physicsClientId=client)
            robot = bullet.loadURDF("franka_panda/panda.urdf", useFixedBase=True, physicsClientId=client)
            cube_start = np.array([rng.uniform(.52, .58), rng.uniform(-.08, .08), .025]); goal = cube_start + np.array([rng.uniform(.10, .16), rng.uniform(-.05, .05), 0.])
            cube = bullet.loadURDF("cube_small.urdf", cube_start.tolist(), physicsClientId=client); bullet.changeDynamics(cube, -1, lateralFriction=.6, rollingFriction=.001, spinningFriction=.001, physicsClientId=client)
            for joint, value in enumerate([0., -.3, 0., -2.2, 0., 2., .8]): bullet.resetJointState(robot, joint, value, physicsClientId=client)
            start = np.array([cube_start[0] - .09, cube_start[1], .035]); ik = bullet.calculateInverseKinematics(robot, 11, start.tolist(), orientation, maxNumIterations=200, residualThreshold=1e-8, physicsClientId=client)
            for joint in joints: bullet.resetJointState(robot, joint, ik[joint], physicsClientId=client)
            for joint in (9, 10): bullet.resetJointState(robot, joint, 0., physicsClientId=client)
            for link in range(-1, 12): bullet.setCollisionFilterPair(robot, cube, link, -1, enableCollision=0, physicsClientId=client)
            bullet.setJointMotorControlArray(robot, joints, bullet.POSITION_CONTROL, targetPositions=ik[:7], forces=forces, physicsClientId=client); bullet.setJointMotorControlArray(robot, [9, 10], bullet.POSITION_CONTROL, targetPositions=[0., 0.], forces=[20., 20.], physicsClientId=client)
            for _ in range(120): bullet.stepSimulation(physicsClientId=client)
            for link in range(-1, 12): bullet.setCollisionFilterPair(robot, cube, link, -1, enableCollision=1, physicsClientId=client)
            bullet.performCollisionDetection(physicsClientId=client); saved = bullet.saveState(physicsClientId=client)
            sequence = _candidate_sequences(goal - cube_start); candidates[scene] = sequence; starts[scene] = cube_start; goals[scene] = goal
            try:
                for candidate_index in range(candidate_count):
                    bullet.restoreState(saved, physicsClientId=client)
                    horizon_index = 0
                    for step, action in enumerate(sequence[candidate_index], 1):
                        eef = np.asarray(bullet.getLinkState(robot, 11, computeForwardKinematics=True, physicsClientId=client)[4]); desired = eef + action
                        ik = bullet.calculateInverseKinematics(robot, 11, desired.tolist(), orientation, maxNumIterations=100, residualThreshold=1e-7, physicsClientId=client)
                        bullet.setJointMotorControlArray(robot, joints, bullet.POSITION_CONTROL, targetPositions=ik[:7], forces=forces, physicsClientId=client); bullet.setJointMotorControlArray(robot, [9, 10], bullet.POSITION_CONTROL, targetPositions=[0., 0.], forces=[20., 20.], physicsClientId=client)
                        for _ in range(12): bullet.stepSimulation(physicsClientId=client)
                        if step == horizons[horizon_index]:
                            final = np.asarray(bullet.getBasePositionAndOrientation(cube, physicsClientId=client)[0]); finals[scene, candidate_index, horizon_index] = final; distances[scene, candidate_index, horizon_index] = np.linalg.norm(final[:2] - goal[:2]); horizon_index += 1
                            if horizon_index == len(horizons): break
            finally: bullet.removeState(saved, physicsClientId=client)
    finally: bullet.disconnect(client)
    success = distances <= .04; best = distances.min(axis=1); worst = distances.max(axis=1); random_expected = distances.mean(axis=1)
    per_horizon = {}
    for index, horizon in enumerate(horizons):
        mixed = np.any(success[:, :, index], axis=1) & np.any(~success[:, :, index], axis=1)
        per_horizon[str(horizon)] = {"oracle_success_rate": float(np.mean(np.any(success[:, :, index], axis=1))), "mixed_success_failure_scene_fraction": float(np.mean(mixed)), "median_best_worst_goal_distance_gap_m": float(np.median(worst[:, index] - best[:, index])), "median_oracle_random_regret_m": float(np.median(random_expected[:, index] - best[:, index])), "median_oracle_goal_distance_m": float(np.median(best[:, index]))}
    qualified = [int(h) for h in horizons if per_horizon[str(h)]["oracle_success_rate"] >= .5 and per_horizon[str(h)]["mixed_success_failure_scene_fraction"] >= .75 and per_horizon[str(h)]["median_best_worst_goal_distance_gap_m"] >= .08 and per_horizon[str(h)]["median_oracle_random_regret_m"] >= .03]
    artifact = _write(output_npz, {"episode_seed": seeds, "cube_start": starts, "goal": goals, "candidate_action_sequences": candidates, "final_cube_by_horizon": finals, "goal_distance_by_horizon": distances}, ["episode_seed", "cube_start", "goal", "candidate_action_sequences", "final_cube_by_horizon", "goal_distance_by_horizon"])
    result = {"schema":"worldmodel.round668.train-only-decision-feasibility.v1","role":"development_training_only","scene_count":scene_count,"candidate_count":candidate_count,"horizons":list(horizons),"success_goal_distance_m":.04,"metrics_by_horizon":per_horizon,"qualified_horizons":qualified,"feasibility_passed":bool(qualified),"artifact":artifact,"protected_roles_assigned":False,"protected_targets_materialized":False,"training_performed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["feasibility_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest(); output_json.write_bytes(canonical(result)); return result


__all__ = ["TrainOnlyDecisionFeasibilityError", "execute_train_only_feasibility"]
