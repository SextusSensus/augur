# Round 579 training-backend plug-in conformance: progress

Status: sealed

## Result

Companies can now bind a content-addressed trainer implementation to an exact compiled
job without modifying the job compiler, worker protocol, scientific recipe, or core
world model. The backend declares capabilities in an immutable manifest and proves the
same declaration through a bounded process-isolated handshake.

## Verified behavior

- Manifest binds backend/version/provider, transport/protocol, executable SHA-256,
  recipes, compute profiles, phases, checkpoint format, resume and metric semantics,
  resource limits, and authority.
- Executable bytes are rehashed immediately before launching
  `[python, -I, backend, --describe]`; no shell is used.
- Exactly one stdout JSON line, empty stderr, zero exit, and timeout compliance are
  required.
- Handshake identity and every capability must exactly match the manifest.
- Both `learned-physical-transition@1.0.0` and
  `hybrid-analytic-residual@1.0.0` bind successfully through the same package.
- Equivalent relocated inputs produce identical binding IDs and scientific artifacts.
- Four atomic binding artifacts record resolved binding, conformance, status, and
  content hashes.
- The reference process explicitly refuses any operation other than `--describe`.

## Verification

- Learned binding ID: `25ad51f262137d30`.
- Hybrid binding ID: `11c0499d7ed21763`.
- Relocation determinism: passed.
- Adversarial controls: **12/12 passed**.
- Round 577 compiler and Round 578 worker regressions remain passing.
- Describe calls: 4; training calls: **0**.
- Learned binding tree SHA-256:
  `f70f82bc7f007d419550c6204b8198c75b43e0a9be733fdf63dda43d0dad59fe`.
- Hybrid binding tree SHA-256:
  `2bc08bc57429ca843867a22438d486f1b5f107446aff440b2e4cb3fca8855051`.

## Progress effect

- No-code training/data pipeline: 43% -> 50% (+0.21 weighted points).
- Product packaging/onboarding: 35% -> 40% (+0.10).
- Overall: 53.05% -> **53.36%** (+0.31; public shorthand **53%**).

Actual model training and learned validation remain at 2%. The next boundary is an
execution-capable backend adapter that performs a real fit phase on user compute and
publishes a semantically validated checkpoint through Round 578.

## Claim boundary

This proves discovery, conformance, and immutable binding—not framework execution,
optimizer recovery, useful weights, remote security, scheduler reliability, learned
performance, simulation eligibility, or deployment readiness.

Machine-readable evidence is in
`data/round-579-training-backend-plugin-conformance.json`.
