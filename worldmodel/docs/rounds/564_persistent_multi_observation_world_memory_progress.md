# Round 564 persistent multi-observation world memory: progress

Status: sealed  
ABI: v227

## Result

ABI v227 composes validated ABI v196 structured observation ingress with the ABI
v226 physical-world state. It updates a durable, canonical entity/relation graph
across ticks while requiring association to be supplied explicitly by an external
adapter. The runtime does not infer identity from pixels or other raw sensor data.

## Implemented behavior

- Observed entities retain stable IDs and refresh their structured pose and twist.
- Previously known but unseen environmental entities move through bounded
  `occluded` and `hypothesized` states before declared retirement.
- The robot embodiment record persists when environmental evidence is absent and
  cannot be deleted through environmental evidence.
- Relations persist, age, refresh, or retire with their endpoints; dangling relation
  endpoints are rejected.
- Explicitly identified new entities and relations are inserted canonically.
- Evidence order does not change the certificate bytes.
- Conflicts, regressed ticks, duplicate evidence, stale prior identity, capacity
  overflow, frame mismatch, and output aliasing fail atomically.

## Verification evidence

- Windows MSVC `/W4 /WX` focused ABI v227 targets: **2/2 passed**.
- Windows Release repository regression: **272/272 passed**.
- Linux Ubuntu 24.04 / GCC 13.3 strict focused targets: **2/2 passed**.
- Linux repository regression: **273/273 passed**.
- Linux ASan+UBSan focused targets with leak and halt checks: **2/2 passed**.
- Independent installed-SDK consumers build and run on Windows and Linux and report
  ABI v227.
- Installed/source public-header parity: **226/226 headers identical**.
- ABI v227 public-header SHA-256:
  `954CF8CE50F5DE5D50CE819BB16A74B51113887032271AA2E1031536E09541F4`.

## Claim boundary

This round proves deterministic structured memory lifecycle behavior for explicitly
associated evidence. It does not prove perception, learned association, calibrated
object permanence, environment completeness, prediction accuracy, planning, policy,
controller behavior, collision freedom, safety, hardware approval, deployment, or
execution authority.

Machine-readable evidence is in
`data/round-564-persistent-world-memory.json`.

