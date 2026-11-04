# Round 409 preregistration: canonical freshness-bound recommendation layer

## Objective

Canonicalize ABI v53 freshness-bound recommendation as a typed parent of canonical ABI
v72, preserving current-versus-abstained temporal semantics without granting execution
authority.

## Contract

Encode the ABI v53 status, proposal and identity bindings, clock domain, observation and
evaluation ticks, validity horizon, checked age, chosen candidate identities, and typed
child tuple

`(kind=exact_recommendation, logical_abi=52, canonical_abi=72, id=H(E_52(recommendation)))`.

For current status, the child must recommend exactly and evaluation time must lie in the
closed interval `[observation_time, observation_time + validity_horizon]`, with checked
age equal to their difference. Otherwise the parent must abstain with candidate zero.
Overflow, an evaluation preceding observation, and a stale evaluation must remain
distinguishable canonical evidence states where the logical ABI permits them.

## Gates

1. replay and byte-bind lower-bound, upper-bound, future-evaluation, stale, and
   child-abstention ABI v53 receipts;
2. recompute and bind the canonical ABI v72 child digest;
3. enforce canonical current/abstained status and Boolean combinations;
4. enforce checked, overflow-safe temporal arithmetic and canonical age;
5. bind evidence, episode, state, observation, clock domain, time unit, objective, action
   space, provenance, and candidate identities;
6. require typed child kind/logical ABI/canonical ABI/digest resolution;
7. prove decode-resolve-encode idempotence and independent-allocation equality;
8. reject malformed, noncanonical, wrong-child, overflow, and capacity failures
   atomically;
9. report parent, descendant graph, and combined canonical bytes;
10. provide a deterministic C17/package API with runtime, hardware, and execution
    authority remaining false.

## Claim boundary

Passing will establish canonical ABI v53 over ABI v72/v71/v70. It will not complete ABI
v66 portability, make wall-clock assumptions beyond the bound evidence, provide
cryptographic authenticity, perceive the environment, approve hardware, deliver
commands, or authorize execution.
