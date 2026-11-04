# Round 533 progress: structured observation to persistent world state

## Sealed result

ABI v196 adds a modality-independent ingress from company-owned perception,
simulator, robot, or virtual-environment adapters into the existing ABI v127
physical-state snapshot. Sources declare adapter, schema, canonical frame, clock,
calibration, provenance, sealing identity, minimum sequence, and maximum age.
Required channels declare physical semantics and a nonnegative drift bound.

For each channel, current observed intervals are fused by exact intersection. A
disjoint intersection is exposed as a conflict and causes abstention; evidence is
never silently averaged. In the absence of current observations, an exact-lineage
prior snapshot may be persisted only within the request age bound, with its interval
widened by the declared drift per tick. Otherwise the channel is explicitly missing
and the result abstains. Receipts distinguish observed, persisted, missing, and
conflicting channels.

Output channels and content identities are canonical under permutations of source
and observation records. Robot and virtual embodiments use the same function and
state vocabulary. The ABI accepts an empty observation set without a dummy pointer,
uses fixed caller-owned storage, performs no allocation or network access, and grants
no controller, hardware, safety, or execution authority.

The caller advances each source's `minimum_sequence` between calls; this stateless
layer validates the supplied floor but does not maintain a hidden sequence database.
Object orientation uses four dimensionless quaternion components, exactly matching
the inherited ABI v127 vocabulary; joint position and velocity channels support both
revolute and prismatic units. Perception adapters—not this ingress—remain responsible for
discovering entities and converting images, lidar, audio, or other modalities into
calibrated structured observations.

## Verification evidence

- strict C17 layout consumer and C++17 integration harness pass on MSVC and GCC;
- robot and virtual scenarios both produce complete canonical snapshots;
- a deliberately non-ID-sorted mixed joint/object/contact snapshot passes the actual
  ABI v127 binder, and two such bound observations produce a valid ABI v128
  action-conditioned transition sample and ABI v129 interval prediction;
- reversed source and observation order produces a byte-identical snapshot;
- multi-source interval conflict produces explicit conflict abstention;
- exact-lineage bounded persistence widens intervals by drift times tick age;
- missing required state produces explicit missing abstention;
- duplicate sources, stale sequence, frame mismatch, unit mismatch, capacity
  overflow, malformed prior state, and output aliasing are rejected while outputs
  remain unchanged;
- the complete Windows Release suite passes 203/203;
- the complete Ubuntu 24.04 strict GCC suite passes 204/204, including the two
  platform-specific authenticated `fexecve` integrations;
- independently configured install-tree C consumers compile, link, run, and report
  ABI v196 on Windows and Linux;
- all 195 installed public headers are byte-identical to source on both platforms.

## Claim boundary

This round proves deterministic bounded fusion for the exercised structured
observations and structural reachability into the existing one-step baseline. It
does not prove perception correctness, object discovery,
environment completeness, learned estimation, causal identification, physical
accuracy, generalization, safety, deployment approval, or execution authority. It
does not process or generate images, video, or 3D worlds.
