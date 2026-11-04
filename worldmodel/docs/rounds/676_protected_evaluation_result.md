# Round 676 Protected Evaluation Result

Status: sealed accepted simulator result  
Overall research-to-product completion: **97.34% (unchanged)**  
Protected result ID: `bc5448f850b885444e903caa770503d6952fa85b63f9739a751f2a3d0cff0340`  
Independent verification evidence: `002c362666a9425dad343176e135e5610a0f4deda781f050bc3422ea8b72b0d8`

## Scientific verdict

Round 676 is **accepted** under its preregistered conjunctive rule. The one-use run
opened exactly 90 protected episodes in the frozen order—within-domain, committed-tail
stress, then decision—and passed all 12 acceptance gates. Independent recomputation
passed 20/20 checks and reproduced every statistic, attribution diagnostic, gate,
receipt, role key, artifact identity, and claim boundary.

The result directly repairs Round 675's failed action-causal discrimination gate:

- matched-action accuracy: `501 / 740 = 0.67703`;
- 95% Wilson lower bound: `0.64250`, versus frozen chance `0.125`;
- mean true-action score advantage: `0.069334`, required strictly positive.

The no-ranking control reached only `0.22297` action accuracy and had negative mean
advantage `-0.008472`. The ranked ensemble improved accuracy by `0.45405`, improved
mean advantage by `0.077806`, and reduced one-step error to `0.88189` of the
no-ranking control. These comparisons are attribution diagnostics, not post-hoc gates.

## Twelve gates passed

- all protected outputs are finite;
- episode-block conformal coverage is `0.95833`;
- primary one-step error is `0.84412` of persistence;
- primary one-step error is `0.86075` of the state-only ablation;
- primary one-step error is `0.86919` of the permuted-action ablation;
- primary horizon-8 error is `0.95737` of the one-step-only ablation;
- primary physics composite is `0.71212` of the no-physics ablation;
- shared/specialist horizon-8 ratios are `1.04604`, `1.07706`, and `0.77003`;
- calibrated interval coverage is `0.90114`;
- committed-tail stress/within median ratio is `1.01706`;
- matched-action Wilson lower bound is strictly above chance;
- matched-action mean true advantage is strictly positive.

## Valid claim

The evidence supports the bounded statement that ranked, learned, action-conditioned
structured dynamics generalize to fresh episodes from the same ManiSkill revision,
Panda robot, controller, and PickCube, PushCube, and PegInsertionSide tasks through
horizon 8, with calibrated uncertainty and matched-action identification.

It does not demonstrate unseen-task or unseen-embodiment generalization, raw-sensor
perception, ground-truth contact understanding, online goal-directed decision
competence, real-hardware competence, independent physical safety, deployment
approval, or physical execution authority.

## Product consequence

Overall completion remains **97.34%**. Round 676 repairs the rejected scientific claim
inside an already-counted simulator scope; it does not automatically close a new
weighted product requirement. The remaining 2.66 points still require:

- perception integration: 0.90;
- authentic simulator/hardware integration: 0.70;
- independent physical safety: 0.60;
- counterfactual abstraction beyond fixed bounded branches: 0.16;
- broader measured physics: 0.12;
- continuous supervised policy feedback: 0.08;
- publication synthesis: 0.05;
- maintained real embodiment adapters: 0.05.

The next path should therefore move from repeated simulator training to a concrete
perception integration target and an authentic HIL/robot target with independent
safety ownership. Hardware execution remains forbidden until its separate safety and
authorization gates pass.
