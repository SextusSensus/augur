# Round 328 preregistration: native bounded-jerk safety kernel

Round 327 loads native configuration but still relies on the Python research
implementation for rotating-ellipsoid safety. Port the finite-geometry kernel to
C++17 without porting planners or granting command authority.

The kernel must accept fixed-capacity robot segment, obstacle ellipsoid, angular
velocity/acceleration, covariance radii, calibrated jerk bound, horizon, slice
count, confidence, and safety margin. It must compute nominal midpoint
orientation, local slice-motion inflation, `J_max t^3/6` reachable angle,
Hausdorff extent inflation, and exact segment/ellipsoid quadratic minimum. Output
is a per-slice certificate and a safe/unsafe proposal filter only.

The sealed harness must test:

1. numerical parity with Python Round 316 across zero jerk, positive/negative
   jerk bounds, covariance, static, rotating, and accelerated fixtures;
2. identical safe/unsafe decisions and bounded margin error;
3. frame covariance and exact zero-bound reduction;
4. malformed/nonfinite/negative inputs and overflow-safe slice limits;
5. fixed-capacity, allocation-free evaluation after initialization;
6. warning-clean deterministic native builds and repeated timing distribution;
7. direct consumption of the Round 327 configuration bound;
8. proposal-only, hardware-false, execution-false authority.

Passing may establish a native reference implementation of the declared finite-
horizon bounded-jerk geometry. It cannot establish planner parity, ROS2/DDS
integration, hard worst-case execution time, hardware safety, deployment approval,
or authority.

