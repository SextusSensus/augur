# Round 675 Protected Evaluation Result

Status: sealed negative result  
Overall research-to-product completion: **97.34% (unchanged)**  
Protected result ID: `a0624924aa26b1f239ec9f04384fa4666a35e3ab57c4069b397b883df47321da`  
Independent verification evidence: `e895a33f93cd1503d3f72b8128ae65fa3ab2c74213374aeb0c4e2ef6365ec958`

## Scientific verdict

Round 675 is **rejected** under its preregistered conjunctive rule. The one-use run
opened exactly 45 protected episodes in the frozen order—within-domain, committed-tail
stress, then decision—and passed 11 of 12 acceptance gates. Independent recomputation
passes 18/18 checks and reproduces every statistic, gate, receipt, role key, artifact
identity, and claim boundary.

The sole failure is matched-action mean true advantage:

- required: strictly greater than `0`;
- observed: `-0.004464025577134328`.

Action identification is not wholly random: it selects 61 of 374 true actions
(`0.16310` accuracy), and the 95% Wilson lower bound is `0.12912`, narrowly above the
frozen `0.125` chance rate. However, losing trials have sufficient negative margin to
make the mean advantage negative. The system therefore does not earn the stronger
claim that its learned one-step score consistently ranks the causally matched action
ahead of alternatives.

## Gates that passed

- all protected outputs are finite;
- episode-block conformal coverage is `0.86667`;
- primary one-step error is `0.85463` of persistence;
- primary one-step error is `0.88525` of the state-only ablation;
- primary one-step error is `0.88119` of the permuted-action ablation;
- primary horizon-8 error is `0.95924` of the one-step-only ablation;
- primary physics composite is `0.85190` of the no-physics ablation;
- shared/specialist horizon-8 ratios are `0.96345`, `0.94294`, and `0.94106`;
- calibrated interval coverage is `0.90215`;
- committed-tail stress/within median ratio is `1.01078`;
- action-identification Wilson lower bound is above chance.

These results support narrow evidence that the model learned useful same-simulator
structured dynamics and calibrated uncertainty. They do **not** satisfy the full
preregistered action-causal reasoning claim because the decision margin gate failed.

## Integrity boundary

- The protected authorization receipt was consumed before the first HDF5 group open.
- All 45 exact role keys and their native arrays are committed.
- Thresholds were not refit.
- Models and checkpoints were not selected or changed.
- Retry is forbidden and did not occur.
- The rejected result must not be repackaged as an accepted capability result.

No unseen-task, unseen-body, real-hardware, ground-truth-contact, online decision,
independent-safety, deployment, or physical-execution claim is authorized.

## Required next scientific path

Any successor must be a new preregistered experiment with fresh protected roles. It
may use this failure only to choose a new development hypothesis. It must not tune on
or reopen the Round 675 protected roles.

The evidence points to an action-causal discrimination deficit rather than a general
dynamics, calibration, or rollout failure. The next candidate should therefore test:

1. a dynamics objective augmented with an explicit matched-action ranking term;
2. hard negative actions sampled within task and conditioned on comparable current
   states, preventing trivial time/state discrimination;
3. an action-sensitivity or local action-Jacobian regularizer that remains bounded by
   observed transition evidence;
4. unchanged probabilistic, physics, rollout, ablation, specialist, calibration, and
   stress gates so the fix cannot trade away the eleven capabilities that passed;
5. fresh decision episodes and a zero-retry atomic verdict.

Even a successful successor would prove only the bounded simulator claim. Product
completion separately requires authentic simulator-to-hardware trials, independent
physical-safety validation, stronger perception integration, deployment approval, and
physical execution authority.
