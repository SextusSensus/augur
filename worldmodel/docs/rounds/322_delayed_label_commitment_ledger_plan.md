# Round 322 preregistration: delayed-label commitment ledger

Round 321 assumes labeled outcomes arrive in sequence. Real deployments often
receive metrology or motion-capture references late and out of arrival order.
Add an append-only commitment ledger that records the calibration ID, group,
event sequence, prediction digest, dispatched bound, and observation timestamp
before any reference label is visible.

Labels may resolve commitments later and out of arrival order, but e-process
updates must occur strictly in original event order. A resolved later event waits
behind earlier unresolved events. Duplicate, conflicting, pre-commitment, or
wrong-artifact labels are rejected. A timeout does not invent a nonexceedance; it
marks the event censored and makes monitoring unavailable when the declared
completion floor is violated.

The sealed harness must test:

1. canonical prediction/bound commitments created before labels;
2. identical monitoring state for in-order and out-of-order label arrival;
3. strict event-order draining with unresolved-prefix blocking;
4. duplicate/conflicting/wrong-artifact/pre-commitment rejection;
5. no treatment of pending or censored events as covered observations;
6. explicit abstention below a declared label-completion floor;
7. drift alarm and sticky bound withdrawal through the Round 321 monitor;
8. ledger hash chaining, replay, finite work, source hashes, and non-granting
   authority.

Passing may establish auditable delayed labeled monitoring with explicit
missing-label abstention. It cannot infer unlabeled error, justify missing-at-
random assumptions, validate reference truth, guarantee hardware safety, or
grant authority.

