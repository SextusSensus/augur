# Round 429 preregistration: risk-dominance comparison

## Objective

Compare two valid ABI v92 candidate risk contexts and return A-dominant, B-dominant,
indeterminate, or chance-inadmissible—never an action or execution command.

## Rules

The contexts must share objective, constraint semantics, embodiment, action space,
clock domain, confidence, and dimensionless terminal-loss kind, while retaining distinct
candidate and tree identities.

Candidate \(A\) strictly dominates \(B\) only when

\[
E_A^+<E_B^-\quad\land\quad CVaR_A^+<CVaR_B^-.
\]

The reversed inequalities establish B dominance. Overlap, equality, and crossed criteria
are indeterminate. Chance inadmissibility must be supplied by a separately bound exact
ABI v90 chance certificate and dominates loss preference.

## Exact chance prerequisite

Each candidate input includes its ABI v92 context, the ABI v91 risk bound by that
context, and the ABI v90 aggregation bound by that risk. The request declares one chance
quantity kind and an exact maximum possible-violation probability \(n/d\). A candidate
is admissible only when

\[
\frac{v_{possible}}{D}\le\frac{n}{d}
\]

under checked exact integer comparison. A constraint-semantics identity without this
numeric threshold is insufficient.

## Gates

1. reproduce A-dominant, B-dominant, overlap, crossed, exact-tie, and chance-inadmissible
   cases;
2. prove antisymmetry under candidate swap;
3. reject mismatched semantics/confidence/context, duplicate candidates, stale identities,
   nonfinite/reversed intervals, and unauthorized parents atomically;
4. never turn overlap into preference or trade away proved chance inadmissibility;
5. expose deterministic C17/package ABI v93 and pass the full dependency suite;
6. retain no policy, runtime, hardware, safety, or execution authority.

## Claim boundary

Passing proves conservative pairwise comparison of supplied candidate contexts. It does
not generate candidates, establish calibration, train a policy, or command a robot.
