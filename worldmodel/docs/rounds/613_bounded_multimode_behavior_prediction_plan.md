# Round 613 plan: bounded multi-mode physical behavior prediction

Status: sealed on 2026-08-17; preregistered before implementation  
Target ABI: v258

## Objective

Convert each active ABI v257 structured track into a bounded set of physically
interpretable short-horizon motion alternatives, then evaluate robot actions across
those alternatives. This adds behavior prediction to persistent environment
understanding without video generation, world rendering, learned intent labels, or
unsupported probabilities.

## Preregistered model

For current center \(p_0\), velocity \(v_0\), horizon \(T\), declared acceleration
bound \(a_{max}\), and turn-rate bound \(\omega_{max}\), ABI v258 will expose at
least these deterministic hypotheses when their preconditions hold:

1. **coast:** \(p(T)=p_0+Tv_0,\;v(T)=v_0\);
2. **bounded brake:** \(v(t)=\max(1-a t/\|v_0\|,0)v_0\), with position integrated
   exactly and no artificial velocity reversal;
3. **left/right turn:** constant-speed rotation of velocity about the declared unit
   up-axis using Rodrigues rotation, with the corresponding exact circular-arc
   position integral.

Every hypothesis carries its mode identity, parent identity-history lineage,
structured evidence identity, validity interval, state covariance/enclosure, and a
time-indexed obstacle representation usable by the existing collision and
execute/wait/replan layers. Mode weights are not probabilities. No single mode may
be silently selected as intent truth.

## Gates

1. Stationary, constant-velocity, braking-to-rest, and left/right turning analytical
   fixtures match closed-form terminal position and velocity.
2. Speed remains nonnegative; braking cannot reverse direction; turn modes preserve
   speed; zero speed or zero turn rate reduces exactly to the appropriate simpler
   mode.
3. Larger acceleration, turn-rate, state uncertainty, or horizon cannot strengthen
   downstream collision or execution claims.
4. Every active ABI v257 history expands independently; stale and retired histories
   cannot produce fresh observed authority, and ambiguous identities remain crossed
   with behavior alternatives.
5. The complete alternative set drives the existing causal start-time and robust
   identity-decision layers; disagreement yields wait/replan rather than arbitrary
   mode selection.
6. Parent/mode order, common time translation, translation, and proper rigid-frame
   rotations (including the declared up-axis) preserve semantic results.
7. Invalid units, non-unit axes, negative bounds, stale horizons, capacity overflow,
   lineage mismatch, nested-certificate tampering, NaNs, and aliases fail atomically.
8. Strict build, C layout, installed exported-symbol consumer, metadata, header
   parity, predecessor tests, and full regression tests pass.

## Claim boundary

This round will establish an analytical bounded behavior-hypothesis interface. It
will not establish learned intent, calibrated behavioral probabilities, social
reasoning, raw perception, long-horizon human prediction, collision safety,
controller authority, real-time performance, hardware validation, or execution.
