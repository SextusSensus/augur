# Round 522: embodiment-adapter conformance

## Result

**PASS.** ABI v186 binds an ABI v185 registered model candidate to an immutable
company-supplied embodiment adapter. Robot and virtual-experience targets satisfy the
same canonical state/action contract through distinct target mappings. All focused
gates pass and the complete native suite passes **189/189**.

## Conformance equations

For each declared canonical state channel and target action channel, respectively,

\[
x_i^{\mathrm{canonical}} =
x_{\pi_s(i)}^{\mathrm{source}}\,\alpha_i\,\sigma_i,
\qquad
u_{\pi_a(i)}^{\mathrm{target}} =
u_i^{\mathrm{canonical}}\,\beta_i\,\tau_i,
\]

where the axis maps are permutations, scales are finite and positive, and signs are
exactly \(\{-1,+1\}\). Every preregistered finite probe must match within
\(10^{-12}\), remain finite, and respect target bounds.

## Controls

- Robot and virtual adapters each pass 3/3 probes while preserving distinct target,
  embodiment, kinematic, source-schema, and target-schema identities.
- Scale, handedness, axis, sign, action-mode, dimension, timing, nonfinite, and bound
  perturbations independently produce complete nonconformant results.
- A blocked ABI v185 candidate completes as nonconformant rather than abstaining.
- Adapter unavailability and insufficient result capacity remain distinct abstentions.
- Identity, content, mixed-run, mutable, duplicate-probe, result, reserved-field, and
  output-alias substitutions are rejected without partial output.

## Verification

- focused report: `data/round-522-embodiment-adapter-conformance.json`;
- focused harness: `experiments/522_embodiment_adapter_conformance_harness.py`;
- complete native suite: 189/189 passed;
- installed CMake SDK: external C consumer configured, compiled, linked, and ran;
- source/installed ABI v186 header SHA-256:
  `8E3B8D6BCC09230781E4A0A69C0379D2CC14BAB73540033D78283FCE82F8FE05`.

## Claim boundary

Passing proves finite conformance to declared mappings and fixtures. It does not prove
perception truth, physical semantic correctness, dynamics generalization, real-time
behavior, safety, runtime loading, controller suitability, hardware approval, or
execution authority. The model remains proposal-only.
