# Round 319 preregistration: sensor-derived angular-jerk episode maxima

Round 318 calibrates supplied episode maxima exactly. Round 319 must derive those
maxima from timestamped orientation observations without differentiating across
occlusion gaps.

Implement local cubic regression in the tangent space of `SO(3)`. For each
contiguous observation segment, select a center orientation, map nearby rotations
with the logarithm map, fit the rotation vector against actual relative time, and
extract the cubic coefficient as angular jerk. Require a minimum time span,
minimum sample count, full-rank time design, and rotations below the logarithm
chart boundary. Propagate a declared orientation-noise bound through the linear
fit to produce an upper jerk score rather than treating the point derivative as
exact. Quantize the conservative episode maximum upward into Round 318 units.

The sealed harness must test:

1. analytic constant positive/negative cubic rotation laws and zero-jerk reduction;
2. irregular timestamps without assuming a fixed sample period;
3. global-frame covariance of vector estimates and invariance of norm scores;
4. bounded orientation noise covered by the propagated jerk upper score;
5. segmentation at missed observations, with no derivative window crossing a gap;
6. rejection/abstention for short, rank-deficient, nonmonotone, or chart-invalid data;
7. exact upward integer quantization and unchanged Round 318 calibration dispatch;
8. replay, permutation semantics where applicable, source/data hashes, finite
   work, and non-granting authority.

Passing may establish synthetic sensor-derived conservative jerk maxima under the
declared bounded-noise observation model. It cannot establish real sensor-noise
bounds, partial-view orientation quality, deployment exchangeability, hardware
safety, or authority.

