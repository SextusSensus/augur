# Round 535 preregistration: authenticated live provider inference

Status: preregistered before implementation  
Target ABI: v198

## Objective

Connect one complete ABI v197 canonical provider-state tensor to the exact
content-authenticated provider selected and retained by ABI v195, accept a previously
unknown finite provider result, and expose that result only as a canonical action
proposal. This is the first native deployment path that performs inference on live
physical state rather than replaying a sealed evaluation transcript.

## Protocol distinction

ABI v190 is deliberately an evaluation and recovery protocol. Its host reconstructs
two preregistered inputs and requires byte-sealed expected actions and recurrent
memory. Those expectations are evidence for reproducibility, but they make v190
unsuitable for novel observations: a live result cannot be known before inference.

ABI v198 must therefore use a distinct live exchange. It sends the byte-exact ABI
v197 `wm_offline_inference_provider_input`, receives one provider output plus a state
digest, and validates structure, dimensions, finiteness, canaries, identity, sequence,
and lifecycle without comparing the semantic values with an expected answer. ABI v190
and all recovery tests remain unchanged.

## Required gates

1. Export a fixed-capacity C17 ABI v198 with strict size/version/reserved-field checks.
2. Require a complete, identity-bound ABI v197 materialization; incomplete or
   abstained state cannot reach a provider.
3. Bind trust certificate, activation manifest, process request, selected provider
   bundle, tensor schema, session identity, request identity, and a positive monotonic
   request sequence.
4. Execute the exact worker object already retained by ABI v195; reopening a pathname
   after authentication is forbidden.
5. Preserve Windows locked-file execution and Linux sealed-descriptor `fexecve`
   execution with equivalent public semantics.
6. Perform exactly one live inference exchange with a previously unknown result and
   verify framing, payload digest, request echo, canaries, and state digest.
7. Validate action and recurrent-memory dimensions against the authenticated plugin
   descriptor, require every used scalar to be finite, and require unused capacity to
   remain canonical zero.
8. Bind each returned action coordinate to an explicit canonical-action schema. The
   schema describes coordinates and units; it does not translate them into hardware
   commands.
9. Shut down, reap, account for resources, and release the retained activation lock
   exactly once on success; abort and clean up exactly once on every failure path.
10. Reject replayed sequence/request identities, trust or worker substitution,
    tensor/schema substitution, corrupt messages, malformed values, timeout, crash,
    output aliases, and insufficient capacities without publishing partial output.
11. Exercise both robot and virtual target classes.
12. Preserve all ABI v190 evaluation and ABI v191/v192 recovery suites unchanged.
13. Keep controller, hardware, execution, safety, deployment, provider-quality, and
    physical-correctness authority fields false.
14. Pass focused harnesses, complete Windows and Linux suites, independent installed
    SDK consumers, and byte-identical installed headers.

## Output semantics

The result is a proposal in declared canonical action coordinates. It is not a motor
command. A body adapter may later map coordinates to position, velocity, torque,
gripper, or virtual controls, and a downstream safety/controller boundary must decide
whether anything executes.

## Claim boundary

Passing Round 535 will prove that a novel canonical physical-state tensor reached the
exact authenticated contained provider and that a structurally valid proposal came
back under bounded lifecycle handling. It will not prove trained quality, environment
understanding, causal correctness, prediction accuracy, controller stability,
real-time behavior, robot safety, deployment readiness, or execution authority.
