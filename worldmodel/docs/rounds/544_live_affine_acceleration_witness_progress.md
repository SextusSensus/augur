# Round 544 live affine acceleration witness: sealed evidence

Round 544 is sealed. ABI v207 converts every direct ABI v203 position or velocity
reachability result into an explicit affine function of the measured initial state.
For position targets it publishes `a = -2p/T^2 - 2v/T + 2q/T^2`; for velocity targets
it publishes `a = -v/T + q/T`. Substitution reaches the requested terminal quantity,
and exact interval images reproduce ABI v203 acceleration bounds within the sealed
binary64 reassociation tolerance.

The harness covers position and velocity equations, robot and virtual targets, full
interval extrema, 10,000 deterministic interior-state substitutions, altered interval
claims, stale lineage, output aliasing, and byte determinism. It preserves proposal-
only status and withholds continuous-feedback, inverse-dynamics, actuator,
calibration, collision, controller, hardware, safety, deployment, and execution
authority.

Verification passes 231/231 tests on Windows and 232/232 tests under GCC 13.3 on
Ubuntu 24.04. Fresh installed-package consumers report ABI v207 on both platforms;
all 206 installed public headers match source byte-for-byte. The ABI v207 header
SHA-256 is `252BD7C01989DF0EEE76CA195BF62F78A425562DEF3677A0D9FC8B34AE9CE1E5`.
