# Round 475 preregistration: evidence-stratum source-dependence audit

## Objective

Join ABI v137 evidence-bound coverage strata with one ABI v138 source-domain lineage
certificate per final observation. Quantify how many observations, environments,
sessions, platforms, and acquisition domains support each physical regime so repeated
measurements from one source cannot masquerade as broad environmental evidence.

## Preregistered gates

1. independently validate and content-bind the ABI v137 stratified audit, all paired
   ABI v136 descriptors, and all ABI v138 source-domain certificates;
2. require a bijection among final observations, evidence-derived regime keys, and
   source-domain certificates with no missing, duplicate, crossed, or extra entries;
3. preserve every ABI v137 per-stratum coverage count, fraction, error statistic, and
   worst-stratum selection exactly;
4. compute exact per-stratum unique environment, session, platform, acquisition-domain,
   device/source, configuration, and seed/replay counts;
5. report repeated-environment, repeated-session, repeated-platform, and repeated-
   device indicators separately for each evidence-derived physical regime;
6. distinguish observation count from unique-source counts and never use repeated
   observations as a substitute for independent-domain support;
7. report hardware, simulator, replay, synthetic, and operator contribution counts per
   stratum without assigning a truth hierarchy to those domains;
8. expose a frozen source-concentration ordering for diagnostic ranking while
   preserving the independent coverage-risk ordering from ABI v137;
9. reject mixed regime keys, crossed observations, inconsistent lineage, hidden tails,
   malformed source domains, nonfinite inherited statistics, reserved fields, and
   aliases atomically;
10. expose deterministic C17 ABI v139 while denying source truth, independence,
    representativeness, confidence, future coverage, shift robustness, causality,
    safety, hardware approval, and execution authority.

## Claim boundary

Passing will expose source concentration and pseudo-replication within supplied
evidence-bound physical regimes. It will not establish independence, adequate domain
diversity, representative deployment coverage, or statistical generalization.
