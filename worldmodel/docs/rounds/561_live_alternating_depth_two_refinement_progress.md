# Round 561 live alternating depth-two refinement: progress

Status: sealed  
ABI: v224  
Date: 2026-08-16

## Implemented boundary

ABI v224 byte-replays the complete ABI v223 lineage, reconstructs its exact realized
leaf partition, and continues refinement under the same declared leaf budget. At
each state it freshly evaluates every representable one-step midpoint. A positive
one-step split is applied immediately; exhaustive ordered depth-two fallback is
entered only after a complete zero-reduction one-step frontier and when two leaf
slots remain. Search then resumes from the realized pair rather than cached bounds.

Every event records candidate validity accounting, deterministic tie counts, leaf
counts, predicted and realized maxima, and reduction. The implementation requires
exact prediction/realization equality, retains unchanged leaves in counterfactual
maxima, rejects recursively aliased output/evidence, and publishes atomically.

## Sealed evidence

- The registered positive construction starts from ABI v223's three-leaf ratio
  `1.8469999237768551`. A profitable depth-two event unlocks a later profitable
  greedy event; six leaves reach `1.8362151810969705` and stop on budget.
- A symmetric construction exhausts both registered horizons and stops on a
  verified joint plateau without representing that plateau as convergence.
- Fixed serial, branched, and mixed systems and twenty generated prismatic/revolute
  systems are evaluated without outcome filtering.
- Event-level completeness identities, continuous leaf/maxima lineage, and aggregate
  counter equality are checked for every published event.
- Repeat certificates are byte-identical. Stale identity, reserved field, and output
  alias failures preserve both outputs byte-for-byte.
- Windows MSVC: 266/266 tests pass.
- Linux Ubuntu 24.04/GCC 13.3: 267/267 tests pass.
- Focused ASan+UBSan with leak detection and halt-on-error: 2/2 tests pass.
- Independent installed-SDK consumers and metadata report ABI v224 on both systems.
- All 223 installed public headers match source on both systems.
- ABI v224 header SHA-256:
  `ED2E76C5364B5BD3C9349EE0279E4418A42F8AC6927954BDCDE27E33C109A8C0`.

Optimality beyond the registered horizons, universal policy dominance, exact
convergence, exact reachability, real-world containment, calibration, feedback,
collision freedom, hardware approval, safety, deployment, runtime activity, and
execution authority remain false.
