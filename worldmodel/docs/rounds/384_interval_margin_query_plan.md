# Round 384 preregistration: interval margin query

## Objective

Evaluate a declared scalar safety threshold against an ABI v47 coordinate interval and
return one of three logically sound outcomes: definitely satisfied, definitely violated,
or indeterminate.

## Logic

For margin interval $[m^-,m^+]$ and required lower bound $b$:

$$
\begin{aligned}
m^-\ge b &\Rightarrow \text{definitely satisfied},\\
m^+<b &\Rightarrow \text{definitely violated},\\
\text{otherwise} &\Rightarrow \text{indeterminate}.
\end{aligned}
$$

Boundary equality belongs to satisfied because the declared predicate is $m\ge b$.

## Gates

1. all three outcomes have explicit fixtures;
2. equality and one-ulp neighbors follow the declared predicate;
3. no-interval input returns no-query, not indeterminate;
4. exact and geometric-only source classes remain visible;
5. units, frame, state, sensor/contact, provenance, coordinate, and threshold bind;
6. nonfinite threshold/endpoints, invalid interval, coordinate, evidence, certificate,
   and alias failures are atomic;
7. canonical receipt permutation leaves decisions unchanged;
8. decisions grant no action or robot authority;
9. fixed allocation, deterministic replay, package/C17 surface;
10. timing disclosure and explicit claim boundary.

## Claim boundary

Passing establishes scalar robust classification relative to one declared interval. It
does not prove the margin function models collision correctly, compose multiple hazards,
or authorize motion.

