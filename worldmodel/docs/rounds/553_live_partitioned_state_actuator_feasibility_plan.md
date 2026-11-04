# Round 553 live partitioned-state actuator feasibility: preregistered plan

Status: preregistered  
ABI: v216

## Objective

Reduce the false-rejection boundary of ABI v215 without weakening its inclusion
guarantee. Partition the declared joint position--velocity state box into a finite,
deterministic cover; recompute each acceleration interval from the exact ABI v207
affine law on that cell; propagate the cell and the complete ABI v211 parameter/load
box through interval recursive Newton--Euler dynamics; and evaluate the actuator only
over the effort--velocity rectangle belonging to that same cell.

The result is a union of conservative cell images. Passing proves declared-model
actuator feasibility for every state and parameter point covered by the original
boxes. It does not prove an exact reachable set or real-robot containment.

## Mathematical construction

For active joint `j`, ABI v207 supplies

`a_j(q_j, v_j) = b_j + g_q,j q_j + g_v,j v_j`.

Let the original independent state domain be

`X = product_j ([q_j-, q_j+] x [v_j-, v_j+])`.

A deterministic collection of closed cells `C_k` must cover `X`. Shared split
boundaries may overlap; gaps are forbidden. In each cell, the acceleration interval
is the outward-rounded affine image

`A_j(C_k) = b_j + g_q,j Q_j(C_k) + g_v,j V_j(C_k)`.

The ABI v214 interval dynamics kernel is then evaluated on `C_k` with the entire
declared parameter/load box `P`, producing an effort enclosure `T_j(C_k, P)`. ABI
v215's endpoint-plus-zero sign-cell rule is applied to

`T_j(C_k, P) x V_j(C_k)`.

Therefore

`union_k (T_j(C_k, P) x V_j(C_k))`

is a conservative cover of the represented effort--velocity relation. It is normally
strictly smaller than ABI v215's global Cartesian product, but interval dependency
inside a cell and independent parameter boxes remain. The implementation must never
claim full effort--velocity correlation preservation.

## Deterministic partition policy

1. Begin with one cell equal to the complete ABI v213 position--velocity domain.
2. Give the caller a positive fixed-capacity cell budget no larger than the ABI
   constant.
3. Repeatedly split the splittable coordinate with greatest normalized width. Break
   ties by joint ID, position before velocity, then lower cell index.
4. Split at that coordinate's validated nominal value. A coordinate is unsplittable
   in a cell when the nominal is not strictly inside its endpoints.
5. Replace the selected cell by its lower half and append its upper half. Closed
   halves share the nominal hyperplane and preserve cover completeness. Consequently
   every derived cell contains the original nominal state and remains admissible to
   the sealed ABI v214/v215 nominal-reproduction contracts.
6. Stop at the requested budget or when every coordinate is unsplittable. Publish the
   achieved cell count and reason.
7. Apply the full parameter/load interval to every cell. Parameter partitioning is
   outside this ABI and must not be implied.

Normalized widths require declared positive scale values in the request, separately
for position and velocity. This keeps the split choice dimensionless and avoids
silently comparing radians, metres, radians per second, and metres per second.

## Required gates

1. Export a fixed-capacity C17 ABI v216 with no allocation across the public boundary.
2. Bind exact content identities for ABI v215, v214, v213, v211, v209, v208, v207,
   the uncertainty manifest, and the ABI v206 actuator registry.
3. Independently replay ABI v215 byte-for-byte before refinement.
4. Revalidate every affine witness against its same entity/channel/joint state and
   reproduce the original ABI v213 acceleration interval before partitioning.
5. Prove the emitted cells cover every original position and velocity interval, lie
   inside it, share only registered nominal split hyperplanes, and follow the
   registered tie order.
6. Construct a truthful derived ABI v213 state certificate for each cell, preserving
   all source lineage while assigning a deterministic cell identity; invoke the
   sealed public ABI v214 and ABI v215 evaluators without weakening their validation.
7. Recompute outward affine acceleration images in every cell and propagate the full
   parameter/load box with the same outward trigonometric and recursive dynamics
   operations as ABI v214.
8. Evaluate each cell with ABI v215's complete effort/velocity sign-cell extrema and
   update peak exposure once for the union, not once per cell.
9. Publish per-joint union maxima, limiting cell/effort/velocity witnesses, global and
   partitioned feasibility, achieved cell count, cover status, and monotonicity audit.
10. A larger nested partition budget must never turn an infeasible result into a
    feasible one by dropping states, and its maximum reported constraint ratio must
    not exceed the coarser result except for a documented outward-rounding allowance.
11. Compare at least 500 generated problems against direct physical samples drawn
    from every cell, including revolute, prismatic, serial, branched, mixed, signed
    transmission, asymmetric envelopes, sign crossings, and unsplittable endpoints.
12. Include a constructed case where ABI v215 rejects solely because of a cross-cell
    impossible effort--velocity pair and ABI v216 safely accepts the partitioned cover.
13. Reject stale identities, malformed scales/budgets, duplicate lineage, aliases,
    non-covering cells, overflow, and non-finite arithmetic atomically.
14. Keep exact reachable-set, full correlation, physical parameter realizability,
    real state/parameter containment, statistical coverage, calibration, feedback,
    collision, hardware, safety, deployment, runtime, and execution claims false.
15. Pass complete Windows/Linux, installed-consumer, metadata, public-header-parity,
    deterministic, warning-clean, and sanitizer gates.

## Falsification conditions

The round fails if any sampled physical point is outside its cell dynamics or actuator
bound; if the cells leave a gap; if a child does not contain the original nominal
state; if affine acceleration is treated independently of its position and velocity
inside a cell; if exposure is accumulated per cell; if a finer nested cover produces
a materially worse bound without explanation; or if the certificate labels finite
partitioning as exact correlation preservation.

## Claim boundary

Passing will establish a correlation-aware finite cover under the supplied state,
affine action, parameter/load, and actuator models. It may reduce conservative false
rejections relative to ABI v215. It will not establish the exact joint reachable set,
identify true physical parameters, validate a real actuator, prove closed-loop
tracking or collision safety, or authorize execution.
