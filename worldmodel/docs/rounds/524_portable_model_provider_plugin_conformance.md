# Round 524: portable model-provider plug-in conformance

## Result

**PASS.** ABI v188 turns the ABI v187 pure callback into a versioned, company-
implementable provider function table with caller-owned state and I/O. Robot and
virtual plug-ins reproduce the sealed two-step transcript before and after reset. All
focused gates pass and the complete native suite passes **191/191**.

## Plug-in contract

The table contains exactly five operations:

1. `inspect` reports immutable capabilities and dimensions;
2. `create` initializes caller-owned state bytes;
3. `reset` restores deterministic initial state;
4. `infer` consumes caller-owned immutable input and fills caller-owned output; and
5. `destroy` performs the only successful lifecycle destruction.

There is no plug-in-allocated object, user context, retained I/O pointer, OS library
handle, network handle, device handle, controller handle, or actuator handle.

## Controls

- Robot and virtual targets each pass 2/2 steps on both initial and reset replay.
- Output bytes and caller-owned state evolution are identical after reset.
- Exactly one destroy succeeds; infer-after-destroy and double-destroy return the
  exact invalid-lifecycle error without output mutation.
- Inspection, create, reset, infer error, wrong shape, NaN, output nondeterminism,
  state nondeterminism, input mutation, output-canary overwrite, and destroy failure
  controls all complete nonconformant.
- Invalid ABI v187 predecessor sessions never create the plug-in.
- Plug-in unavailability and result-capacity insufficiency remain distinct abstentions.
- Artifact, content, forbidden declaration, table, reserved-field, and alias changes
  reject atomically.

## Verification

- focused report: `data/round-524-portable-model-provider-plugin-conformance.json`;
- focused harness: `experiments/524_portable_model_provider_plugin_conformance_harness.py`;
- complete native suite: 191/191 passed;
- installed CMake SDK: external C consumer configured, compiled, linked, and ran;
- source/installed ABI v188 header SHA-256:
  `C3998ABC6831E00187E1071AA344FD33F2405912BAAC8485C7EA93573A277097`.

## Claim boundary

Passing proves finite, in-process, offline plug-in ABI conformance. It does not load a
production model or OS shared library, prove absence of malicious undefined behavior,
establish process isolation, validate trained quality or physical semantics, meet
real-time deadlines, establish safety, or authorize deployment or execution.
