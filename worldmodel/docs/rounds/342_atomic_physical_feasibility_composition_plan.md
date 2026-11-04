# Round 342 preregistration: atomic physical-feasibility composition

Rounds 337-341 establish geometric, rate, required-effort, actuator-envelope, and
electrothermal evidence, but later stages are linked by stable identities rather
than exposed as one immutable transaction. Add an atomic proposal certificate
that evaluates every declared domain without short-circuiting and preserves each
native subcertificate.

The transaction must bind candidate, model, trajectory, timestamp, units, frames,
joint/body/actuator/bus identities, and input evidence hashes. It must consume one
declared joint trajectory state and the required environment, rigid-body,
actuator, electrical, and prior-state inputs; run geometric and rate feasibility,
inverse dynamics, actuator mapping, and electrothermal propagation; and publish
one conjunction with a blocking-domain bitset. Caller-owned next exposure and
thermal states may be committed by the caller only after the full transaction
returns success; the kernel grants no execution authority.

The sealed harness must test:

1. all-clear and each independently blocking domain: external collision, self-
   collision, joint rate, inverse-dynamics model failure, actuator envelope,
   current, voltage, winding temperature, and case temperature;
2. multiple simultaneous blockers with all domains evaluated without short-
   circuit and all immutable witnesses retained;
3. exact parity between each embedded subcertificate and its standalone ABI
   evaluation on identical inputs;
4. identity, unit, frame, timestamp, and evidence-hash binding with no cross-
   candidate, cross-trajectory, cross-actuator, or cross-bus leakage;
5. proposal-state transactionality: failed or infeasible calls cannot partially
   modify next exposure/thermal state or the unified certificate;
6. storage permutation, trajectory reversal where applicable, stable domain and
   identity tie rules, deterministic repeated evaluation, and input immutability;
7. missing/mismatched subdomain inputs, duplicate identities, non-finite values,
   capacity/overflow, stale state, and aliasing fail without partial output;
8. fixed-capacity/allocation-free C ABI integration while ABIs v1-v11 and the
   relocatable offline SDK remain intact;
9. warning-clean deterministic builds and empirical timing distributions for
   all-clear, one-blocker, and maximum-work multi-blocker transactions;
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish one coherent physical-feasibility proposal for the declared
model, trajectory, environment, actuator, bus, and state inputs. It cannot
establish parameter or sensor truth, perception, floating-base contact stability,
shared-bus/battery dynamics, closed-loop tracking, middleware, WCET, hardware
safety, deployment approval, or authority.
