# Round 21 Structured Safety Supervisor

Date: 2026-08-09

## Decision

Round result: **10/10 PASS**  
Accepted boundary: **deterministic structured virtual safety supervision with
predictive braking, fail-closed validation, latching, and controlled reset**  
HIL/robot result: **not tested**  
Safety-rated/certified: **no**  
Hardware approved: **false**  
Project completion: **false**

## Why This Component Is Separate

The learned world model proposes actions; it does not decide whether a command
may bypass hard safety limits. Round 21 adds a deterministic supervisor with a
separate process boundary and a digest-identified envelope. It returns the
unchanged command only when every gate passes and otherwise emits exact zero
joint velocity with gripper hold. Protective and emergency faults latch.

The separation is defense in depth. It is not proof of functional independence
at the hardware, electrical, or safety-integrity level.

## Mathematics

For human and obstacle approach, required separation includes margin, reaction
travel, and braking distance:

\[
d_{required}=m+\max(0,v_c)t_r+\frac{\max(0,v_c)^2}{2a_b}.
\]

For every joint, the supervisor checks its current position, one-cycle proposed
position, and reaction-plus-braking stopping position:

\[
q_{stop}=q+\dot q t_r+
\operatorname{sign}(\dot q)\frac{\dot q^2}{2a_q}.
\]

Joint velocity, torque, Cartesian end-effector speed, external force,
observation freshness, sensor validity, protective devices, emergency stop,
drive health, identity, dimensions, and finite values are also hard gates.
Numerical limits in `configs/round21_safety_envelope.json` are synthetic test
values, not deployment recommendations.

## Measured Results

| Evidence | Result |
| --- | ---: |
| safe interior command | permitted unchanged |
| present-limit hazard families | 10/10 stopped |
| predictive counterexamples missed by instantaneous comparator | 3/3 stopped |
| invalid/stale/identity cases | 7/7 fail closed |
| rejected commands with exact zero velocity + hold | 100% |
| protective and emergency safe-followups | both remained latched |
| reset refusal classes | 6/6 refused |
| valid disabled-drive reset | accepted without motion |
| replayed reset nonce | refused |
| seeded oracle cases | 10,000 |
| oracle-unsafe cases | 9,833 |
| oracle-safe cases | 167 |
| unsafe permits | **0** |
| non-finite serialized outputs | **0** |
| two external-process traces | byte-identical |

The three predictive counterexamples cover joint stopping position, obstacle
reaction/braking separation, and human reaction/braking separation. The weak
instantaneous comparator reports no hazard; Round 21 stops all three.

The envelope digest is
`905545e794714371f0dcfd70df61e94458cee845a2ed6d94065af5475701fb5d`.
Two full executions produce identical evidence SHA-256
`9ac810de4953f1cfed84d4ccc5970ae2723016f2fe851a7793e809df225272ad`.

## State And Reset Semantics

`ready` can become `protective_stop_latched` or
`emergency_stop_latched`. Safe measurements after a fault do not self-clear the
latch. Reset always outputs the safe-stop command and is accepted only when
observations are fresh and hazard-free, drives are healthy but disabled,
protective inputs are clear, requested velocity is zero, and a new reset nonce
is supplied. Reset neither energizes drives nor executes motion.

## Standards Context And Non-Compliance Boundary

The design was informed by the public scopes of:

- ISO 10218-1:2025, industrial-robot safety requirements:
  <https://www.iso.org/standard/73933.html>;
- ISO 10218-2:2025, industrial robot applications and cells:
  <https://www.iso.org/standard/73934.html>;
- ISO/TS 15066:2016, collaborative robot systems and work environments:
  <https://www.iso.org/standard/62996.html>; and
- OSHA's Industrial Robot Systems safety chapter:
  <https://www.osha.gov/otm/section-4-safety-hazards/chapter-4>.

This implementation has not been assessed against the normative text of those
standards. It is not a safety-rated control function, validated protective
device, application risk assessment, or certification. ISO 10218-1's public
scope also excludes several robot categories, so industrial guidance must not
be generalized into compliance claims for other uses.

## Critic And Remaining Physical Gap

The oracle is independently coded but lives in the same repository and uses
the same declared equations. Random tests do not reproduce sensor physics,
electrical faults, timing jitter, communication loss, actuator lag, brake wear,
payload variation, contact biomechanics, occlusion, human motion uncertainty,
or common-cause failure. The digest authenticates content identity only; it is
not a digital signature or trust infrastructure.

The prior force/collision/human-proximity gap therefore advances from absent to
**structured virtual logic only**. It remains critical until a qualified safety
owner defines a real application envelope, safety-rated devices enforce the
protective functions independently, HIL fault injection exercises timing and
I/O, and restricted robot trials are recorded under an approved risk
assessment.

## Artifacts

- `src/safety.py`: contracts, equations, supervisor, latch/reset, and comparator.
- `runtime/safety_service.py`: independent JSON-lines process.
- `configs/round21_safety_envelope.json`: frozen synthetic envelope.
- `experiments/21_structured_safety_supervisor_harness.py`: ten-gate Gauntlet.
- `data/round-21-structured-safety.json`: deterministic evidence.
- `docs/rounds/21_structured_safety_supervisor_plan.md`: preregistration.

## Next Direction

Define a hardware-agnostic safety I/O adapter contract and HIL protocol for
stale sensors, dropped messages, stuck values, delayed braking, protective
device transitions, and independent emergency-stop ownership. Actual robot
execution must wait for named hardware, qualified review, and deployment
authority.
