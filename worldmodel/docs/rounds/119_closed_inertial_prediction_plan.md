# Round 119 Plan: Closed Inertial Prediction

Date preregistered: 2026-08-09  
Status: checkpoint, recursion, population, and gates frozen; no rollout evaluated

Round 119 freezes the accepted Round 118 checkpoint and performs no training,
fitting, calibration, selection, controller ranking, or simulator action choice.
It regenerates the exact balanced trajectories solely to obtain terminal truth.

For every ten-action program, closed prediction starts from the true initial
state and applies chunks 0–4, 4–8, and 8–10. At each boundary it updates:

- cumulative predicted object displacement;
- predicted object velocity;
- cumulative nonnegative predicted impulse;
- robot position by exact commanded kinematics;
- robot-object relative geometry from predicted object and robot motion;
- normalized progress and valid chunk length.

The next chunk receives only the prior predicted state, candidate actions, and
the fixed mechanism latent. Goals, costs, rewards, rankings, simulator outcomes,
and terminal truth remain absent from inference.

Closed cumulative physical error and analytic ranking must pass independently at
depths 4, 8, and 10 on source, held-out velocity, held-out friction, and joint
held-out partitions. Depth 4 must be exactly identical to direct checkpoint
prediction. Passing accepts bounded closed prediction only; controller execution,
hardware safety, and deployment remain outside scope.
