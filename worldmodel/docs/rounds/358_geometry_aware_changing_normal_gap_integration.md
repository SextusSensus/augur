# Round 358: geometry-aware changing-normal gap integration

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-358-geometry-aware-changing-normal-gap-integration.json`; the native
package passes **31/31** tests.

## Scientific result

ABI v25 already advances gap using horizon-frame point velocity component
$V_{p,z}$. ABI v27 certifies the geometric rate

$$\dot G_{geo}=N^TV_p+\dot N^TD.$$

ABI v28 therefore integrates only the residual

$$Q=\dot G_{geo}-V_{p,z},\qquad G_{28}=G_{25}+Q\Delta t,$$

under an explicit caller declaration that one interval encloses $Q$ over the complete
elapsed interval. Integrating the full geometric rate again is a demonstrated negative
control because it double-counts point velocity.

The exact symbolic case $N=e_z,\dot N=0$ reduces to $Q=0$ without dependency widening
and reproduces ABI v25 byte-for-value at the corrected-gap layer. Nonzero
$\dot N^TD$ remains when point velocity is zero. Clock endpoints, residual endpoints,
capture-gap endpoints, subdivision, threshold abstention, declaration permutation,
rotational covariance, malformed inputs, aliases, and 32 byte replays all pass.

## Transaction and authority

ABI v28 byte-replays the supplied ABI-v27 certificate, corrects only private copies of
ABI-v25 transported records, and calls ABI v24. It publishes no fused result when
hybrid corners disagree. The interface is proposal-only, allocation-free, and grants
no runtime, hardware, or execution authority.

## Claim boundary

This establishes conservative first-order integration of a **declared constant
residual-rate enclosure**. It does not establish that the declaration, normals,
geometry, displacement, velocities, clocks, or calibration are physically true. It
does not cover varying residual rate, event localization, correlated-set tightness,
perception, WCET, deployment, hardware safety, or execution authority. The overall
project remains incomplete.
