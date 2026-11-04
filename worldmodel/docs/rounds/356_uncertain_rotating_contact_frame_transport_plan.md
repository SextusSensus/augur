# Round 356 preregistration: uncertain rotating contact-frame transport

## Motivation and convention

ABI v25 transports vector components only when capture and horizon contact-frame
identities are equal. A rotating contact basis makes componentwise fusion invalid even
when the underlying physical vector is unchanged. Existing native geometry uses
`contact_to_world` as an active local-to-world matrix: for local vector $x$,
$x_W=R_{WC}x_C$. Round 356 preserves that convention explicitly.

For capture frame $C_0$ and horizon frame $C_1$, the exact coordinate change is

$$
x_{C_1}=R_{C_1C_0}x_{C_0},\qquad
R_{C_1C_0}=R_{WC_1}^{\mathsf T}R_{WC_0}.
$$

ABI v26 accepts a caller-declared nominal $\widehat R_{C_1C_0}\in SO(3)$ and angular
error bound $\theta\in[0,\pi]$ such that the true coordinate-change rotation $R$
satisfies geodesic distance $d_{SO(3)}(R,\widehat R)\leq\theta$. It does not estimate
either rotation.

## Sound box enclosure

For capture-frame velocity box $X=[x^-,x^+]$, define center and radius

$$c=\tfrac12(x^-+x^+),\qquad r=\tfrac12(x^+-x^-).$$

The nominal rotated box has component center $\widehat Rc$ and radius
$|\widehat R|r$. For any admissible true rotation,

$$
\|(R-\widehat R)x\|_2
\leq 2\sin(\theta/2)\|x\|_2.
$$

Let

$$
M_X=\sqrt{\sum_j\max(|x^-_j|,|x^+_j|)^2},\qquad
\delta_X=2\sin(\theta/2)M_X.
$$

Then each horizon component is conservatively enclosed by

$$
Y_i=[(\widehat Rc)_i-(|\widehat R|r)_i-\delta_X,
     (\widehat Rc)_i+(|\widehat R|r)_i+\delta_X].
$$

This deliberately converts the shared norm ball into an axis-aligned box. It is sound
but generally loose and does not claim minimal interval hulls or preserve correlations.

## Gap, acceleration, and frame semantics

Signed gap is a scalar geometric separation along the contact normal and is invariant
under a coordinate relabel only when capture and horizon frames describe the same
physical contact normal. ABI v26 therefore requires a declared same-normal contract.
If the contact normal itself changes physically, simple coordinate rotation is
insufficient and the adapter abstains; geometry must provide a new bounded gap model.

ABI v26 first encloses capture velocity in the horizon contact frame. It then calls
ABI v25, whose acceleration bounds are explicitly expressed in that horizon frame.
The cloned record and calibration identity are rebound to the declared horizon frame
only inside the atomic transaction. Calibration-width checks apply after both rotation
and temporal transport. No source calibration is asserted to certify a different
frame merely because its identifier is retained; the frame-transport declaration is
a separate caller-owned evidence object and both identities appear in the certificate.

## ABI-v26 requirements

- one unique transform declaration per sensor/calibration/contact record;
- nonzero distinct capture/horizon frame identities or exact identity rotation when
  they are equal;
- finite near-orthonormal right-handed nominal matrices with explicit tolerance;
- finite $0\leq\theta\leq\pi$, same-normal declaration, and horizon-frame acceleration;
- conservative center-radius plus angular-remainder enclosure before ABI-v25;
- no endpoint-only rotation, hidden frame relabel, partial publication, heap use, or
  output/input overlap;
- proposal-only, runtime-false, hardware-false, execution-false authority.

## Sealed gates

1. independent center-radius reference equals the native nominal box and contains
   exhaustive capture-box corners under sampled admissible axis-angle perturbations;
2. identity and exact zero-angle rotations reduce exactly to the expected coordinate
   transform; a 90-degree basis change maps signed component fixtures correctly;
3. rotated asynchronous records compose through ABI v25, v24, and v23 with exact
   frame/transform provenance and atomic commit;
4. increasing angular error never shrinks any rotated or temporally transported
   interval; zero vector has exactly zero angular remainder;
5. an endpoint-only rotation and nominal-only rotation each fail a sampled uncertain-
   rotation negative control, while the certified enclosure contains it;
6. angular widening or temporal transport crossing a hybrid threshold abstains;
7. wrong/missing/duplicate transform, non-$SO(3)$ matrix, excessive orthogonality or
   determinant residual, wrong target frame, absent same-normal contract, calibration
   width, clock/age/arrival/watermark failures abstain or fail without publication;
8. record/transform/model/calibration permutation and a common rigid change of world
   basis preserve identity-keyed local results within declared numeric tolerance;
9. inherited ABI-v25/v24 and downstream solver/support/actuator/thermal/source failures,
   malformed/capacity, and top-level/deep aliases retain atomic no-write behavior;
10. byte-deterministic replay, allocation-free warning-clean C17 ABI v26, ABI v1-v25
    package integrity, empirical timing disclosure, and nongranting authority.

## Claim boundary

Passing may establish conservative coordinate transport of finite vector boxes under
caller-declared nominal rotations and geodesic angular-error bounds, followed by the
sealed temporal/contact/physical transactions. It cannot establish orientation or
angular-error truth, changing contact geometry, changing physical normal or gap,
angular-velocity-induced point kinematics, correlated-set tightness, arbitrary
nonlinear frame motion, perception/calibration truth, WCET, hardware safety,
deployment, or execution authority.
