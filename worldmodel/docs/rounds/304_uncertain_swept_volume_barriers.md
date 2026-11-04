# Round 304: uncertain swept-volume barriers

## Result

**FAIL — 9/10 sealed gates. Promotion is withheld.**

Exact segment minimization detects collisions between safe endpoints. A near
obstacle filters unconstrained `force_+20` to `force_+10`. All 120 rollout
decisions remain feasible and safe, with minimum clearance `0.0380859830`.
Malformed beliefs, uncertainty inflation, unsafe initial states, physics
failure, bounded work, isolation, hashes, and nongranting authority pass.

The sole failed gate compares action IDs across different fixture libraries.
The base zero wrench is named `force_+00`; the rotated fixture names the same
physical wrench `zero`. Status, clearance, and physical action agree, but the
string labels differ. A source-frozen correction must compare transformed force
and torque tensors rather than library-local names.
