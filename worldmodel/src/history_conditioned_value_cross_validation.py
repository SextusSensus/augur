"""Deterministic grouped cross-validation for Round 669 candidate-value models."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from .panda_push_typed_transitions import _write
from .variable_scene_reasoning_contract import canonical


class ValueCrossValidationError(ValueError):
    pass


def _valid(row: dict) -> bool:
    body = dict(row); identity = body.pop("evidence_identity", None)
    return identity == hashlib.sha256(canonical(body)).hexdigest()


def _candidate_summary(actions: np.ndarray) -> np.ndarray:
    total = actions.sum(axis=2); absolute = np.abs(actions).sum(axis=2); maximum = np.abs(actions).max(axis=2)
    active = np.mean(np.linalg.norm(actions, axis=3) > 1e-12, axis=2)[..., None]
    direction = actions[:, :, :, :2]
    dot = np.sum(direction[:, :, 1:] * direction[:, :, :-1], axis=3)
    changes = np.mean(dot < -1e-12, axis=2)[..., None]
    return np.concatenate((total, absolute, maximum, active, changes), axis=2)


def _features(data: dict[str, np.ndarray], *, history: bool) -> np.ndarray:
    scenes, candidates = data["goal_distance"].shape
    state = np.repeat(data["decision_state"][:, None, :], candidates, axis=1)
    delta = np.repeat((data["goal"] - data["decision_state"][:, 3:6])[:, None, :], candidates, axis=1)
    onehot = np.repeat(np.eye(candidates, dtype=np.float64)[None, :, :], scenes, axis=0)
    parts = [state, delta, onehot, _candidate_summary(data["candidate_action_sequences"])]
    if history:
        parts.append(np.repeat(data["history"].reshape(scenes, 1, -1), candidates, axis=1))
    return np.concatenate(parts, axis=2)


def _save_checkpoint(path: Path, model: Any, mean: np.ndarray, scale: np.ndarray, target_mean: float, target_scale: float) -> dict[str, Any]:
    arrays = {"feature_mean":mean,"feature_scale":scale,"target_mean":np.asarray([target_mean]),"target_scale":np.asarray([target_scale])}
    for name, tensor in model.state_dict().items(): arrays["parameter__" + name.replace(".", "__")] = tensor.detach().cpu().numpy()
    return _write(path, arrays, list(arrays))


def _balanced_accuracy(truth: np.ndarray, prediction: np.ndarray) -> float:
    return float(np.mean([np.mean(prediction[truth == label] == label) for label in range(3)]))


def execute(*, authorization_path: Path, gate3_path: Path, prereg_path: Path, dataset_path: Path, checkpoint_dir: Path, predictions_path: Path, output_path: Path) -> dict[str, Any]:
    authorization = json.loads(authorization_path.read_text()); gate3 = json.loads(gate3_path.read_text()); prereg = json.loads(prereg_path.read_text())
    if not _valid(authorization) or authorization.get("status") != "pass" or authorization.get("trainer_source_sha256") != hashlib.sha256(Path(__file__).read_bytes()).hexdigest(): raise ValueCrossValidationError("training authorization differs")
    if not _valid(gate3) or gate3.get("evidence_identity") != prereg["gate3_evidence_identity"]: raise ValueCrossValidationError("Gate 3 lineage differs")
    if hashlib.sha256(prereg_path.read_bytes()).hexdigest() != authorization.get("preregistration_sha256"): raise ValueCrossValidationError("preregistration differs")
    try:
        import torch
        import torch.nn as nn
        import torch.nn.functional as F
    except ImportError as error: raise ValueCrossValidationError("PyTorch unavailable") from error
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    with np.load(dataset_path, allow_pickle=False) as archive: data = {name: archive[name] for name in archive.files}
    scenes, candidates = data["goal_distance"].shape; folds = data["fold"]
    family_features = {"history":_features(data, history=True), "state_only":_features(data, history=False)}
    predictions = {family:{name:np.empty((scenes,candidates),np.float64) for name in ("distance_mean","distance_std","success_probability","constraint_probability")} for family in family_features}
    history_context = np.empty((scenes, candidates, 3), np.float64)
    checkpoint_dir.mkdir(parents=True, exist_ok=True); checkpoint_records=[]; training_records=[]; runtime_steps=0

    class Model(nn.Module):
        def __init__(self, inputs: int, context: bool):
            super().__init__(); self.trunk=nn.Sequential(nn.Linear(inputs,128),nn.SiLU(),nn.Linear(128,128),nn.SiLU()); self.value=nn.Linear(128,4); self.context=nn.Linear(128,3) if context else None
        def forward(self, x):
            h=self.trunk(x); return self.value(h), (self.context(h) if self.context is not None else None)

    pair_scene, pair_i, pair_j, pair_pref = (data[name] for name in ("pair_scene","pair_i","pair_j","pair_preference"))
    config=prereg["models"]; weights=prereg["loss"]
    for family, features3 in family_features.items():
        for fold in range(5):
            seed=config["seeds"][family][fold]; np_rng=np.random.default_rng(seed); torch.manual_seed(seed)
            train_scene=folds!=fold; test_scene=folds==fold; train_rows=np.repeat(train_scene,candidates); test_rows=np.repeat(test_scene,candidates)
            flat=features3.reshape(scenes*candidates,-1); mean=flat[train_rows].mean(0); scale=flat[train_rows].std(0); scale[scale<1e-8]=1.
            x=((flat-mean)/scale).astype(np.float32); target=data["goal_distance"].reshape(-1); target_mean=float(target[train_rows].mean()); target_scale=max(float(target[train_rows].std()),1e-6); y=((target-target_mean)/target_scale).astype(np.float32)
            success=data["success"].reshape(-1).astype(np.float32); violation=data["constraint_violation"].reshape(-1).astype(np.float32); regimes=np.repeat(data["regime"],candidates)
            model=Model(x.shape[1],family=="history"); optimizer=torch.optim.AdamW(model.parameters(),lr=config["learning_rate"],weight_decay=config["weight_decay"])
            train_indices=np.flatnonzero(train_rows); train_pairs=np.flatnonzero(train_scene[pair_scene]); initial_loss=None; final_loss=None
            for step in range(config["optimizer_steps_per_fold_model"]):
                chosen=np_rng.choice(train_indices,size=config["candidate_minibatch_size"],replace=True); pairs=np_rng.choice(train_pairs,size=config["pair_minibatch_size"],replace=True)
                xb=torch.from_numpy(x[chosen]); value, context=model(xb); mean_hat=value[:,0]; logvar=torch.clamp(value[:,1],*weights["log_variance_clamp"])
                loss=weights["Gaussian terminal-distance NLL"]*.5*torch.mean(logvar+(mean_hat-torch.from_numpy(y[chosen]))**2*torch.exp(-logvar))
                loss=loss+weights["binary success log loss"]*F.binary_cross_entropy_with_logits(value[:,2],torch.from_numpy(success[chosen]))+weights["binary constraint log loss"]*F.binary_cross_entropy_with_logits(value[:,3],torch.from_numpy(violation[chosen]))
                left=pair_scene[pairs]*candidates+pair_i[pairs]; right=pair_scene[pairs]*candidates+pair_j[pairs]; pair_x=torch.from_numpy(x[np.concatenate((left,right))]); pair_value,_=model(pair_x); left_mean=pair_value[:len(pairs),0]; right_mean=pair_value[len(pairs):,0]; pref=torch.from_numpy(pair_pref[pairs].astype(np.float32)); pair_loss=torch.mean(F.softplus(pref*(left_mean-right_mean)))
                loss=loss+weights["pairwise logistic preference"]*pair_loss
                if context is not None: loss=loss+weights["context-regime cross entropy"]*F.cross_entropy(context,torch.from_numpy(regimes[chosen]))
                optimizer.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),config["gradient_clip_norm"]); optimizer.step(); runtime_steps+=1
                scalar=float(loss.detach()); initial_loss=scalar if initial_loss is None else initial_loss; final_loss=scalar
            model.eval(); test_indices=np.flatnonzero(test_rows)
            with torch.no_grad(): value, context=model(torch.from_numpy(x[test_indices])); raw=value.numpy(); context_np=None if context is None else torch.softmax(context,dim=1).numpy()
            scene_indices=np.flatnonzero(test_scene); shape=(len(scene_indices),candidates)
            predictions[family]["distance_mean"][test_scene]=raw[:,0].reshape(shape)*target_scale+target_mean
            predictions[family]["distance_std"][test_scene]=np.exp(.5*np.clip(raw[:,1],*weights["log_variance_clamp"])).reshape(shape)*target_scale
            predictions[family]["success_probability"][test_scene]=1/(1+np.exp(-raw[:,2].reshape(shape)))
            predictions[family]["constraint_probability"][test_scene]=1/(1+np.exp(-raw[:,3].reshape(shape)))
            if context_np is not None: history_context[test_scene]=context_np.reshape(len(scene_indices),candidates,3)
            checkpoint=_save_checkpoint(checkpoint_dir/f"{family}-fold{fold}.npz",model,mean,scale,target_mean,target_scale); checkpoint_records.append({"family":family,"fold":fold,"seed":seed,"artifact":checkpoint})
            training_records.append({"family":family,"fold":fold,"steps":config["optimizer_steps_per_fold_model"],"initial_loss":initial_loss,"final_loss":final_loss})

    selectors={}
    for family in ("history","state_only"):
        score=predictions[family]["distance_mean"]+.25*predictions[family]["distance_std"]+predictions[family]["constraint_probability"]
        selectors[family]=np.argmin(score,axis=1)
    action_sum=data["candidate_action_sequences"].sum(axis=2); cube=data["decision_state"][:,3:6]; goal=data["goal"]
    unit_distance=np.linalg.norm((cube[:,None,:]+action_sum)[:,:,:2]-goal[:,None,:2],axis=2); selectors["rollout_distance"]=np.argmin(unit_distance,axis=1)
    analytic=np.empty(scenes,np.int64)
    displacement=data["final_cube"]-cube[:,None,:]
    for fold in range(5):
        train=folds!=fold; test=folds==fold; numerator=float(np.sum(action_sum[train]*displacement[train])); denominator=float(np.sum(action_sum[train]**2)); gain=numerator/max(denominator,1e-12)
        predicted=cube[test,None,:]+gain*action_sum[test]; analytic[test]=np.argmin(np.linalg.norm(predicted[:,:,:2]-goal[test,None,:2],axis=2),axis=1)
    selectors["analytic"]=analytic; selectors["random"]=np.asarray([np.random.default_rng(669600+scene).integers(0,candidates) for scene in range(scenes)],np.int64)

    metrics={}; oracle=data["goal_distance"].min(axis=1)
    for name, selected in selectors.items():
        values=data["goal_distance"][np.arange(scenes),selected]; violations=data["constraint_violation"][np.arange(scenes),selected]
        metrics[name]={"mean_terminal_goal_distance":float(values.mean()),"success_rate":float(np.mean(values<=.04)),"mean_regret_to_oracle":float(np.mean(values-oracle)),"constraint_violation_rate":float(violations.mean()),"selection_sha256":hashlib.sha256(selected.astype("<i8").tobytes()).hexdigest()}
    for family in ("history","state_only"):
        error=predictions[family]["distance_mean"]-data["goal_distance"]; std=np.maximum(predictions[family]["distance_std"],1e-8); probability=np.clip(predictions[family]["success_probability"],1e-8,1-1e-8)
        pref_correct=[]
        for scene,i,j,pref in zip(pair_scene,pair_i,pair_j,pair_pref): pref_correct.append((predictions[family]["distance_mean"][scene,i]<predictions[family]["distance_mean"][scene,j])==(pref>0))
        metrics[family].update({"distance_rmse":float(np.sqrt(np.mean(error**2))),"distance_gaussian_nll":float(np.mean(np.log(std)+.5*(error/std)**2)),"success_log_loss":float(np.mean(-(data["success"]*np.log(probability)+(~data["success"])*np.log(1-probability)))),"pairwise_ranking_accuracy":float(np.mean(pref_correct))})
    context_prediction=np.argmax(history_context.mean(axis=1),axis=1); history_context_accuracy=_balanced_accuracy(data["regime"],context_prediction); state_context_accuracy=1/3
    metrics["history"]["context_balanced_accuracy"]=history_context_accuracy; metrics["state_only"]["context_balanced_accuracy"]=state_context_accuracy
    req=prereg["qualification_requirements"]; criteria={"history_value_mean_distance_ratio_vs_analytic":metrics["history"]["mean_terminal_goal_distance"]<=req["history_value_mean_distance_ratio_vs_analytic_max"]*metrics["analytic"]["mean_terminal_goal_distance"],"history_value_success_rate_advantage":metrics["history"]["success_rate"]>=metrics["analytic"]["success_rate"]+req["history_value_success_rate_minimum_advantage"],"history_value_regret_ratio_vs_state_only":metrics["history"]["mean_regret_to_oracle"]<=req["history_value_regret_ratio_vs_state_only_max"]*metrics["state_only"]["mean_regret_to_oracle"],"history_context_balanced_accuracy":history_context_accuracy>=req["history_context_balanced_accuracy_min"],"history_context_advantage_over_state_only":history_context_accuracy-state_context_accuracy>=req["history_context_advantage_over_state_only_min"],"constraint_violation_noninferiority":metrics["history"]["constraint_violation_rate"]<=metrics["analytic"]["constraint_violation_rate"]+req["constraint_violation_maximum_excess_vs_analytic"]}
    prediction_arrays={}
    for family,rows in predictions.items():
        for name,value in rows.items(): prediction_arrays[f"{family}__{name}"]=value
    prediction_arrays["history_context_probability"]=history_context
    for name,value in selectors.items(): prediction_arrays[f"selection__{name}"]=value
    artifact=_write(predictions_path,prediction_arrays,list(prediction_arrays))
    accepted=all(criteria.values()); result={"schema":"worldmodel.round669.train-only-value-cross-validation.v1","round":669,"gate":4,"status":"qualified" if accepted else "not_qualified","authorization_evidence_identity":authorization["evidence_identity"],"runtime_optimizer_steps":runtime_steps,"training_records":training_records,"checkpoint_records":checkpoint_records,"out_of_fold_prediction_artifact":artifact,"metrics":metrics,"qualification_criteria":criteria,"criteria_passed":sum(criteria.values()),"criteria_total":len(criteria),"accepted":accepted,"protected_roles_assigned":False,"protected_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["cross_validation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest(); output_path.write_bytes(canonical(result)); return result


__all__=["ValueCrossValidationError","execute"]
