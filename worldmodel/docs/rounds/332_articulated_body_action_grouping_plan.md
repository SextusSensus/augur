# Round 332 preregistration: articulated-body action grouping

Round 331 packages point/segment proposals, but a robot candidate action moves
multiple physical links. Extend the native model so one candidate action owns a
fixed-capacity set of swept body segments, each with stable body identity and
radius, and is admissible only if every required body-obstacle pair is safe.

The mathematical decision is

`safe(a) = AND over bodies b in a AND over obstacles o: certificate(a,b,o)`.

The output must preserve candidate order and report candidate minimum margin,
first blocking body and obstacle under an exact stable-ID tie rule, body count,
obstacle count, and full evaluated-pair count. Bodies belonging to different
candidates must never be mixed. Zero-body candidates, duplicate candidate/body
IDs within their declared scopes, missing bodies, capacity overflow, non-finite
geometry, partial evaluation, and inconsistent grouping must fail closed.

The sealed harness must test:

1. independent Python parity for one-link, multi-link, mixed-safe, all-blocked,
   near-boundary, and rotating-obstacle candidates;
2. invariance to body and obstacle input permutation while preserving candidate
   order and stable body/obstacle witnesses;
3. exact all-pairs work: sum of candidate bodies times declared obstacles, with
   no early acceptance or rejection;
4. two candidates with identical body geometry but distinct IDs remain isolated;
5. link-specific radii alter only the appropriate certificates and decisions;
6. invalid grouping, duplicates, missing/zero members, non-finite values, and
   capacity/checked-arithmetic failures return no partial admissibility;
7. fixed-capacity, allocation-free native evaluation and versioned C ABI extension
   with bounded caller-owned writes;
8. Round 331 package compatibility and Round 330 ABI v1 behavior remain intact;
9. warning-clean deterministic builds plus empirical scaling/timing distributions;
10. proposal-only, hardware-false, execution-false authority.

Passing may establish grouped rigid-body proposal filtering for declared swept
segments. It cannot establish forward kinematics from joint commands, continuous
curved link sweeps between endpoints, self-collision, perception quality,
ROS2/DDS behavior, hard WCET, hardware safety, deployment approval, or authority.
