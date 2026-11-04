# Round 473 preregistration: evidence-bound regime-stratified coverage

## Objective

Replace declared-key stratification with a collection-level coverage audit whose
physical-regime assignments are justified by ABI v136 evidence-bound descriptors.
Pair each ABI v133 final dynamics audit with exactly one ABI v136 descriptor, form
strata from evidence-derived keys, and expose disagreements between supplied declared
keys and evidence-derived keys without treating either source as physical truth.

## Preregistered gates

1. independently validate and content-bind every ABI v133 final audit, ABI v136
   descriptor, exact timing receipt, and collection identity;
2. require a bijection between unique final observations and evidence-bound
   descriptors, rejecting missing, duplicate, crossed, or extra pairs;
3. require shared calibration collection, schema, embodiment, action space, clock
   scale, horizon, and three-way partition lineage across the collection;
4. require every descriptor and its four receipts to match its paired final audit's
   observation identity, clock, tick, and final partition;
5. form strata only from ABI v136 evidence-derived regime keys, never from prediction
   errors, containment outcomes, or unbound declarations;
6. report exact per-stratum marginal containment, simultaneous containment,
   partial/disjoint counts, discrete agreement, error summaries, and sample counts;
7. preserve pooled ABI v134 results and select the worst evidence-bound stratum by a
   frozen lexicographic risk order;
8. compare any supplied ABI v135 declared key with the paired ABI v136 evidence key,
   reporting agreement or disagreement without silently relabeling observations;
9. reject mixed lineage, invalid source/calibration metadata, incompatible dimensions,
   hidden tails, nonfinite arithmetic, outcome leakage, reserved fields, and aliases
   atomically;
10. expose deterministic C17 ABI v137 while denying evidence-source truth,
    environmental completeness, causal identification, representative regime
    sampling, exchangeability, confidence, future coverage, shift robustness, model
    adequacy, safety, hardware approval, and execution authority.

## Claim boundary

Passing will show descriptive coverage differences across strata backed by compatible
supplied evidence receipts and will make declaration/evidence disagreements visible.
It will not establish that the receipts describe the real environment correctly, that
the observed strata are complete or representative, or that stratum differences are
causal or predictive of deployment performance.
