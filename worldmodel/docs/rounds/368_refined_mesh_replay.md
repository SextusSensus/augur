# Round 368: refined-mesh construction and replay

## Result

**PASS — 10/10 preregistered gates.**

ABI v38 turns one ABI v37 refinement proposal into a fixed-capacity candidate mesh,
constructs affine residual/derivative sets for both children and all downstream cells,
and replays ABI v31, v32, v34, v35, and v36 before returning evidence. The operation is
proposal-only and never grants runtime, hardware, or execution authority.

## Mathematical construction

For a parent cell beginning at $a$ and split at $m$, let $w=m-a$. If the parent affine
state is

$$
q(0)=c_q+\sum_i g^q_i\xi_i,\qquad
j(0)=c_j+\sum_i g^j_i\xi_i,\qquad |\xi_i|\leq 1,
$$

with curvature center $c_k$ and radius $r_k$, the right child begins at

$$
c'_q=c_q+w c_j+\tfrac12w^2c_k,\qquad
c'_j=c_j+w c_k,
$$

and each shared generator propagates as

$$
(g_i^q,g_i^j)\mapsto(g_i^q+w g_i^j,g_i^j).
$$

Curvature uncertainty is added constructively as the generator
$\left(\tfrac12w^2r_k,wr_k\right)$. Outward axis slack is added only where the affine
hull would otherwise fail to contain the independently propagated interval bounds.
Every later cell is recomputed from its new predecessor; old downstream starts are not
silently reused.

## Certified representation loss

Constructed extended sets remain unreduced until ABI v34 replays them. ABI v34 now
accepts valid pre-existing reserved remainder axes, excludes them from correlation
preservation, and merges their absolute radii into the certified axis-box remainder.
This prevents ABI v38 from hiding local order-reduction loss before ABI v34 and ABI v36
measure it. A bounded temporary reduction is used only on a local predecessor copy when
needed to remain within the eight-generator propagation workspace; the stored candidate
set itself is subsequently reduced by ABI v34 with explicit evidence.

The ABI v34 containment contract is conservative for arbitrary IEEE-754 intervals: the
output affine hull must outwardly contain the cell interval. Exact equality is neither
required nor claimed when directed rounding makes it unavailable.

## Evidence

The canonical verifier is
`experiments/368_refined_mesh_replay_harness.py`; its machine-readable record is
`data/round-368-refined-mesh-replay.json`.

The fixture produced nine cells and nine extended sets from an eight-cell source mesh.
Construction and every nested replay were accepted. The candidate remained above the
configured zero normalized-inflation threshold, so `constructed=1` and `useful=0` were
reported separately and fused outputs remained untouched. This is the intended
scientific result: a valid refinement is not automatically a sufficient refinement.

The verifier directly established:

1. exact child tiling and parent endpoint preservation;
2. Taylor-consistent right-child centers;
3. constructive shared-generator and curvature propagation;
4. complete ABI v31–v36 candidate replay;
5. separation of constructibility from threshold usefulness;
6. atomic abstention for an actual hybrid-contact fixture;
7. ID, frame, unit, sensor, contact, partition, and provenance binding;
8. atomic ordering, nonfinite, duplicate, certificate, capacity, and alias failures;
9. source-set permutation invariance after rebuilding all dependent certificates and
   byte-level caller-input immutability; and
10. deterministic replay, fixed allocation, package metadata, C consumer compilation,
    timing characterization, rollback semantics, and nongranting authority.

After the final source format and rebuild, rounds 364–368 each passed 10/10 and the
complete native suite passed 41/41. The observed ABI v38 verifier timing was a median of
150,600 ns, p95 of 189,600 ns, and maximum of 201,000 ns over 96 measured calls on this
development host. These observations are not a WCET claim.

## Claim boundary

Round 368 establishes one bounded, deterministic, conservatively replayed mesh split.
It does not establish convergence under repeated splitting, optimal split selection,
event-local refinement, guaranteed threshold satisfaction, real-time deadlines, WCET,
hardware safety, deployment readiness, or execution authority. The full project remains
incomplete.

