# Round 292: counterfactual wrench-action reasoning

## Result

**PASS — 10/10 sealed gates. One-step action reasoning accepted as proposal-only
simulation.**

The reasoner projects current tracked contact geometry, independently simulates
each admissible wrench through certified temporal physics, and ranks predicted
outcomes by target error, action effort, and contact impulse.

## Evidence

- For a positive-x velocity target, ranking is `plus, zero, minus` with scores
  `0.6721, 1.0300, 1.4745`.
- All three candidates produce distinct certified predictions.
- Candidate input order does not affect ranking.
- Replay score error: zero.
- World-frame score error: `3.33e-16`.
- The live sensor-driven world remains unchanged after every counterfactual.
- Over-force, over-torque, and invalid numeric actions are explicitly rejected.
- A forced physical-solver refusal rejects every candidate with no prediction.
- Scores expose target, effort, and contact-impulse components.

## Authority boundary

The recommendation is marked `proposal_only`. It does not issue actuator
commands, select a hardware controller, bypass an interlock, or grant execution.
Multi-step planning, robust control, learned policies, and stability guarantees
remain open.
