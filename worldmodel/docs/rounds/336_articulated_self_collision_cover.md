# Round 336: articulated self-collision cover

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is `data/round-336-articulated-self-collision-cover.json`.

## Result and evidence

ABI v6 generates the full nested joint-motion cover and compares spheres from
different enabled links only when their temporal cells overlap. It reports signed
separation, stable link/sphere witnesses, overlap interval, cover size, enabled
link-pair count, and exact evaluated sphere-pair work. Collision exemptions are
canonical unordered stable-ID pairs and must reference known distinct links.

Four folding/crossing, branched, reversal, exemption, and boundary fixtures match
an independent Python pair enumerator with exactly zero separation error. Link
storage permutation and global-frame covariance preserve decisions and witnesses;
frame error is zero. Nested refinement never reverses unsafe to safe. Six null,
reversed/unknown/duplicate exemption, non-finite geometry, and alias vectors fail
without modifying outputs.

At five links and cover level 3, `425` cover spheres produce `18,390` temporally
overlapping checks across six enabled link pairs. Sampled generation/filter time
is `419.05 us` median and `579.262 us` p99. This is empirical, not WCET.

## Conservative limitation

The deliberately separated fixture remains unsafe because retained coarse cover
spheres overlap. This is a disclosed false positive, not a false negative. The
round establishes conservative rejection, not completeness or low abstention.

## Claim boundary

This establishes conservative self-collision rejection for declared linear joint
paths and explicit collision matrices. It does not establish arbitrary controller
paths, dynamics, deformable bodies, perception, ROS2/DDS, hard WCET, hardware
safety, deployment approval, or authority.
