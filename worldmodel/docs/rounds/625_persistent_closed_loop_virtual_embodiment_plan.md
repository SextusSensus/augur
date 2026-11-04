# Round 625 plan: persistent closed-loop virtual embodiment

Status: active; preregistered before implementation  
Reasoning subject: ABI v269  
Safety boundary: sealed Round 624 gateway  
Virtual plant: stateful PyBullet DIRECT process

## Objective

Demonstrate one persistent nonvisual embodiment episode in which the measured state
from every virtual plant step becomes the next reasoning input. At each cycle the
system will evaluate a frozen finite action set through arbitrary-state ABI v269
rollouts, select a unique goal-conditioned action from predicted physical outcomes,
submit only that proposal to the independent Round 624 gateway, execute an accepted
virtual command in a separately running stateful PyBullet plant, validate the
acknowledgement and measured outcome, and continue from that measured state.

## Frozen construction

The first embodiment is a floating base plus one prismatic joint with explicit SI
units and right-handed z-up world coordinates. The task is bounded joint-position
regulation while preserving base/joint/work/energy/uncertainty envelopes. Candidate
joint efforts are `[-1, 0, +1] N`; each candidate is evaluated from the same current
state and fixed step duration. Selection minimizes a frozen terminal goal error plus
effort and base-motion penalties, with deterministic stable-ID tie handling and
explicit abstention if all candidates are unresolved or the minimum is not unique.

The native runner and PyBullet plant must accept the same arbitrary finite state and
action rather than choosing from fixed scenario names. The plant is stateful across
cycles and exposes reset only as a separate session transaction. The gateway remains
the sole virtual-dispatch authority; the planner, ABI result, adapter, and plant must
all continue to report physical execution authority false.

## Gates

1. A frozen episode/state/action/goal protocol declares identities, frames, units,
   sequence, timestamps, bounds, candidate ordering, cost equation, and lineage.
2. An arbitrary-state ABI v269 process evaluates every candidate from identical
   current state without mutation, partial output, execution authority, or hidden
   scenario-name selection.
3. A separately running stateful PyBullet process applies only the gateway-approved
   effort, returns an acknowledgement and measured state, and uses that exact state
   as the next cycle's sensor input for at least 20 consecutive cycles.
4. Goal error decreases from the preregistered initial state, the bounded episode
   reaches the declared terminal tolerance, and joint/base/envelope limits remain
   satisfied without hazardous dispatch.
5. Per-step native-versus-PyBullet prediction residuals are finite and reported for
   base velocity, joint position, and joint velocity; disagreement is preserved as
   measured evidence rather than silently overwritten or called exact parity.
6. Sensor, candidate, selection, gateway decision, acknowledgement, outcome, and next
   state form one complete hash-linked cycle. Measured state—not native prediction—
   is the authoritative next observation.
7. Plant/reasoner crash, timeout/hang, malformed/nonfinite/oversized output, stale or
   replayed state, missing acknowledgement/outcome, and lineage tampering produce
   exact hold plus the Round 624 latch with no partial state advance.
8. Candidate order, exact replay, time-origin shift, joint-axis/action sign change,
   and proper frame rotation preserve the decision or its declared equivariant form;
   half-step refinement reports the expected numerical convergence behavior.
9. A contact-bearing variant introduces a bounded unilateral terminal support and
   proves that contact changes the selected or measured future without bypassing the
   gateway's impulse, friction, work, energy, or uncertainty envelopes.
10. Installed native runner, stateful plant, episode controller, gateway artifacts,
    process isolation, strict warning-as-error build, predecessor Round 624 evidence,
    focused tests, and the complete registered regression suite pass.

## Claim boundary

This round can establish persistent state-feedback reasoning and action in one
bounded virtual mechanism. It cannot establish learned control, arbitrary robots,
global stability, sim-to-real transfer, real-time scheduling, ROS 2, HIL, real
sensors, real actuators, hardware emergency stops, safety certification, or physical
execution authority.
