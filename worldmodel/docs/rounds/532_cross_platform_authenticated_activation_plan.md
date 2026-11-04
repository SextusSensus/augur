# Round 532 preregistration: cross-platform authenticated activation parity

## Objective

Lift ABI v195's authenticated exact-bundle activation contract into an explicit
platform backend and prove equivalent fail-closed behavior on Windows and Linux, the
two primary deployment families for robotics companies, without weakening any
selection, containment, recovery, or authority boundary.

## Preregistered gates

1. preserve one public semantic activation contract across platform backends;
2. keep the Windows retained-handle implementation and add Linux descriptor-based
   exact-file observation using canonical, no-symlink, close-on-exec semantics;
3. derive the executable only from the authenticated process launch declaration;
4. bind device/inode or Windows volume/file index, length, SHA-256, and content ID;
5. reject symlink, rename, replacement, alias, digest, provider, task, receipt,
   process-request, and cross-session substitution on each supported platform;
6. make descriptor inheritance explicit and minimal;
7. retain bounded worker containment, deadline, termination, reaping, protocol,
   checkpoint, publication, replay, and recovery-epoch requirements;
8. run the same robot and virtual transcripts through both platform backends where a
   native runner is available;
9. emit backend-independent normalized receipts and backend-specific observations;
10. preserve unchanged output on invalid input, strict capacities, alias rejection,
    and all eight abstention classes;
11. compile strict installed C consumers and verify installed/source header identity;
12. retain all network, device, actuator, controller, hardware, safety, deployment,
    real-time, and physical-action execution prohibitions.

## Claim boundary

Passing will prove bounded parity for tested local Windows and Linux fixtures. It will
not prove every kernel/filesystem configuration, universal TOCTOU elimination,
malicious-code safety, provider quality, physical correctness, production
availability, hard real-time behavior, deployment approval, safety, or execution
authority.
