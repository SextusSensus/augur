# Round 204: Dual-Control Root Rotation and Recovery

Result: **PASS**, 10/10 preregistered gates.

The accepted normal transition advances epoch 1 to 2, binds the exact canonical
hash of epoch 1, activates no earlier than its declared time, and requires the
old root plus two distinct members of a pinned three-controller recovery set.
Emergency recovery succeeds only with all three controllers and no old-root
signature. The new root resolves all four Round 203-style role certificates.

Rollback, epoch skip, wrong predecessor, premature activation, unchanged root,
one or unknown controller, missing old-root approval, forged approval, and
non-unanimous emergency recovery all fail. Runtime and hardware authority remain
false.

This is deterministic fixture evidence. The quorum equation constrains accepted
signatures but does not prove controller independence, secure custody, trusted
time, incident correctness, physical truth, or deployment safety.
