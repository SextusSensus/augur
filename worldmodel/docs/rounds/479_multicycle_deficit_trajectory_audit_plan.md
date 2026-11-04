# Round 479 preregistration: multicycle deficit-trajectory audit

## Objective

Audit an ordered sequence of ABI v140 gates under one immutable policy and one fixed
evidence-derived regime-key set. Expose monotonic closure, stalled progress, reopening,
and oscillation across multiple evidence/model cycles so a favorable single
before/after comparison cannot hide later regression.

## Preregistered gates

1. independently validate and content-bind at least three ordered ABI v140 gate
   certificates and every adjacent ABI v142 closure comparison;
2. require one identical policy content identity and one identical regime-key set
   across the full sequence;
3. require each ABI v142 pair to bind exactly gates `k` and `k+1`, rejecting skipped,
   reversed, duplicated, or crossed cycles;
4. preserve all per-cycle source deficits, coverage failures, qualification states,
   and adjacent classifications;
5. classify each regime trajectory as monotonically closed, improved-but-open,
   stalled, reopened, oscillating, or regressed using a frozen deterministic rule;
6. report first qualification cycle, latest qualification state, regression count,
   reopening count, and longest consecutive qualified run per regime;
7. distinguish permanent observed closure from one-cycle qualification and avoid
   calling either future stability;
8. report collection-level trajectory counts while retaining every regime's complete
   ordered trace;
9. reject policy or key drift, nonadjacent comparisons, hidden cycles, altered
   classifications, nonfinite inherited statistics, reserved fields, and aliases
   atomically;
10. expose deterministic C17 ABI v143 while denying causal attribution, independence,
    representativeness, future stability, generalization, model adequacy, safety,
    hardware approval, collection authority, and execution authority.

## Claim boundary

Passing will describe deficit and qualification trajectories across supplied cycles. It
will not prove convergence, permanent closure, causal improvement, or future deployment
performance.
