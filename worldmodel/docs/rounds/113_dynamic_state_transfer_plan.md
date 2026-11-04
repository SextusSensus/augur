# Round 113 Plan: Explicit Dynamic-State Transfer

Date preregistered: 2026-08-09  
Status: protocol, parameters, partitions, and gates frozen; no rows generated

Round 113 tests whether the accepted Round 112 architecture transfers from
stationary to moving physical states. It changes the simulator boundary by
adding an explicit initial object velocity at body creation. The original
simulator is not modified. No task physics, settling, or proxy impulse occurs
between initialization and the candidate branch.

Source velocities are `(-0.08,0)`, `(0,0)`, and `(0.08,0)` m/s. The orthogonal
velocity `(0,0.06)` m/s is held out. These are crossed with all twelve canonical
geometries, eight friction mechanisms, and twelve action programs. Four
partitions are reported independently:

1. source friction and source velocity;
2. source friction and held-out velocity;
3. held-out friction and source velocity;
4. held-out friction and held-out velocity.

The Round 112 contact-time representation, ridge `100`, absolute weight `0.1`,
and gain `0.5` are frozen. The model is refit on partition 1 only. Whole-friction
folds measure source physical error, ranking, and complete full/no-state/no-
mechanism dependence. No parameter is selected from the three external
partitions.

Acceptance requires exact zero-substep initialization, exact prescribed velocity
and cross-mechanism state identity, source physical/ranking authority, state and
mechanism degradation of at least 10%, and physical/ranking authority in every
external partition. Goals, costs, rewards, and ranking remain forbidden runtime
inputs. Passing would establish only bounded planar dynamic-state transfer, not
closed-loop, hardware, safety, or deployment authority.
