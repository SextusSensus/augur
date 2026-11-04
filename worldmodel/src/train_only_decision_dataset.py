"""Generate direct train-only counterfactual decision supervision for Round 669."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from .panda_push_typed_transitions import _write
from .pinned_panda_push_collection import _observe
from .train_only_decision_feasibility import _candidate_sequences
from .variable_scene_reasoning_contract import canonical


class TrainOnlyDecisionDatasetError(ValueError):
    pass


def _valid_evidence(row: dict) -> bool:
    body = dict(row); identity = body.pop("evidence_identity", None)
    return identity == hashlib.sha256(canonical(body)).hexdigest()


def _history_feature(bullet: Any, client: int, robot: int, cube: int, action: np.ndarray) -> np.ndarray:
    joint = bullet.getJointStates(robot, list(range(7)), physicsClientId=client)
    q = [row[0] for row in joint]; qd = [row[1] for row in joint]
    eef = bullet.getLinkState(robot, 11, computeForwardKinematics=True, physicsClientId=client)[4]
    cube_position, _ = bullet.getBasePositionAndOrientation(cube, physicsClientId=client)
    cube_velocity, _ = bullet.getBaseVelocity(cube, physicsClientId=client)
    contacts = bullet.getContactPoints(bodyA=robot, bodyB=cube, physicsClientId=client)
    force = sum(float(row[9]) for row in contacts)
    return np.asarray([*q, *qd, *eef, *cube_position, *cube_velocity, float(bool(contacts)), force, *action], np.float64)


def execute(*, gate2_path: Path, policy_evidence_path: Path, policy_path: Path, dataset_path: Path, result_path: Path) -> dict[str, Any]:
    gate2 = json.loads(gate2_path.read_text()); policy_evidence = json.loads(policy_evidence_path.read_text()); policy = json.loads(policy_path.read_text())
    if not _valid_evidence(gate2) or gate2.get("status") != "pass" or gate2.get("evidence_identity") != policy["gate2_evidence_identity"]:
        raise TrainOnlyDecisionDatasetError("Gate 2 lineage differs")
    if not _valid_evidence(policy_evidence) or policy_evidence.get("status") != "pass" or policy_evidence.get("policy_sha256") != hashlib.sha256(policy_path.read_bytes()).hexdigest() or policy_evidence.get("executor_source_sha256") != hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        raise TrainOnlyDecisionDatasetError("Gate 3 policy authorization differs")
    try:
        import pybullet as bullet
        import pybullet_data
    except ImportError as error:
        raise TrainOnlyDecisionDatasetError("PyBullet unavailable") from error

    population = policy["scene_population"]; branch = policy["candidate_branches"]; supervision = policy["supervision"]
    scenes, candidates_n, horizon = population["scene_count"], branch["candidate_count"], branch["horizon_steps"]
    seeds = np.arange(population["seed_start"], population["seed_start"] + scenes, dtype=np.int64)
    regime = np.repeat(np.arange(3, dtype=np.int64), population["scenes_per_regime"])
    friction_values = np.asarray(list(population["friction_regimes"].values()), np.float64)
    friction = friction_values[regime]
    fold = np.tile(np.arange(population["scenes_per_regime"], dtype=np.int64) % population["episode_grouped_fold_count"], 3)
    history = np.empty((scenes, policy["history_probe"]["steps"], 28), np.float64)
    decision_state = np.empty((scenes, 13), np.float64); goals = np.empty((scenes, 3), np.float64)
    candidate_sequences = np.empty((scenes, candidates_n, horizon, 3), np.float64)
    final_cube = np.empty((scenes, candidates_n, 3), np.float64)

    client = bullet.connect(bullet.DIRECT)
    if client < 0: raise TrainOnlyDecisionDatasetError("DIRECT connection failed")
    try:
        bullet.setAdditionalSearchPath(pybullet_data.getDataPath(), physicsClientId=client)
        orientation = bullet.getQuaternionFromEuler([np.pi, 0., 0.]); joints = list(range(7)); forces = [87., 87., 87., 87., 12., 12., 12.]
        for scene, seed in enumerate(seeds):
            rng = np.random.default_rng(int(seed)); bullet.resetSimulation(physicsClientId=client)
            bullet.setPhysicsEngineParameter(deterministicOverlappingPairs=1, numSolverIterations=100, physicsClientId=client)
            bullet.setTimeStep(1 / 240, physicsClientId=client); bullet.setGravity(0, 0, -9.81, physicsClientId=client); bullet.loadURDF("plane.urdf", physicsClientId=client)
            robot = bullet.loadURDF("franka_panda/panda.urdf", useFixedBase=True, physicsClientId=client)
            cube_requested = np.array([rng.uniform(.52, .58), rng.uniform(-.08, .08), .025]); goal = cube_requested + np.array([rng.uniform(.10, .16), rng.uniform(-.05, .05), 0.])
            cube = bullet.loadURDF("cube_small.urdf", cube_requested.tolist(), physicsClientId=client)
            bullet.changeDynamics(cube, -1, lateralFriction=float(friction[scene]), rollingFriction=.001, spinningFriction=.001, physicsClientId=client)
            for joint, value in enumerate([0., -.3, 0., -2.2, 0., 2., .8]): bullet.resetJointState(robot, joint, value, physicsClientId=client)
            start = np.array([cube_requested[0] - .09, cube_requested[1], .035]); ik = bullet.calculateInverseKinematics(robot, 11, start.tolist(), orientation, maxNumIterations=200, residualThreshold=1e-8, physicsClientId=client)
            for joint in joints: bullet.resetJointState(robot, joint, ik[joint], physicsClientId=client)
            for joint in (9, 10): bullet.resetJointState(robot, joint, 0., physicsClientId=client)
            for link in range(-1, 12): bullet.setCollisionFilterPair(robot, cube, link, -1, enableCollision=0, physicsClientId=client)
            bullet.setJointMotorControlArray(robot, joints, bullet.POSITION_CONTROL, targetPositions=ik[:7], forces=forces, physicsClientId=client)
            bullet.setJointMotorControlArray(robot, [9, 10], bullet.POSITION_CONTROL, targetPositions=[0., 0.], forces=[20., 20.], physicsClientId=client)
            for _ in range(120): bullet.stepSimulation(physicsClientId=client)
            for link in range(-1, 12): bullet.setCollisionFilterPair(robot, cube, link, -1, enableCollision=1, physicsClientId=client)
            bullet.performCollisionDetection(physicsClientId=client)
            for probe_step in range(policy["history_probe"]["steps"]):
                displacement = policy["history_probe"]["probe_action_displacement_metres"]
                action = np.array([displacement[0], (displacement[1] if probe_step % 2 == 0 else -displacement[1]), displacement[2]], np.float64)
                eef = np.asarray(bullet.getLinkState(robot, 11, computeForwardKinematics=True, physicsClientId=client)[4]); desired = eef + action
                ik = bullet.calculateInverseKinematics(robot, 11, desired.tolist(), orientation, maxNumIterations=100, residualThreshold=1e-7, physicsClientId=client)
                bullet.setJointMotorControlArray(robot, joints, bullet.POSITION_CONTROL, targetPositions=ik[:7], forces=forces, physicsClientId=client)
                for _ in range(policy["history_probe"]["control_substeps_per_step"]): bullet.stepSimulation(physicsClientId=client)
                history[scene, probe_step] = _history_feature(bullet, client, robot, cube, action)
            state = _observe(bullet, client, robot, cube, goal); decision_state[scene] = state; goals[scene] = goal
            sequences = _candidate_sequences(goal - state[3:6], horizon); candidate_sequences[scene] = sequences
            saved = bullet.saveState(physicsClientId=client)
            try:
                for candidate_index, sequence in enumerate(sequences):
                    bullet.restoreState(saved, physicsClientId=client)
                    for action in sequence:
                        eef = np.asarray(bullet.getLinkState(robot, 11, computeForwardKinematics=True, physicsClientId=client)[4]); desired = eef + action
                        ik = bullet.calculateInverseKinematics(robot, 11, desired.tolist(), orientation, maxNumIterations=100, residualThreshold=1e-7, physicsClientId=client)
                        bullet.setJointMotorControlArray(robot, joints, bullet.POSITION_CONTROL, targetPositions=ik[:7], forces=forces, physicsClientId=client)
                        for _ in range(branch["physics_substeps_per_action"]): bullet.stepSimulation(physicsClientId=client)
                    final_cube[scene, candidate_index] = bullet.getBasePositionAndOrientation(cube, physicsClientId=client)[0]
            finally:
                bullet.removeState(saved, physicsClientId=client)
    finally:
        bullet.disconnect(client)

    distance = np.linalg.norm(final_cube[:, :, :2] - goals[:, None, :2], axis=2)
    success = distance <= supervision["success_goal_distance_metres"]
    bounds = policy["constraints"]
    violation = (final_cube[:, :, 0] < bounds["cube_x_bounds_metres"][0]) | (final_cube[:, :, 0] > bounds["cube_x_bounds_metres"][1]) | (final_cube[:, :, 1] < bounds["cube_y_bounds_metres"][0]) | (final_cube[:, :, 1] > bounds["cube_y_bounds_metres"][1]) | (final_cube[:, :, 2] < bounds["cube_z_bounds_metres"][0]) | (final_cube[:, :, 2] > bounds["cube_z_bounds_metres"][1])
    oracle_index = np.argmin(distance + violation * 1.0, axis=1).astype(np.int64); oracle_distance = distance[np.arange(scenes), oracle_index]; regret = distance - oracle_distance[:, None]
    pair_scene, pair_i, pair_j, preference = [], [], [], []
    margin = supervision["pairwise_preference_margin_metres"]
    utility = -distance - violation.astype(np.float64)
    for scene in range(scenes):
        for i in range(candidates_n):
            for j in range(i + 1, candidates_n):
                gap = utility[scene, i] - utility[scene, j]
                if abs(gap) >= margin:
                    pair_scene.append(scene); pair_i.append(i); pair_j.append(j); preference.append(1 if gap > 0 else -1)
    arrays = {"episode_seed":seeds,"regime":regime,"friction":friction,"fold":fold,"history":history,"decision_state":decision_state,"goal":goals,"candidate_action_sequences":candidate_sequences,"final_cube":final_cube,"goal_distance":distance,"success":success,"constraint_violation":violation,"oracle_candidate_index":oracle_index,"oracle_regret":regret,"pair_scene":np.asarray(pair_scene,np.int64),"pair_i":np.asarray(pair_i,np.int64),"pair_j":np.asarray(pair_j,np.int64),"pair_preference":np.asarray(preference,np.int8)}
    order = list(arrays); artifact = _write(dataset_path, arrays, order)
    mixed = np.any(success, 1) & np.any(~success, 1)
    result = {"schema":"worldmodel.round669.train-only-decision-dataset.v1","round":669,"gate":3,"status":"materialized","policy_evidence_identity":policy_evidence["evidence_identity"],"scene_count":scenes,"candidate_count":candidates_n,"candidate_horizon":horizon,"simulator_outcome_count":scenes*candidates_n,"pair_count":len(pair_scene),"friction_regime_counts":np.bincount(regime).tolist(),"fold_counts":np.bincount(fold).tolist(),"quality":{"oracle_success_rate":float(np.mean(np.any(success,1))),"mixed_success_failure_scene_fraction":float(np.mean(mixed)),"mean_oracle_goal_distance_metres":float(np.mean(oracle_distance)),"mean_random_goal_distance_metres":float(np.mean(distance)),"constraint_violation_rate":float(np.mean(violation)),"history_contact_scene_fraction":float(np.mean(history[:,:,24].max(1)>0))},"artifact":artifact,"protected_roles_assigned":False,"protected_targets_materialized":False,"protected_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["decision_dataset_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest(); result_path.write_bytes(canonical(result)); return result


__all__ = ["TrainOnlyDecisionDatasetError", "execute"]
