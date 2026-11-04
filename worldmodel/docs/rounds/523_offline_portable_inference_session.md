# Round 523: offline portable inference session

## Result

**PASS.** ABI v187 composes the exact ABI v185 registered model candidate and ABI
v186 conformant embodiment adapter into a deterministic, bounded, offline
state-to-action session. Robot and virtual targets each pass two steps with explicit
memory carry. All focused gates pass and the complete native suite passes **190/190**.

## Session map

For step \(k\), ABI v187 evaluates

\[
x_k^{c}=T_s(x_k^{company}),\qquad
(u_k^{c},m_{k+1})=f_\theta(x_k^{c},m_k),\qquad
u_k^{company}=T_a(u_k^{c}).
\]

The provider is invoked twice with identical immutable input values. Both complete
outputs must agree within \(10^{-12}\), match the presealed transcript, remain finite,
have exact dimensions, and map inside the declared target bounds. The actual
\(m_{k+1}\) becomes the next step's memory input.

## Controls

- Robot and virtual targets each pass 2/2 steps under the same canonical tensor
  contract and distinct adapter identities.
- NaN, wrong output shape, out-of-bounds output, nondeterminism, and provider-error
  callbacks all complete as invalid sessions.
- Changed source state, carried memory, expected model output, or target class is
  detected.
- Blocked registration and nonconformant adapters do not invoke the provider.
- Provider unavailability and insufficient result capacity are distinct abstentions.
- Artifact, content, mixed-run, result, reserved-field, and output-alias substitutions
  reject atomically.
- The ABI contains no user context, network, device, actuator, controller, or hardware
  handle.

## Verification

- focused report: `data/round-523-offline-portable-inference-session.json`;
- focused harness: `experiments/523_offline_portable_inference_session_harness.py`;
- complete native suite: 190/190 passed;
- installed CMake SDK: external C consumer configured, compiled, linked, and ran;
- source/installed ABI v187 header SHA-256:
  `22975603EBD80BE8AC7D6F0FBF49FAEFB1DFF717955AE85BFC10B542B41FF412`.

## Claim boundary

Passing proves deterministic offline composition for the finite sealed transcript. It
does not prove the reference provider is trained, intelligent, causally sufficient,
physically correct, real-time, safe, or deployable. It grants no network, device,
actuator, controller, runtime, hardware, policy, safety, or execution authority.
