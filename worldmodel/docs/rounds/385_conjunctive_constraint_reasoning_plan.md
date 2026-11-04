# Round 385 preregistration: conjunctive constraint reasoning

## Objective

Compose multiple ABI v48 margin results for one candidate state under a declared logical
AND, without dropping missing evidence or upgrading geometric-only sources to exact.

## Logic

For constituent outcomes $o_i$:

1. any definitely violated constraint makes the conjunction definitely violated;
2. otherwise, any no-query constraint makes the conjunction no-decision;
3. otherwise, any indeterminate constraint makes the conjunction indeterminate;
4. only all definitely satisfied constraints make the conjunction definitely satisfied.

The result's source class is geometric-only if any constituent source is geometric-only;
otherwise it is exact. No-decision records the missing query IDs.

## Gates

1. all-satisfied, one-violated, one-indeterminate, and one-missing fixtures;
2. violation dominance is explicit even when another constraint is missing;
3. missing evidence is never treated as satisfied;
4. geometric-only provenance propagates monotonically;
5. state, query IDs, units, sensor/contact, provenance, and evidence bind;
6. duplicate query IDs, mixed states, invalid outcomes, capacity, evidence, certificate,
   and alias failures are atomic;
7. query storage permutation produces the same canonical decision;
8. conjunction grants no action or execution authority;
9. deterministic fixed allocation and package/C17 surface;
10. timing disclosure and explicit claim boundary.

## Claim boundary

Passing establishes finite logical conjunction over certified scalar classifications. It
does not establish independence, probabilistic fusion, collision-model validity, action
selection, or safety.

