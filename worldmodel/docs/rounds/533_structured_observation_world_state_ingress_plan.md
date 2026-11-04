# Round 533 preregistration: structured observation to persistent world state

## Objective

Add the first deployable environment-understanding ingress layer after authenticated
provider activation. The layer accepts structured observations supplied by robot,
simulator, virtual-environment, or perception adapters and constructs one canonical,
bounded physical-world snapshot for downstream dynamics and causal reasoning.

This is deliberately not an image or video model. Perception adapters remain
responsible for converting their modalities into declared entities, quantities,
frames, units, timestamps, and uncertainty intervals.

## Mathematical contract

For canonical channel \(k\), every admissible current observation \(j\) supplies an
interval

\[
I_{jk}=[\ell_{jk},u_{jk}],\qquad \ell_{jk}\leq u_{jk}.
\]

Consistent current evidence is fused by interval intersection:

\[
I_k=\bigcap_j I_{jk}
   =\left[\max_j\ell_{jk},\min_j u_{jk}\right].
\]

The channel is conflicting when the lower endpoint exceeds the upper endpoint. No
averaging may conceal that contradiction.

When current evidence is missing, a prior channel may persist for \(\Delta t\) ticks
only under an explicit same-identity lineage and a declared drift bound \(d_k\):

\[
I_k(t+\Delta t)=
[\ell_k(t)-d_k\Delta t,\;u_k(t)+d_k\Delta t].
\]

Persistence must abstain when lineage, frame, unit, clock, age, finiteness, capacity,
or drift declarations are invalid. The nominal value is the midpoint of the final
interval and is never treated as more authoritative than its bounds.

## Preregistered gates

1. define one C17-compatible ABI v196 contract with fixed capacities and no dynamic
   ownership transfer;
2. support robot-joint, object, and contact entities using the existing physical-state
   quantity and SI-unit vocabulary;
3. bind every source to an adapter, schema, frame, clock, calibration, provenance, and
   monotonically increasing observation sequence;
4. reject duplicate source declarations, duplicate source/channel samples, unknown
   entities, quantities, units, components, frames, clocks, and non-finite intervals;
5. fuse agreeing multi-source evidence by exact interval intersection and prove
   permutation invariance;
6. expose conflicts rather than averaging them away;
7. distinguish observed, bounded-persistent, missing-required, and conflicting
   channels in deterministic receipts;
8. permit prior persistence only with exact snapshot lineage, bounded age, and a
   dimensionally matching nonnegative drift declaration;
9. emit a canonical `wm_physical_state_snapshot` in the exact ABI v127 order of
   entity kind, entity ID, quantity, and component, with content-bound provenance
   and observation tick;
10. run equivalent robot and virtual structured-observation scenarios through the
    same core function;
11. preserve unchanged outputs on invalid input, reject output/input aliasing, and
    fail closed on capacity;
12. prove that image/video/3D generation, network access, controller authority,
    hardware approval, safety approval, and physical execution remain outside this
    layer;
13. compile strict C consumers, run native tests on Windows and Linux, and verify the
    installed public header is byte-identical to source.
14. pass the generated mixed-entity snapshot through the real ABI v127 physical-state
    binder and use two bound observations to build a real ABI v128 action-conditioned
    transition sample, then pass that sample through the ABI v129 interval-dynamics
    predictor.

## Claim boundary

Passing will prove deterministic bounded fusion for tested structured observations.
It will not prove perception correctness, object discovery, semantic completeness,
learned state estimation, arbitrary-environment understanding, causal identification,
physical correctness, safety, deployment approval, or execution authority. Those
claims require separate adapters, datasets, calibration, and held-out evaluation.
