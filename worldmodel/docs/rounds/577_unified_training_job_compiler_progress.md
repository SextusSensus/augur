# Round 577 unified training-job compiler: progress

Status: sealed

## Result

One declarative entry point now compiles checksum-bound user data and embodiment
metadata into immutable training jobs for two platform-owned model families:

- `learned-physical-transition@1.0.0`;
- `hybrid-analytic-residual@1.0.0`.

The compiler performs no fitting. It converts user intent into the exact reproducible
contract a future worker will execute, while keeping test data outside fit, selection,
and calibration roles.

## Verified behavior

- Reads and hashes actual JSONL transition data rather than trusting counts alone.
- Validates unique row IDs, exact fields, finite state/action/next-state vectors,
  contact labels, and nonempty train/validation/calibration/test roles.
- Validates SI units, world frame, control timing, state/action dimensions, Cartesian
  velocity semantics, embodiment limits, recipe compatibility, and compute capacity.
- Emits six atomic artifacts: resolved job, data-role report, compatibility report,
  resource estimate, status, and hash manifest.
- Relocated equivalent projects produce identical job IDs and scientific artifacts.
- Learned and hybrid recipe selections produce distinct job identities.
- Status is explicitly planned/validated but not trained, evaluated,
  simulation-eligible, hardware-approved, or execution-authorized.
- Eleven independent invalid-input controls fail before creating a package.

## Verification

- Public compiler commands produce job IDs `aef316775e1382cb` and
  `aab9ce524b6eae3c` for the checked-in learned and hybrid examples.
- Hermetic relocation/refusal harness: **passed** with zero training calls.
- Python bytecode compilation and every JSON artifact parse successfully.
- Learned example package tree SHA-256:
  `cc580cdf34081af5a66d12e207e494bd96cc6f5e3a94cd71fc61360414cecebb`.
- Hybrid example package tree SHA-256:
  `dd6634b647efd02bec029a8c8266055d2fb9d0514562fc1629a440bfdc6b2873`.

## Progress effect

- No-code training/data pipeline: 20% -> 35% (+0.45 weighted points).
- Product packaging/onboarding: 25% -> 30% (+0.10).
- Overall: 52.16% -> **52.71%** (+0.55; public shorthand **53%**).

No actual-training or learned-validation percentage changes. The 60% milestone remains
open until a worker executes both jobs, evaluates held-out and causal gates, exports
portable provider packages, and demonstrates deployment through the unified runtime.

## Claim boundary

This is no-code job planning for one supported structured schema and two recipes. It
does not train weights, prove performance, provide a GUI, establish independent-user
usability, authorize simulation, approve hardware, or establish deployment readiness.

Machine-readable evidence is in
`data/round-577-unified-training-job-compiler.json`.
