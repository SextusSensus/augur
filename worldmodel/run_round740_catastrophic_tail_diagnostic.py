from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id, sha256
from src.round728_differentiable_peg_utility import differentiable_peg_utility
from src.round736_factorized_recurrent_belief_value import FactorizedRecurrentBeliefValue


def native_predictions(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    scores=[]; successes=[]; information=[]; successors=[]
    for run in runs:
        payload=torch.load(root/run["checkpoint_path"],map_location="cpu",weights_only=False); model=FactorizedRecurrentBeliefValue(); model.load_state_dict(payload["model_state_dict"],strict=True); model.eval(); norm=payload["normalization"]; h=((data["history"]-norm["history_mean"].numpy())/norm["history_scale"].numpy()).astype(np.float32); q=((data["query"]-norm["query_mean"].numpy())/norm["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): out=model(torch.from_numpy(h),torch.from_numpy(data["history_length"]),torch.from_numpy(q)); probability=torch.softmax(out["mode_logits"],dim=-1); residual=torch.sum(probability[...,None]*out["mode_residuals"],dim=2).numpy()
        scores.append(out["expected_utility"].numpy()*float(norm["utility_scale"])+float(norm["utility_mean"])); successes.append(torch.sigmoid(out["success_logit"]).numpy()); information.append(out["information_gain"].numpy()); successors.append(data["base_successor"]+residual*norm["residual_scale"].numpy())
    return np.asarray(scores),np.asarray(successes),np.asarray(information),np.asarray(successors)


def role_diagnostic(root:Path,path:Path,source:dict[str,np.ndarray],runs:list[dict])->dict:
    data=load(path); member,success,information,successors=native_predictions(root,data,runs); mean=member.mean(0);std=member.std(0);parent=mean-std;selected=np.argmax(parent,axis=1);oracle=np.argmax(data["target_utility"],axis=1);row=np.arange(len(selected));regret=data["target_utility"][row,oracle]-data["target_utility"][row,selected];epsilon=regret>.01;catastrophic=regret>.1; agreement=np.asarray([np.mean(np.argmax(member[:,i],axis=1)==selected[i]) for i in row]);ordered=np.sort(parent,axis=1);margin=ordered[:,-1]-ordered[:,-2];scale=np.mean([torch.load(root/run["checkpoint_path"],map_location="cpu",weights_only=False)["normalization"]["residual_scale"].numpy() for run in runs],axis=0);active=data["target_mask"][row,selected];delta=((successors.mean(0)[row,selected]-data["target_successor"][row,selected])/scale);transition=np.sqrt(np.sum(delta**2*active,axis=1)/np.maximum(active.sum(1),1));original=data["original_index"];state=source["state"][original];distance=np.linalg.norm(state[:,1,:3]-state[:,2,:3],axis=1)
    with torch.inference_mode(): analytic=differentiable_peg_utility(torch.from_numpy(data["base_successor"].reshape(-1,8,4,31)),torch.from_numpy(source["state"][original].astype(np.float32)),torch.from_numpy(source["task_geometry"][original].astype(np.float32))).numpy()
    analytic_disagreement=np.max(np.abs(parent-analytic),axis=1); scores={"member_argmax_disagreement":1-agreement,"selected_score_standard_deviation":std[row,selected],"negative_top_two_margin":-margin,"one_minus_predicted_success":1-success.mean(0)[row,selected],"predicted_information_gain":information.mean(0)[row,selected],"peg_hole_proximity":-distance,"analytic_parent_disagreement":analytic_disagreement};top_count=int(np.ceil(.1*len(row)));ranking={}
    for name,risk in scores.items():
        top=np.argsort(-risk,kind="stable")[:top_count]; captured=int(catastrophic[top].sum()); total=int(catastrophic.sum()); ranking[name]={"top_count":top_count,"catastrophic_captured":captured,"catastrophic_total":total,"catastrophic_recall":float(captured/total) if total else 1.,"catastrophic_precision":float(captured/top_count),"epsilon_failure_captured":int(epsilon[top].sum()),"epsilon_failure_recall":float(epsilon[top].sum()/epsilon.sum()) if epsilon.any() else 1.}
    return {"state_count":len(row),"epsilon_failure_count":int(epsilon.sum()),"catastrophic_failure_count":int(catastrophic.sum()),"total_regret_mass":float(regret.sum()),"catastrophic_regret_mass":float(regret[catastrophic].sum()),"catastrophic_regret_mass_fraction":float(regret[catastrophic].sum()/regret.sum()) if regret.sum()>0 else 0.,"maximum_regret":float(regret.max()),"mean_selected_transition_error":{"all":float(transition.mean()),"catastrophic":float(transition[catastrophic].mean()) if catastrophic.any() else 0.},"analytic_rescue_count":int(np.sum(catastrophic & (np.argmax(analytic,axis=1)==oracle))),"catastrophic_episode_seeds":data["episode_seed"][catastrophic].astype(int).tolist(),"catastrophic_step_indices":data["step_index"][catastrophic].astype(int).tolist(),"prospective_risk_rankings":ranking}


def main()->None:
    root=Path(__file__).resolve().parent; build=root/"build-round740-catastrophic-tail-diagnostic";build.mkdir(exist_ok=True);parent=json.loads((root/"build-round736-factorized-belief-value/training-result.json").read_text());cal=json.loads((root/"build-round739-bounded-retention/calibration-verification.json").read_text())
    with np.load(root/"data/round739-fresh-evaluation-corpus/counterfactuals.npz",allow_pickle=False) as z:source={k:z[k].copy() for k in z.files}
    paths={"selection":root/"data/round739-selection-tensors/selection.npz","calibration":root/"data/round739-calibration-tensors/calibration.npz"};roles={k:role_diagnostic(root,p,source,parent["runs"]) for k,p in paths.items()};names=roles["selection"]["prospective_risk_rankings"].keys(); detectable=any(all(roles[role]["prospective_risk_rankings"][name]["catastrophic_recall"]==1 for role in roles) for name in names);improved=any(any(x["catastrophic_precision"]>roles[role]["catastrophic_failure_count"]/roles[role]["state_count"] for x in roles[role]["prospective_risk_rankings"].values()) for role in roles);interpretation="detectable_tail" if detectable else "partially_detectable_tail" if improved else "undetectable_tail";r={"schema":"worldmodel.round740.catastrophic-tail-diagnostic.v1","round":740,"status":"complete_pending_independent_verification","interpretation":interpretation,"round739_calibration_evidence_id":cal["evidence_id"],"parent_training_result_id":parent["result_id"],"preregistration_sha256":sha256(root/"specs/round740_catastrophic_tail_diagnostic_preregistration.json"),"role_artifact_sha256":{k:sha256(p) for k,p in paths.items()},"roles":roles,"model_selection_performed":False,"percentage_credit":0,"outer_collection_permission":"denied","fresh_closed_loop_permission":"denied","round684_seeds_opened":False,"hardware_dispatch_count":0};r["result_id"]=canonical_id(r);(build/"diagnostic-result.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
if __name__=="__main__":main()
