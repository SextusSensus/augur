"""Permutation-safe PyTorch graph core for Round 631 physical reasoning."""

from __future__ import annotations

import math
import hashlib
import json
import re
from dataclasses import dataclass
from typing import Mapping

import torch
from torch import Tensor, nn

from .contracts import ContractValidationError


@dataclass(frozen=True)
class PhysicsGraphConfig:
    hidden_dimension: int = 128
    message_layers: int = 3
    type_count: int = 256
    residual_position_bound_m: float = 0.25
    residual_rotation_bound_rad: float = 0.5
    residual_linear_velocity_bound_m_s: float = 1.0
    residual_angular_velocity_bound_rad_s: float = 2.0
    epistemic_member_id: int = 0

    def validate(self) -> None:
        values = (
            self.residual_position_bound_m, self.residual_rotation_bound_rad,
            self.residual_linear_velocity_bound_m_s, self.residual_angular_velocity_bound_rad_s,
        )
        if self.hidden_dimension < 16 or self.message_layers < 1 or self.type_count < 2:
            raise ContractValidationError("graph dimensions are invalid")
        if any(not math.isfinite(x) or x <= 0.0 for x in values):
            raise ContractValidationError("residual bounds are invalid")
        if self.epistemic_member_id < 0:
            raise ContractValidationError("epistemic member id is invalid")


@dataclass(frozen=True)
class ActionScoringPolicy:
    minimum_member_feasibility: float = 0.0
    maximum_constraint_probability: float = 1.0
    epistemic_penalty: float = 0.1
    aleatoric_penalty: float = 0.05

    def validate(self)->None:
        values=(self.minimum_member_feasibility,self.maximum_constraint_probability,self.epistemic_penalty,self.aleatoric_penalty)
        if any(not math.isfinite(x) for x in values) or not 0.0<=self.minimum_member_feasibility<=1.0 or not 0.0<=self.maximum_constraint_probability<=1.0 or self.epistemic_penalty<0.0 or self.aleatoric_penalty<0.0:raise ContractValidationError("action scoring policy is invalid")


class _MLP(nn.Module):
    def __init__(self, input_dimension: int, hidden: int, output_dimension: int):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Linear(input_dimension, hidden), nn.SiLU(), nn.LayerNorm(hidden),
            nn.Linear(hidden, hidden), nn.SiLU(), nn.Linear(hidden, output_dimension),
        )

    def forward(self, value: Tensor) -> Tensor:
        return self.layers(value)


class BodyConditionedPhysicsGraphCore(nn.Module):
    """One shared graph model over bodies, relations, joints, contacts, goals, and actions."""

    def __init__(self, config: PhysicsGraphConfig = PhysicsGraphConfig()):
        super().__init__(); config.validate(); self.config = config; h = config.hidden_dimension
        self.body_type = nn.Embedding(config.type_count, 16)
        self.relation_type = nn.Embedding(config.type_count, 8)
        self.joint_type = nn.Embedding(config.type_count, 8)
        self.body_encoder = _MLP(24 + 16, h, h)
        self.global_encoder = _MLP(32 + 16 + 1, h, h)
        self.relation_encoder = _MLP(13 + 8 + 2 * h, h, h)
        self.joint_encoder = _MLP(10 + 8 + 2 * h, h, h)
        self.contact_encoder = _MLP(14 + 2 * h, h, h)
        self.updates = nn.ModuleList(_MLP(3 * h, h, h) for _ in range(config.message_layers))
        self.residual_head = _MLP(2 * h, h, 12)
        self.uncertainty_head = _MLP(2 * h, h, 12)
        self.body_contact_head = _MLP(2 * h, h, 3)
        self.body_constraint_head = _MLP(2 * h, h, 4)
        self.contact_mode_head = _MLP(2 * h + 14, h, 3)
        self.value_head = _MLP(2 * h, h, 1)
        self.feasibility_head = _MLP(2 * h, h, 1)

    def deterministic_initialize(self, seed: int) -> None:
        if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
            raise ContractValidationError("initialization seed is invalid")
        torch.manual_seed(seed); torch.use_deterministic_algorithms(True)
        with torch.no_grad():
            for module in self.modules():
                if isinstance(module, nn.Linear):
                    nn.init.xavier_uniform_(module.weight); nn.init.zeros_(module.bias)
                elif isinstance(module, nn.Embedding):
                    nn.init.normal_(module.weight, mean=0.0, std=0.02)
                elif isinstance(module, nn.LayerNorm):
                    nn.init.ones_(module.weight); nn.init.zeros_(module.bias)

    def zero_learned_transition(self) -> None:
        """Zero only the final residual layer for an exact analytic reduction audit."""
        layer = self.residual_head.layers[-1]
        assert isinstance(layer, nn.Linear)
        with torch.no_grad(): layer.weight.zero_(); layer.bias.zero_()

    def forward(self, tensors: Mapping[str, Tensor], analytic_next_body: Tensor) -> dict[str, Tensor]:
        _validate(tensors, analytic_next_body, self.config.type_count)
        body_mask=tensors["body_mask"]; relation_mask=tensors["relation_mask"]; joint_mask=tensors["joint_mask"]; contact_mask=tensors["contact_mask"]
        # Geometry is encoded in a permutation-invariant scene-local consensus frame.
        # This removes arbitrary global translation and proper rotation from every
        # learned scalar. Typed action and goal channels are body-local by contract.
        canonical, root_orientation = _canonicalize_scene(tensors)
        h=self.body_encoder(torch.cat((canonical["body"],self.body_type(tensors["body_type"])),dim=-1));h=h*body_mask.unsqueeze(-1)
        global_context=self.global_encoder(torch.cat((tensors["action"]*tensors["action_mask"],tensors["goal"]*tensors["goal_mask"],tensors["duration_s"]),dim=-1))
        for update in self.updates:
            aggregate=torch.zeros_like(h)
            aggregate=aggregate+_messages(h,canonical["relation"],tensors["relation_index"],relation_mask,self.relation_encoder,self.relation_type(tensors["relation_type"]))
            aggregate=aggregate+_messages(h,canonical["joint"],tensors["joint_index"],joint_mask,self.joint_encoder,self.joint_type(tensors["joint_type"]))
            aggregate=aggregate+_messages(h,canonical["contact"],tensors["contact_index"],contact_mask,self.contact_encoder,None)
            context=global_context.unsqueeze(1).expand(-1,h.shape[1],-1)
            h=(h+update(torch.cat((h,aggregate,context),dim=-1)))*body_mask.unsqueeze(-1)
        context=global_context.unsqueeze(1).expand(-1,h.shape[1],-1);body_context=torch.cat((h,context),dim=-1)
        raw=self.residual_head(body_context); bounds=raw.new_tensor([self.config.residual_position_bound_m]*3+[self.config.residual_rotation_bound_rad]*3+[self.config.residual_linear_velocity_bound_m_s]*3+[self.config.residual_angular_velocity_bound_rad_s]*3)
        bounded_local=torch.tanh(raw)*bounds; bounded_local=bounded_local*body_mask.unsqueeze(-1)
        bounded=_residual_to_world(bounded_local,root_orientation)*body_mask.unsqueeze(-1)
        next_body=_compose_body(analytic_next_body,bounded,body_mask)
        scale=(torch.nn.functional.softplus(self.uncertainty_head(body_context))+1e-6)*body_mask.unsqueeze(-1)
        body_contact=self.body_contact_head(body_context)*body_mask.unsqueeze(-1);constraint=self.body_constraint_head(body_context)*body_mask.unsqueeze(-1)
        src=_gather(h,tensors["contact_index"][...,0]);dst=_gather(h,tensors["contact_index"][...,1]);contact_modes=self.contact_mode_head(torch.cat((src,dst,canonical["contact"]),dim=-1))*contact_mask.unsqueeze(-1)
        denominator=body_mask.sum(dim=1,keepdim=True).clamp_min(1.0);pooled=(h*body_mask.unsqueeze(-1)).sum(dim=1)/denominator
        global_heads=torch.cat((pooled,global_context),dim=-1)
        return {"next_body":next_body,"bounded_residual":bounded,"aleatoric_scale":scale,"body_contact_logits":body_contact,"constraint_violation_logits":constraint,"contact_mode_logits":contact_modes,"goal_conditioned_action_value":self.value_head(global_heads),"feasibility_logit":self.feasibility_head(global_heads),"epistemic_member_identity":torch.full((h.shape[0],1),self.config.epistemic_member_id,dtype=torch.int64,device=h.device),"body_mask":body_mask,"contact_mask":contact_mask}


def ensemble_distribution(models:list[BodyConditionedPhysicsGraphCore],tensors:Mapping[str,Tensor],analytic_next_body:Tensor)->dict[str,Tensor]:
    """Keep member, aleatoric, epistemic, and discrete-event evidence explicit."""
    if not isinstance(models,list) or len(models)<3 or any(not isinstance(model,BodyConditionedPhysicsGraphCore) for model in models):
        raise ContractValidationError("epistemic ensemble requires at least three graph members")
    identities=[model.config.epistemic_member_id for model in models]
    if len(set(identities))!=len(identities):raise ContractValidationError("epistemic member identities are not unique")
    outputs=[model(tensors,analytic_next_body) for model in models]
    floating=("next_body","aleatoric_scale","body_contact_logits","constraint_violation_logits","contact_mode_logits","goal_conditioned_action_value","feasibility_logit")
    if any(not bool(torch.isfinite(output[key]).all()) for output in outputs for key in floating):raise ContractValidationError("ensemble member produced nonfinite output")
    members=torch.stack([output["next_body"] for output in outputs],dim=1)
    # members has [B,E,N,13]; align quaternion signs before the Euclidean mean.
    reference=members[:,0,:,3:7].unsqueeze(1);quaternions=members[:,:,:,3:7];sign=torch.where(torch.sum(quaternions*reference,dim=-1,keepdim=True)<0.0,-1.0,1.0);aligned=quaternions*sign
    mean=members.mean(dim=1);mean_quaternion=aligned.mean(dim=1);mean_quaternion=mean_quaternion/torch.linalg.vector_norm(mean_quaternion,dim=-1,keepdim=True).clamp_min(1e-12);mean=torch.cat((mean[...,:3],mean_quaternion,mean[...,7:]),dim=-1)
    epistemic_std=members.std(dim=1,unbiased=False);aleatoric=torch.stack([output["aleatoric_scale"] for output in outputs],dim=1)
    contact_probabilities=torch.softmax(torch.stack([output["contact_mode_logits"] for output in outputs],dim=1),dim=-1)
    constraint_probabilities=torch.sigmoid(torch.stack([output["constraint_violation_logits"] for output in outputs],dim=1))
    body_contact_probabilities=torch.softmax(torch.stack([output["body_contact_logits"] for output in outputs],dim=1),dim=-1)
    return {"member_next_body":members,"next_body_mean":mean,"epistemic_std":epistemic_std,"member_aleatoric_scale":aleatoric,"contact_mode_probabilities":contact_probabilities,"body_contact_probabilities":body_contact_probabilities,"constraint_violation_probabilities":constraint_probabilities,"member_action_values":torch.stack([output["goal_conditioned_action_value"] for output in outputs],dim=1),"member_feasibility_probabilities":torch.sigmoid(torch.stack([output["feasibility_logit"] for output in outputs],dim=1)),"epistemic_member_identities":torch.tensor(identities,dtype=torch.int64,device=members.device),"body_mask":outputs[0]["body_mask"],"contact_mask":outputs[0]["contact_mask"]}


def counterfactual_rollout(models:list[BodyConditionedPhysicsGraphCore],initial:Mapping[str,Tensor],candidate_actions:Tensor,candidate_action_masks:Tensor,horizon:int,analytic_provider,analytic_provider_identity:str,parent_state_receipt:str)->dict[str,object]:
    """Vectorized recurrent alternatives with immutable input and hash-linked lineage."""
    if not isinstance(horizon,int) or isinstance(horizon,bool) or horizon<8 or horizon>128:raise ContractValidationError("counterfactual horizon is outside contract")
    if not isinstance(analytic_provider_identity,str) or re.fullmatch(r"[0-9a-f]{64}",analytic_provider_identity) is None:raise ContractValidationError("analytic provider identity is invalid")
    if not isinstance(parent_state_receipt,str) or re.fullmatch(r"[0-9a-f]{64}",parent_state_receipt) is None:raise ContractValidationError("parent state receipt is invalid")
    if candidate_actions.ndim!=2 or candidate_actions.shape[0]<8 or candidate_actions.shape[1]!=32 or candidate_action_masks.shape!=candidate_actions.shape or candidate_action_masks.dtype!=torch.bool:raise ContractValidationError("counterfactual action tensor differs")
    if not bool(torch.isfinite(candidate_actions).all()) or bool(((~candidate_action_masks)&(candidate_actions!=0)).any()):raise ContractValidationError("counterfactual action values are invalid")
    if initial["body"].shape[0]!=1:raise ContractValidationError("counterfactual parent must be one immutable state")
    count=candidate_actions.shape[0];current={name:value.expand(count,*value.shape[1:]).clone() for name,value in initial.items()};current["action"]=candidate_actions.clone();current["action_mask"]=candidate_action_masks.clone();initial_copy={name:value.clone() for name,value in initial.items()}
    action_receipts=[]
    for index in range(count):
        payload=candidate_actions[index].detach().cpu().contiguous().numpy().tobytes()+candidate_action_masks[index].detach().cpu().contiguous().numpy().tobytes();action_receipts.append(hashlib.sha256(payload).hexdigest())
    if len(set(action_receipts))!=len(action_receipts):raise ContractValidationError("counterfactual actions are not distinct")
    parents=[parent_state_receipt]*count;receipts=[[] for _ in range(count)];steps=[]
    for step in range(1,horizon+1):
        analytic=analytic_provider(current,step)
        if not isinstance(analytic,Tensor):raise ContractValidationError("analytic provider did not return a tensor")
        distribution=ensemble_distribution(models,current,analytic);next_body=distribution["next_body_mean"]
        scientific=[]
        for branch in range(count):
            state_hash=hashlib.sha256(next_body[branch].detach().cpu().contiguous().numpy().tobytes()).hexdigest();payload={"parent":parents[branch],"action":action_receipts[branch],"step":step,"state_sha256":state_hash,"analytic_provider":analytic_provider_identity,"epistemic_members":distribution["epistemic_member_identities"].tolist()};receipt=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest();receipts[branch].append(receipt);parents[branch]=receipt;scientific.append(payload)
        steps.append({"step":step,"next_body_mean":next_body,"epistemic_std":distribution["epistemic_std"],"member_aleatoric_scale":distribution["member_aleatoric_scale"],"contact_mode_probabilities":distribution["contact_mode_probabilities"],"constraint_violation_probabilities":distribution["constraint_violation_probabilities"],"member_action_values":distribution["member_action_values"],"member_feasibility_probabilities":distribution["member_feasibility_probabilities"],"lineage":scientific})
        updated=current["body"].clone();updated[...,:13]=next_body;current={**current,"body":updated}
    if any(not torch.equal(initial[name],initial_copy[name]) for name in initial):raise ContractValidationError("counterfactual rollout mutated its parent")
    return {"action_count":count,"horizon":horizon,"analytic_provider_identity":analytic_provider_identity,"parent_state_receipt":parent_state_receipt,"action_receipts":action_receipts,"branch_receipts":receipts,"steps":steps,"epistemic_member_identities":[model.config.epistemic_member_id for model in models],"physical_execution_authorized":False}


def score_counterfactual_actions(rollout:Mapping[str,object],candidate_ids:list[str],candidate_supported:list[bool],policy:ActionScoringPolicy=ActionScoringPolicy())->dict[str,object]:
    """Rank receipt-bound alternatives without returning or authorizing actuator values."""
    policy.validate();count=rollout.get("action_count");horizon=rollout.get("horizon")
    if not isinstance(count,int) or not isinstance(horizon,int) or count<1 or horizon<1 or len(candidate_ids)!=count or len(candidate_supported)!=count or len(set(candidate_ids))!=count or any(not isinstance(x,str) or not x for x in candidate_ids) or any(type(x) is not bool for x in candidate_supported):raise ContractValidationError("candidate scoring identity differs")
    action_receipts=rollout.get("action_receipts");branch_receipts=rollout.get("branch_receipts");steps=rollout.get("steps")
    if not isinstance(action_receipts,list) or len(action_receipts)!=count or len(set(action_receipts))!=count or any(not isinstance(x,str) or re.fullmatch(r"[0-9a-f]{64}",x) is None for x in action_receipts):raise ContractValidationError("action receipts differ")
    if not isinstance(branch_receipts,list) or len(branch_receipts)!=count or any(not isinstance(row,list) or len(row)!=horizon for row in branch_receipts) or len({x for row in branch_receipts for x in row})!=count*horizon:raise ContractValidationError("branch receipts differ")
    if not isinstance(steps,list) or len(steps)!=horizon:raise ContractValidationError("rollout steps differ")
    final=steps[-1];required=("member_action_values","member_feasibility_probabilities","constraint_violation_probabilities","epistemic_std","member_aleatoric_scale")
    if any(key not in final or not isinstance(final[key],Tensor) or not bool(torch.isfinite(final[key]).all()) for key in required):raise ContractValidationError("final consequence evidence differs")
    values=final["member_action_values"].squeeze(-1);feasibility=final["member_feasibility_probabilities"].squeeze(-1);constraint=final["constraint_violation_probabilities"];epistemic=final["epistemic_std"];aleatoric=final["member_aleatoric_scale"]
    if values.shape[0]!=count or feasibility.shape!=values.shape or constraint.shape[0]!=count or epistemic.shape[0]!=count or aleatoric.shape[0]!=count:raise ContractValidationError("consequence batch differs")
    rows=[]
    for index,candidate_id in enumerate(candidate_ids):
        member_values=values[index].reshape(-1);minimum_feasibility=float(torch.min(feasibility[index]));maximum_constraint=float(torch.max(constraint[index]));epistemic_scale=float(torch.mean(epistemic[index]));aleatoric_scale=float(torch.mean(aleatoric[index]));score=float(torch.mean(member_values))-policy.epistemic_penalty*epistemic_scale-policy.aleatoric_penalty*aleatoric_scale;reasons=[]
        if not candidate_supported[index]:reasons.append("unsupported_action_capability")
        if minimum_feasibility<policy.minimum_member_feasibility:reasons.append("member_feasibility_below_threshold")
        if maximum_constraint>policy.maximum_constraint_probability:reasons.append("constraint_probability_above_threshold")
        rows.append({"candidate_id":candidate_id,"action_receipt":action_receipts[index],"terminal_branch_receipt":branch_receipts[index][-1],"member_action_values":[float(x) for x in member_values],"minimum_member_feasibility":minimum_feasibility,"maximum_constraint_probability":maximum_constraint,"epistemic_scale":epistemic_scale,"aleatoric_scale":aleatoric_scale,"robust_score":score,"eligible":not reasons,"abstention_reasons":reasons})
    eligible=[row for row in rows if row["eligible"]];eligible.sort(key=lambda row:(-row["robust_score"],row["candidate_id"]));selected=None if not eligible else {"candidate_id":eligible[0]["candidate_id"],"action_receipt":eligible[0]["action_receipt"],"terminal_branch_receipt":eligible[0]["terminal_branch_receipt"]}
    return {"status":"abstain" if selected is None else "proposal_selected","candidates":rows,"selected_proposal":selected,"output_contract":["candidate_id","action_receipt","terminal_branch_receipt"],"raw_actuator_values_returned":False,"execution_authorized":False,"physical_execution_authorized":False}


def _messages(h:Tensor,edge:Tensor,index:Tensor,mask:Tensor,encoder:nn.Module,type_embedding:Tensor|None)->Tensor:
    src=_gather(h,index[...,0]);dst=_gather(h,index[...,1]);parts=[edge]
    if type_embedding is not None:parts.append(type_embedding)
    parts.extend((src,dst));message=encoder(torch.cat(parts,dim=-1))*mask.unsqueeze(-1);result=torch.zeros_like(h)
    for batch in range(h.shape[0]):
        result[batch].index_add_(0,index[batch,:,0],message[batch]);result[batch].index_add_(0,index[batch,:,1],message[batch])
    return result


def _gather(node:Tensor,index:Tensor)->Tensor:
    return torch.gather(node,1,index.unsqueeze(-1).expand(-1,-1,node.shape[-1]))


def _quaternion_multiply(left:Tensor,right:Tensor)->Tensor:
    lx,ly,lz,lw=left.unbind(-1);rx,ry,rz,rw=right.unbind(-1)
    return torch.stack((lw*rx+lx*rw+ly*rz-lz*ry,lw*ry-lx*rz+ly*rw+lz*rx,lw*rz+lx*ry-ly*rx+lz*rw,lw*rw-lx*rx-ly*ry-lz*rz),dim=-1)


def _rotation_quaternion(vector:Tensor)->Tensor:
    angle=torch.linalg.vector_norm(vector,dim=-1,keepdim=True);half=0.5*angle
    # torch.sinc(x)=sin(pi*x)/(pi*x), so this is exactly sin(angle/2)/angle
    # while remaining finite and differentiable at the zero residual of padding.
    scale=0.5*torch.sinc(angle/(2.0*math.pi));xyz=vector*scale
    return torch.cat((xyz,torch.cos(half)),dim=-1)


def _quaternion_conjugate(value:Tensor)->Tensor:
    return torch.cat((-value[...,:3],value[...,3:4]),dim=-1)


def _rotate_vector(quaternion:Tensor,vector:Tensor)->Tensor:
    """Rotate a Cartesian vector by an xyzw unit quaternion."""
    q=quaternion.expand(*vector.shape[:-1],4)
    qxyz=q[...,:3];qw=q[...,3:4]
    twice_cross=2.0*torch.cross(qxyz,vector,dim=-1)
    return vector+qw*twice_cross+torch.cross(qxyz,twice_cross,dim=-1)


def _world_to_root(root_orientation:Tensor,vector:Tensor)->Tensor:
    q=_quaternion_conjugate(root_orientation)
    while q.ndim<vector.ndim:q=q.unsqueeze(1)
    return _rotate_vector(q,vector)


def _root_to_world(root_orientation:Tensor,vector:Tensor)->Tensor:
    q=root_orientation
    while q.ndim<vector.ndim:q=q.unsqueeze(1)
    return _rotate_vector(q,vector)


def _canonicalize_scene(tensors:Mapping[str,Tensor])->tuple[dict[str,Tensor],Tensor]:
    """Express world-frame geometry in a permutation-invariant scene frame.

    Relative orientation, inertia, geometry, joint scalars, and typed goal/action
    channels are already body-local or frame invariant and remain unchanged.
    """
    mask=tensors["body_mask"]
    weights=mask.to(tensors["body"].dtype)
    denominator=weights.sum(dim=1,keepdim=True).clamp_min(1.0)
    root_position=(tensors["body"][...,:3]*weights.unsqueeze(-1)).sum(dim=1)/denominator
    # The principal eigenvector of sum(q q^T) is invariant to body order and
    # quaternion sign. Under a proper global rotation it transforms by the same
    # quaternion left-action, giving a covariant consensus orientation.
    quaternions=tensors["body"][...,3:7]
    scatter=torch.einsum("bn,bni,bnj->bij",weights,quaternions,quaternions)
    _,eigenvectors=torch.linalg.eigh(scatter)
    root_orientation=eigenvectors[...,-1]
    root_orientation=torch.where(root_orientation[...,3:4]<0.0,-root_orientation,root_orientation)

    body=tensors["body"].clone()
    body[...,:3]=_world_to_root(root_orientation,body[...,:3]-root_position.unsqueeze(1))
    root_inverse=_quaternion_conjugate(root_orientation).unsqueeze(1)
    body[...,3:7]=_quaternion_multiply(root_inverse.expand_as(body[...,3:7]),body[...,3:7])
    body[...,3:7]=torch.where(body[...,6:7]<0.0,-body[...,3:7],body[...,3:7])
    body[...,7:10]=_world_to_root(root_orientation,body[...,7:10])
    body[...,10:13]=_world_to_root(root_orientation,body[...,10:13])
    body=body*mask.unsqueeze(-1)

    relation=tensors["relation"].clone()
    relation[...,:3]=_world_to_root(root_orientation,relation[...,:3])
    relation[...,7:10]=_world_to_root(root_orientation,relation[...,7:10])
    relation[...,10:13]=_world_to_root(root_orientation,relation[...,10:13])
    relation=relation*tensors["relation_mask"].unsqueeze(-1)

    joint=tensors["joint"].clone()
    joint[...,:3]=_world_to_root(root_orientation,joint[...,:3])
    joint=joint*tensors["joint_mask"].unsqueeze(-1)

    contact=tensors["contact"].clone()
    contact[...,:3]=_world_to_root(root_orientation,contact[...,:3]-root_position.unsqueeze(1))
    contact[...,3:6]=_world_to_root(root_orientation,contact[...,3:6])
    contact[...,7:10]=_world_to_root(root_orientation,contact[...,7:10])
    contact[...,10:13]=_world_to_root(root_orientation,contact[...,10:13])
    contact=contact*tensors["contact_mask"].unsqueeze(-1)
    return {"body":body,"relation":relation,"joint":joint,"contact":contact},root_orientation


def _residual_to_world(residual:Tensor,root_orientation:Tensor)->Tensor:
    return torch.cat((
        _root_to_world(root_orientation,residual[...,:3]),
        _root_to_world(root_orientation,residual[...,3:6]),
        _root_to_world(root_orientation,residual[...,6:9]),
        _root_to_world(root_orientation,residual[...,9:12]),
    ),dim=-1)


def _compose_body(analytic:Tensor,residual:Tensor,mask:Tensor)->Tensor:
    position=analytic[...,:3]+residual[...,:3];quaternion=_quaternion_multiply(_rotation_quaternion(residual[...,3:6]),analytic[...,3:7]);quaternion=quaternion/torch.linalg.vector_norm(quaternion,dim=-1,keepdim=True).clamp_min(1e-12);linear=analytic[...,7:10]+residual[...,6:9];angular=analytic[...,10:13]+residual[...,9:12];result=torch.cat((position,quaternion,linear,angular),dim=-1);return result*mask.unsqueeze(-1)


def _validate(t:Mapping[str,Tensor],analytic:Tensor,type_count:int)->None:
    required={"body","body_type","body_mask","relation","relation_index","relation_type","relation_mask","joint","joint_index","joint_type","joint_mask","contact","contact_index","contact_mask","goal","goal_mask","action","action_mask","duration_s"}
    if set(t)!=required:raise ContractValidationError("graph tensor fields differ")
    body=t["body"];batch,n=body.shape[:2]
    shapes={"body":(batch,n,24),"body_type":(batch,n),"body_mask":(batch,n),"relation":(batch,64,13),"relation_index":(batch,64,2),"relation_type":(batch,64),"relation_mask":(batch,64),"joint":(batch,32,10),"joint_index":(batch,32,2),"joint_type":(batch,32),"joint_mask":(batch,32),"contact":(batch,32,14),"contact_index":(batch,32,2),"contact_mask":(batch,32),"goal":(batch,16),"goal_mask":(batch,16),"action":(batch,32),"action_mask":(batch,32),"duration_s":(batch,1)}
    if any(tuple(t[k].shape)!=v for k,v in shapes.items()) or tuple(analytic.shape)!=(batch,n,13):raise ContractValidationError("graph tensor shape differs")
    for key in ("body_mask","relation_mask","joint_mask","contact_mask","goal_mask","action_mask"):
        if t[key].dtype!=torch.bool:raise ContractValidationError(f"{key} dtype differs")
    for key in ("body","relation","joint","contact","goal","action","duration_s"):
        if not torch.is_floating_point(t[key]) or not bool(torch.isfinite(t[key]).all()):raise ContractValidationError(f"{key} contains invalid values")
    if not bool(torch.isfinite(analytic).all()):raise ContractValidationError("analytic proposal is nonfinite")
    if bool(((t["body_type"]<0)|(t["body_type"]>=type_count)).any()) or bool(((t["relation_type"]<0)|(t["relation_type"]>=type_count)).any()) or bool(((t["joint_type"]<0)|(t["joint_type"]>=type_count)).any()):raise ContractValidationError("type taxonomy differs")
    for index_key,mask_key in (("relation_index","relation_mask"),("joint_index","joint_mask"),("contact_index","contact_mask")):
        index=t[index_key];valid=t[mask_key].unsqueeze(-1)
        if bool((((index<0)|(index>=n))&valid).any()):raise ContractValidationError(f"{index_key} references a missing body")
    if bool(((~t["body_mask"].unsqueeze(-1))&(t["body"]!=0)).any()) or bool(((~t["action_mask"])&(t["action"]!=0)).any()):raise ContractValidationError("masked features are nonzero")
    norms=torch.linalg.vector_norm(analytic[...,3:7],dim=-1);valid_norms=norms[t["body_mask"]]
    if valid_norms.numel()==0 or not bool(torch.all(torch.abs(valid_norms-1.0)<=1e-4)):raise ContractValidationError("analytic quaternion is invalid")


__all__=["ActionScoringPolicy","BodyConditionedPhysicsGraphCore","PhysicsGraphConfig","counterfactual_rollout","ensemble_distribution","score_counterfactual_actions"]
