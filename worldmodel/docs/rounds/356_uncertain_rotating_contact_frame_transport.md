# Round 356: uncertain rotating contact-frame transport

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-356-uncertain-rotating-contact-frame-transport.json`.

## Frame enclosure

ABI v26 converts capture-frame velocity boxes to an authoritative requested horizon
contact frame. The project convention is active local-to-world rotation. Thus the
exact local coordinate change is $R_{C_1C_0}=R_{WC_1}^{T}R_{WC_0}$.

For nominal transform $\widehat R$, angular error $\theta$, capture box center $c$ and
radius $r$, the nominal interval is centered at $\widehat Rc$ with component radius
$|\widehat R|r$. ABI v26 adds

$$\delta=2\sin(\theta/2)\sqrt{\sum_j\max(|x^-_j|,|x^+_j|)^2}$$

to every component. This soundly boxes the norm-bounded rotation error, while
deliberately discarding correlations. Signed gap is retained only under an explicit
same-physical-normal declaration.

## Evidence

An independent NumPy reference matches the native box. All capture-box corners under
sampled Rodrigues perturbations on five axes and five angular fractions remain inside
the certificate. Identity and 90-degree controls are exact. Increasing angular error
never shrinks intervals; nominal-only rotation fails the sampled uncertainty control.
The relative transform is invariant to a shared world-basis rotation because
$(QR_1)^T(QR_0)=R_1^TR_0$.

The zero-angle asynchronous fixture composes through ABI v25, v24, and v23 with
maximum physics residual approximately $9.203\times10^{-10}$. A near-threshold fixture
widens across the impact boundary and abstains. Missing, duplicate, non-$SO(3)$,
wrong-target, absent-normal, excessive-width, capacity, top-level alias, and deep alias
cases publish nothing. Solver, support, actuator, thermal, and source failures retain
rollback. Thirty-two replays are byte-identical and all 29 native ABI tests pass.

## Claim boundary

This establishes conservative coordinate transport under caller-declared nominal
rotations, angular error, and same-normal semantics. It does not establish orientation
truth, angular-bound truth, changing physical normals or gap geometry, point-velocity
terms from angular motion, correlated-set tightness, arbitrary nonlinear frame motion,
perception/calibration truth, WCET, hardware safety, deployment, or authority. The
overall project remains incomplete.
