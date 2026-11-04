# Round 69 Recursive Authority Audit Plan

Date preregistered: 2026-08-09  
Status: **preregistered before recursive-node prediction**

## Question

Does the accepted Round 66 one-step outcome system have both the input support
and output-state completeness required to roll recursively through the accepted
Round 68 planning benchmark?

## Required recursive contract

Each next planning node requires robot position `[x,y]`, object position `[x,y]`,
and object velocity `[x,y]`, followed by the next action and duration. Analytic
kinematics may provide robot position. A learned prediction must authorize
object position x/y and velocity x/y, contact, and impulse. Missing required
state is a hard refusal, not a value filled with oracle history or zeros.

## Frozen source support

Build an axis-aligned support envelope from only the 35 Round 63 calibration
inputs used to train Round 65. For every nonconstant feature, extend source
minimum and maximum by 25% of its source range. Constant features receive an
absolute tolerance of `1e-9`. The exact nine-feature order remains frozen.

A branch is eligible only when:

- its complete nine-field input is inside this envelope;
- geometry does not begin overlapped under the Round 66 contract;
- the checkpoint and invariant identities match.

Unsupported branches return an explicit reason and no physical prediction.

## Frozen gates

1. exact Round 63/65/66/67/68 evidence and checkpoint identities, feature order,
   source rows, tree depths, geometry, and units;
2. support bounds derive from exactly 35 source inputs with no external/tree
   target, friction, role, context, goal, or utility reads;
3. all depth-0 calibration branches are supported; report calibration/unseen
   coverage independently at depths 0, 1, and 2;
4. supported calibration/unseen predictions at every reported depth have
   displacement RMSE <=`0.04/0.05 m`, impulse RMSE <=`0.15/0.18 N*s`, contact
   balanced accuracy >=`0.75/0.65`, and finite bounded values;
5. every unsupported or overlapping branch abstains before prediction with a
   stable reason; supported branches alone read the model;
6. recursive coverage is >=80% at calibration depths 1/2 and >=70% at unseen
   depths 1/2;
7. required recursive outputs are complete: object position x/y and velocity
   x/y plus contact and impulse are authorized;
8. no oracle state/outcome is substituted into a predicted child and no partial
   branch is scored as a complete plan;
9. wrong bounds/feature order/identity, nonfinite input, overlap, friction/goal/
   target injection, missing action, and unsupported prediction refuse;
10. support artifact, classifications, reasons, predictions, metrics, and
    refusals reproduce while all upstream artifacts remain unchanged.

## Claim boundary

Passing authorizes only construction of a learned recursive-planning audit. It
does not itself accept a planner, policy, hardware, safety, or deployment claim.

## Planned artifacts

- `src/recursive_authority.py`;
- `configs/round69_recursive_authority_audit.json`;
- `checkpoints/round-69-recursive-support-v0_1.json`;
- `experiments/69_recursive_authority_audit_harness.py`;
- `data/round-69-recursive-authority-audit.json`;
- `docs/rounds/69_recursive_authority_audit.md`.
