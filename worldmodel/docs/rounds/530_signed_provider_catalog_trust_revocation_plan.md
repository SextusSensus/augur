# Round 530 preregistration: signed provider catalog trust and revocation

## Objective

Authenticate which offline publisher authorized each content-addressed provider
catalog entry and reject revoked, expired, rolled-back, cross-domain, or ambiguously
signed entries before ABI v193 capability routing. This is an offline trust policy,
not an online PKI or a claim about model quality.

## Preregistered gates

1. bind catalog, publisher, trust-domain, key, signature-algorithm, validity-window,
   sequence, revocation-set, policy, clock, toolchain, and platform identities;
2. use a documented standard signature primitive through a reviewed platform or
   library implementation rather than a project-invented cryptographic construction;
3. verify the exact canonical catalog bytes before parsing or routing;
4. require publisher and trust-domain authorization independently of signature
   mathematical validity;
5. reject unknown key, wrong publisher, wrong domain, altered bytes, invalid signature,
   unsupported algorithm, expired/not-yet-valid authorization, and reserved fields;
6. bind a monotonic catalog sequence and reject rollback against caller-supplied
   persistent high-water state;
7. apply authenticated key and provider revocation before capability filtering;
8. distinguish revoked, untrusted, malformed, stale, unavailable, and capacity
   outcomes without silently falling back to an unauthenticated provider;
9. prove canonical-order and byte-deterministic verification receipts;
10. reject cross-catalog, cross-policy, cross-clock, and cross-task receipt reuse;
11. feed only authenticated surviving entries into ABI v193 and preserve its exact
    selection and abstention semantics;
12. exercise valid rotation from an old key to a newly authorized key without
    accepting a revoked or rolled-back key;
13. compile and run a strict installed external C consumer;
14. retain all network, credential-fetch, device, actuator, controller, hardware,
    safety, deployment, policy-execution, and physical-action prohibitions.

## Claim boundary

Passing will prove bounded offline publisher authentication, revocation, rollback
resistance, and handoff into deterministic routing for the tested fixtures. It will
not prove publisher honesty, provider quality, binary safety, complete supply-chain
security, online freshness, production availability, physical correctness, deployment
approval, safety, or execution authority.
