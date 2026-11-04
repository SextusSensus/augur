# Round 292 preregistration: counterfactual wrench-action reasoning

## Purpose

Rank candidate body-frame/world-frame wrench actions by predicting their
one-step physical consequences from the accepted sensor-driven world state.
This is model-based reasoning, not an execution interface.

## Method

Project currently observed contact tracks back into structured geometry with a
conservative gap bound. Add each candidate action wrench to declared environment
forces/torques, independently roll it through the certified temporal solver, and
score accepted predictions against explicit target positions and velocities plus
action and contact-impulse penalties.

Reject candidates that violate force/torque limits, contain invalid values, or
fail physical certification. Candidate input order must not affect ranking.
Every counterfactual starts from the identical prior state and may not mutate it.

## Authority

The result may name a recommended proposal and contain predicted simulation
states, but `execution_authorized` and `hardware_approved` remain false. No motor,
torque, velocity, gripper, or actuator command is issued.

## Falsifiers

Incorrect target preference in analytic fixtures, action-order or world-frame
dependence, prior-state mutation, unsafe candidate acceptance, hidden physical
abstention, nondeterministic ties, or any authority grant falsifies acceptance.
