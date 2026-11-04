# Round 526: out-of-process provider containment

## Result

**PASS on the tested Windows configuration.** ABI v190 launches a
content-addressed worker process, transports the exact two-step ABI v188 provider
transcript through fixed binary messages, verifies provider outputs and state
evolution, shuts the worker down, and reaps it. All focused gates pass and the
complete native suite passes **193/193**.

## Process and protocol contract

- The worker executable and all predecessor, protocol, launcher, OS, and resource
  policies are bound by exact identities, length, and SHA-256.
- The worker is created suspended with an empty environment and canonical working
  directory, assigned to a Job Object, then resumed.
- Handle inheritance is restricted to one input and one output pipe endpoint.
- Kill-on-close, one-active-process, 64 MiB process-memory, and UI restrictions are
  applied before execution.
- Eight versioned, sequenced, length-bounded, SHA-256-protected, canary-guarded
  messages carry hello, ready, two inference requests/results, shutdown, and bye.
- Eight receipts cover launch, ready, aggregate request/response, shutdown, exit,
  resource accounting, and close. No provider pointer enters host address space.

## Controls

- The normal worker reproduces both sealed action/memory outputs and distinct
  provider-state hashes, then exits and is reaped.
- Crash, hang, malformed version, replayed sequence, oversized payload, and corrupt
  canary workers fail closed; the host survives and reaps each.
- A 128 MiB committed allocation under the 64 MiB Job limit is denied and classified
  distinctly as resource exhaustion.
- Unavailable and capacity abstentions are distinct; digest/path controls do not
  launch; reserved and aliased requests reject atomically.
- Equivalent positive runs produce byte-identical event receipts.

## Verification

- report: `data/round-526-out-of-process-provider-containment.json`;
- harness: `experiments/526_out_of_process_provider_containment_harness.py`;
- complete native suite: 193/193 passed;
- installed external C consumer: configured, built, linked, and ran;
- ABI v190 source/installed header SHA-256:
  `20501EF48B405423B774BAB7D6771F094E844DFDC07364E1B949ECBC7C8D1FD4`.

## Claim boundary

Passing proves bounded process separation and failure containment for the tested
Windows Job Object configuration. Restricted-token and AppContainer claims remain
false. It proves no Linux parity, universal sandbox, production-model quality,
semantic physics, causality, hard real-time performance, robot safety, deployment,
controller authority, or permission to execute physical actions.
