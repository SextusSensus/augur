# Round 357 preregistration: bounded moving-frame contact-point kinematics

## Motivation

ABI v26 changes coordinates between contact frames but deliberately omits physical
motion of the frame origin and contact point. For a point with lever arm $r$ from a
moving frame origin and angular velocity $\omega$, rigid-body kinematics contributes
$\omega\times r$. Coordinate rotation and physical point motion are distinct maps and
must not be merged by relabeling components.

## Declared horizon-frame quantities

ABI v27 receives, for each sensor/calibration/contact identity, closed axis-aligned
intervals expressed in the authoritative ABI-v26 horizon contact frame:

$$
\Omega=[\omega^-,\omega^+],\quad
L=[r^-,r^+],\quad
U=[u^-,u^+].
$$

$U$ is the translation velocity of the moving frame origin relative to the reference
frame used by the capture record. The corrected physical contact-point velocity box is

$$
V_p=V_{26}\oplus U\oplus(\Omega\times L).
$$

The sign convention is explicit: $r$ points from moving origin to contact point, and
$U$ is moving-origin velocity minus reference-origin velocity. Reversing either
identity requires negating the corresponding declaration; ABI v27 does not infer it.

The operation order is normative:

$$
\text{capture record}\xrightarrow{\text{v26 pure frame enclosure}}
V_{26}\xrightarrow{U+\Omega\times L}V_p
\xrightarrow{\text{v25 temporal transport}}\text{v24 fusion}.
$$

ABI v27 must not correct capture-frame components with horizon-frame kinematics and
then rotate them, and must not invoke the current end-to-end v26 transaction before
the point correction. Implementation therefore requires factoring v26's pure rotation
enclosure from its existing rotate-and-fuse wrapper while preserving the wrapper's
sealed behavior and ABI.

## Bilinear interval cross product

For scalar intervals $A,B$, define their exact product hull

$$
A\otimes B=[\min(a^-b^-,a^-b^+,a^+b^-,a^+b^+),
             \max(a^-b^-,a^-b^+,a^+b^-,a^+b^+)].
$$

Then

$$
(\Omega\times L)_0=(\Omega_1\otimes L_2)\ominus(\Omega_2\otimes L_1),
$$

with cyclic permutations and interval subtraction
$A\ominus B=[a^- - b^+,a^+ - b^-]$. This is a sound axis-aligned enclosure. It is
generally not the minimal joint hull because repeated uncertain components are treated
independently across output axes; no correlation or tightness claim is made.

## Gap-rate boundary

ABI v26 retained signed gap only under a same-physical-normal declaration. ABI v27
permits a changing normal only when it receives a horizon-frame normal box $N$ and a
declared point-to-surface displacement box $D$. The geometric identity is

$$
g=n^{\mathsf T}d,\qquad
\dot g=n^{\mathsf T}v_p+\dot n^{\mathsf T}d.
$$

Round 357 will implement only the rate correction when all of $N$, $\dot N$, $D$, and
$V_p$ are supplied. The dot products use interval products and sums. The resulting
$\dot G$ does not by itself update gap over latency—that remains ABI v25's temporal
model. To avoid double counting, v27 either:

1. uses `same_physical_normal=1`, sets $\dot N=0$, preserves ABI-v26 gap, and corrects
   velocity by $U+\Omega\times L$; or
2. emits a bounded gap-rate certificate for a future geometry-aware temporal adapter
   but does not publish ABI-v25/v24 input yet.

Thus the initially composable v27 path is same-normal point velocity. Changing-normal
gap evolution remains certificate-only, not silently approximated as normal velocity.

## ABI-v27 requirements

- unique identity-matched point-kinematic declaration per ABI-v26 record;
- exact authoritative horizon frame and units for angular velocity, length, and linear
  velocity;
- finite ordered boxes for $\Omega,L,U$ and, when requested, $N,\dot N,D$;
- exact interval bilinear products, subtraction, dot sums, and explicit sign convention;
- composable publication only for same-normal declarations; changing-normal results
  are certificate-only and must abstain from downstream fusion;
- fixed caller-owned buffers, no heap, no partial publication, complete deep alias
  rejection, proposal-only and all authority flags false.

## Sealed gates

1. independent exhaustive corner reference for $U+\Omega\times L$ equals or is
   enclosed by the native interval on all axes;
2. zero $\Omega$, zero $L$, and zero $U$ reductions; right-hand-rule sign controls
   $e_z\times e_x=e_y$ and operand reversal negates the correction;
3. exact point-velocity fixtures compose through ABI v26/v25/v24/v23 with frame,
   sign, transform, and evidence identities retained;
4. widening any $\Omega,L,U$ box never shrinks corrected velocity; zero vector factors
   produce exactly zero cross-product width;
5. naive componentwise multiplication and omission of $\omega\times r$ each fail a
   non-axis-aligned negative control;
6. point correction or uncertainty crossing an ABI-v16 hybrid threshold abstains;
7. independent exhaustive corner reference for
   $N^TV_p+\dot N^TD$ is enclosed, while changing-normal mode remains certificate-only;
8. missing/duplicate/wrong-sign-role/wrong-frame/unit/nonfinite/order/capacity and
   top-level/deep aliases fail without publication; inherited temporal/calibration
   failures remain no-write;
9. declaration/record/transform/model/calibration permutation and common world-basis
   rotation preserve identity-keyed physical results within declared tolerance;
10. inherited physical rollback, byte replay, allocation-free warning-clean C17 ABI
    v27, ABI v1-v26 package integrity, empirical timing, and nongranting authority.

## Claim boundary

Passing may establish conservative finite-box contact-point velocity and gap-rate
kinematics under caller-declared horizon-frame intervals, plus same-normal composition
through the sealed pipeline. It cannot establish angular velocity, lever arm, origin
velocity, surface normal, displacement, geometry, or sign-role truth; changing-normal
gap integration; correlated-set tightness; deformable contact; perception/calibration
truth; WCET; hardware safety; deployment; or execution authority.
