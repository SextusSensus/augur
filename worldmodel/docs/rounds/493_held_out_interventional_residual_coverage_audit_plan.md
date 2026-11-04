# Round 493 preregistration: held-out interventional residual coverage audit

## Objective

Test whether an error bound selected from calibration intervention episodes covers
prediction residuals on disjoint, previously unused intervention episodes. This is
the next step beyond Round 492's finite fixture agreement: it evaluates held-out
behavior without claiming universal or future calibration.

For each declared homogeneous stratum, let calibration absolute residuals be

\[
R_i=\left|\widehat{\tau}^{\mathrm{observed}}_i
-\widehat{\tau}^{\mathrm{predicted}}_i\right|,
\quad i=1,\ldots,n.
\]

For a declared miscoverage level `alpha`, the finite-sample split-conformal rank is

\[
k=\left\lceil(n+1)(1-\alpha)\right\rceil.
\]

When `k <= n`, the proposed bound is the `k`-th order statistic of the calibration
residuals. When `k > n`, evidence is insufficient and the evaluator must abstain;
it must not invent an infinite sentinel and call the result calibrated. Held-out
coverage is reported as an exact count and rational fraction, not a floating-point
score.

## Preregistered gates

1. content-bind every ABI v156 calibration result, intervention audit, transition
   hypothesis, split declaration, stratum declaration, and requested `alpha`;
2. require globally unique episode, intervention-source, observation, transition,
   and partition identities across calibration and held-out sets;
3. reject any held-out episode, source, state, observation, or transition used to
   select, fit, tune, or validate the residual bound;
4. compute absolute residuals from ABI v156 exact signed rationals, canonicalize
   them, and order them with checked overflow-free rational comparison;
5. encode `alpha` as a canonical bounded rational in `(0,1)` and compute
   `ceil((n+1)(1-alpha))` with checked integer arithmetic;
6. form strata only from preregistered pre-intervention fields: evidence domain,
   assignment mechanism, physical regime, embodiment, dynamics-model version,
   horizon, entity, quantity, component, and unit;
7. never pool real and simulator evidence, randomized and externally controlled
   assignments, different models, regimes, embodiments, horizons, or physical
   channels to reach a minimum count;
8. require a declared minimum calibration count and minimum held-out count per
   stratum, and return a distinct accepted insufficiency when either is unmet;
9. preserve per stratum the ordered calibration residual identities, selected rank,
   exact bound, held-out residual identities, covered count, total count, and exact
   empirical coverage fraction;
10. distinguish a well-formed held-out miss from malformed evidence: a miss is a
    reportable audit result, not parser failure and not permission to retune;
11. return distinct accepted abstentions for unavailable ABI v156 calibration,
    split contamination, insufficient calibration rank, insufficient held-out
    count, and incomplete stratum correspondence;
12. reject duplicate identities, post-treatment stratification, split reuse,
    crossed lineage, noncanonical rationals, overflow, hidden fields, altered
    summaries, reserved fields, and aliases atomically;
13. prove byte-deterministic output under repeated evaluation and input-order
    permutations that preserve the same identified evidence set;
14. expose deterministic C17 ABI v157 while denying exchangeability, iid sampling,
    guaranteed conformal coverage, future calibration, population transport,
    universal causality, model truth, objective validity, safety, hardware approval,
    controller authority, and execution authority.

## Required adversarial tests

- one calibration episode copied into held-out evaluation;
- the same physical intervention relabeled with a new row identifier;
- simulator residuals pooled with real residuals;
- randomized and externally controlled strata pooled;
- post-outcome or post-action fields used for stratification;
- `alpha` equal to zero, one, negative, noncanonical, or arithmetically overflowing;
- `k > n` incorrectly converted into a finite or infinite passing bound;
- equal residuals with unstable identity ordering;
- a held-out miss silently removed or used to retune the bound;
- permutation of otherwise identical evidence producing different bytes.

## Claim boundary

Passing will establish only the observed coverage of an exact residual bound on the
supplied disjoint held-out intervention episodes within each declared stratum.
Split-conformal interpretation additionally depends on exchangeability assumptions
that this ABI cannot prove. The result will not establish deployment-time coverage,
new-environment or new-robot transport, universal causal correctness, safety, or
authority to execute an action.

