# Round 531 preregistration: authenticated provider activation session

## Objective

Activate the exact provider bundle selected by ABI v194 inside the existing contained,
recoverable worker path without allowing catalog-to-file or selection-to-launch
substitution. Produce one end-to-end offline company-provider session receipt.

## Preregistered gates

1. bind ABI v194 trust certificate, selected provider tuple, bundle file, loader,
   containment, recovery, task, session, toolchain, clock, and platform identities;
2. re-hash the bundle from an already opened non-inheritable file handle and require
   exact equality with the authenticated selected bundle before process creation;
3. derive worker launch input only from the authenticated selected tuple—never from an
   untrusted path, environment search, fallback name, or later catalog lookup;
4. reject path swap, file replacement, wrong digest, wrong provider, wrong task,
   stale trust receipt, revoked catalog sequence, and cross-session reuse;
5. preserve restricted handle inheritance, Job limits, timeout, termination, reaping,
   authenticated protocol, checkpoint commit, replay, and recovery-epoch boundaries;
6. prove the launched worker reports the same provider, bundle, descriptor, adapter,
   recovery, task, and catalog identities selected upstream;
7. execute one complete robot-target and one complete virtual-target offline inference
   transcript through the same activation API;
8. distinguish trust, availability, capacity, containment, protocol, recovery,
   deadline, and provider-result failure classes;
9. permit no publication before authenticated provider commit and no duplicate
   publication after bounded recovery;
10. make valid repeated sessions receipt-deterministic apart from explicitly bound
    session and clock identities;
11. reject reserved fields, output aliasing, malformed capacities, and partial output;
12. compile and run a strict installed external C consumer;
13. retain all network, device, actuator, controller, hardware, safety, deployment,
    real-time, and physical-action execution prohibitions.

## Claim boundary

Passing will prove one bounded offline authenticated selection-to-worker activation
path for supplied robot and virtual fixtures. It will not prove universal TOCTOU
elimination, malicious-code safety, provider quality, physical correctness, production
availability, hard real-time behavior, deployment approval, safety, or execution
authority.
