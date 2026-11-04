# Round 676 Action-Causal Discrimination Plan

Status: development substrate verified; training unauthorized  
Entry product completion: **97.34%**  
Product percentage awarded so far: **0.00**

## Why this round exists

Round 675 passed eleven dynamics, rollout, physics, uncertainty, stress, ablation, and
specialist gates but failed matched-action mean advantage. This suggests the model can
predict average state change while still assigning poorly ordered scores to alternative
actions. Its training objective penalized next-state error for the observed action but
never explicitly asked: “Among plausible actions at this same state, which one caused
the observed transition?”

Round 676 tests that single hypothesis. It is not a retry: every Round 675 role is
excluded, its protected values cannot be used for fitting, and all new protected roles
remain unopened.

## Mathematical objective

For a development transition with current structured state (s_i), observed action
(a_i), and normalized observed delta (y_i), construct eight actions
({a_{i0},\ldots,a_{i7}}), where (a_{i0}=a_i). For each candidate, the unchanged
graph dynamics model predicts a normalized delta

\[
\mu_{ik}=f_\theta(s_i,a_{ik}).
\]

Its matched-transition score is

\[
d_{ik}=\frac{1}{M}\sum_{m=1}^{M}
\left(\mu_{ikm}-y_{im}\right)^2,
\]

over the (M) valid state components. Lower is better. Candidate probabilities are

\[
p_{ik}=\frac{\exp(-d_{ik}/\tau)}
{\sum_{j=0}^{7}\exp(-d_{ij}/\tau)},
\qquad \tau=0.1,
\]

and the causal ranking loss is

\[
\mathcal L_{rank}=-\log p_{i0}.
\]

The proposed training objective is

\[
\mathcal L_{676}=\mathcal L_{675}+0.1\,\mathcal L_{rank},
\]

where (mathcal L_{675}) retains probabilistic residual prediction, quaternion
geometry, object kinematics, static anchors, continuation, and the weak interaction
proxy. The architecture is unchanged; the experiment isolates the effect of direct
action-causal supervision.

## Hard-negative construction

Negatives are selected using development-train inputs only:

1. same task as the true transition;
2. different episode;
3. normalized action distance at least the task's exact median positive pairwise
   action distance;
4. smallest current-state distance, using normalized valid components and
   sign-invariant quaternion distance;
5. deterministic SHA-256 tie breaking.

This produces 11,790 verified candidate sets. The minimum eligible negative pool per
transition is 566 for pick, 452 for push, and 1,047 for insertion. Candidate actions
and candidate next states are not duplicated into the artifact; it contains only
committed train-transition indices.

## Evidence state

- Pre-role preregistration: 19/19 after preserving one manifest-count failure;
  evidence `7511d08cd31bc26d37363d7c9f7ed429d7012eb0bb4e70e255d8ba8eef836900`.
- Fresh role commitment: 240 episodes, zero Round 675 overlap; commitment
  `0a19a1d6504c8c481c3de7816cc3b928a4abd149c96c7cbe54e7ac0753c07d1f`.
- Role verification: 16/16; evidence
  `261b2b2674d3952dfb763fcc06958df06d1f1a0a35c893becc67f0677c64644e`.
- Native train-only audit: 120 groups and 375/375 checks, zero forbidden opens;
  evidence `668b809599fddb519725501c211c8e44c11bb488b0b593f5c31d56cef3f0bf86`.
- Tensorization: 120 episodes, 11,790 transitions, 50/50 verification; evidence
  `7afb15b72209981ec1ca4a5102dba59408464a7e5581e4e40b24f0b2b13190c6`.
- Normalization: 15/15 independent verification; evidence
  `af0691e458943fb35d23964f9d91370052609fc383e0f6d4c280e3166ffbbebd`.
- Action candidates: 17/17 independent verification; evidence
  `3491847b5eb0d8feefc6033caf37a16906c80c0ae3d4ce940fbc9d825e59211a`.

## Risks and falsification

Actions from other episodes are counterfactual inputs, not proof that those actions
were physically executed at the true state. State-nearest filtering reduces this
mismatch but cannot eliminate it. Ranking supervision might also improve action scores
by degrading absolute dynamics accuracy. Therefore every Round 675-equivalent gate is
retained, and a new no-ranking baseline must show that any causal-margin gain comes
from the ranking objective.

Training remains unauthorized until the loss implementation, batch construction,
gradient behavior, deterministic replay, campaign budget, terminal checkpoints, and
zero-protected-access rules pass independent preflight.

Even acceptance would remain a same-simulator, same-body, three-task result and would
not increase product completion automatically. Hardware, real perception integration,
independent safety, deployment, and physical execution require separate evidence.
