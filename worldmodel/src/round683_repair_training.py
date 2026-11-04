from __future__ import annotations
import random
from time import perf_counter
from typing import Any
import numpy as np
import torch
import torch.nn.functional as F
from .round680_decision_head import SharedDecisionValueHead

def train_member(features: torch.Tensor, utilities_raw: torch.Tensor, tasks: torch.Tensor,
                 utility_mean: torch.Tensor, utility_scale: torch.Tensor, seed: int,
                 steps: int, device: torch.device) -> tuple[SharedDecisionValueHead,list[dict[str,float]],dict[str,Any]]:
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if device.type=="cuda": torch.cuda.manual_seed_all(seed)
    model=SharedDecisionValueHead().to(device); optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=1e-4)
    generator=torch.Generator(device="cpu").manual_seed(seed); trace=[]; started=perf_counter(); count=features.shape[0]
    upper=torch.triu(torch.ones((8,8),dtype=torch.bool,device=device),diagonal=1)
    for step in range(1,steps+1):
        indices=torch.randint(0,count,(64,),generator=generator).to(device); x=features[indices]; raw=utilities_raw[indices]; task=tasks[indices]
        target=(raw-utility_mean[task,None])/utility_scale[task,None]; prediction=model(x)
        regression=F.huber_loss(prediction,target,delta=1.0)
        target_difference=raw[:,:,None]-raw[:,None,:]; prediction_difference=prediction[:,:,None]-prediction[:,None,:]
        comparable=(target_difference.abs()>0.005)&upper[None,:,:]
        ranking=F.softplus(-torch.sign(target_difference[comparable])*prediction_difference[comparable]).mean() if comparable.any() else prediction.sum()*0.0
        target_distribution=torch.softmax(target/0.25,dim=1)
        listwise=-(target_distribution*torch.log_softmax(prediction,dim=1)).sum(dim=1).mean()
        loss=regression+0.5*ranking+0.25*listwise
        optimizer.zero_grad(set_to_none=True); loss.backward(); gradient=float(torch.nn.utils.clip_grad_norm_(model.parameters(),1.0).item()); optimizer.step()
        if step==1 or step%100==0 or step==steps: trace.append({"step":step,"loss":float(loss.detach().cpu()),"regression":float(regression.detach().cpu()),"ranking":float(ranking.detach().cpu()),"listwise":float(listwise.detach().cpu()),"gradient_norm_before_clip":gradient})
    model.eval(); resource={"seed":seed,"optimizer_steps":steps,"batch_states":64,"candidate_examples_consumed":steps*64*8,"wall_time_seconds":perf_counter()-started,"trainable_parameter_count":sum(p.numel() for p in model.parameters() if p.requires_grad),"device":str(device)}
    return model,trace,resource
