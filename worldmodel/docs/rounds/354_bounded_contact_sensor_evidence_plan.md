# Round 354 preregistration: bounded contact-sensor evidence

## Motivation

Round 353 time-aligns resources when the caller supplies exact horizon compliant-
contact inputs. Robotics deployments instead receive imperfect and sometimes missing
contact kinematics. Round 354 adds a narrow evidence boundary between already-
calibrated typed sensor records and ABI-v18 contact inputs. It does not process images,
point clouds, force waveforms, or raw device packets.

## Evidence model

Each record identifies observation, sensor, calibration, contact, contact frame, and
timestamp. It supplies closed intervals for signed gap and the three contact-frame
relative-velocity components, plus visibility and validity flags. Bounds are finite,
ordered, and unit-bearing.

For contact $c$, every required sensor $m$ contributes intervals

$$
G_{c,m}=[g^-_{c,m},g^+_{c,m}],\qquad
V^k_{c,m}=[v^{k,-}_{c,m},v^{k,+}_{c,m}].
$$

Cross-sensor fusion is interval intersection:

$$
G_c=\bigcap_m G_{c,m},\qquad V_c^k=\bigcap_m V^k_{c,m}.
$$

Empty intersections are conflicts and commit nothing. Occluded, invalid, stale,
future, unknown-calibration, wrong-frame, missing, or duplicate records abstain. The
representative ABI-v18 input uses interval midpoints only after the complete interval
certificate passes; midpoint is a deterministic adapter value, not a posterior mean.

## Mode-safe interval rule

The fused gap/velocity box must imply one determinate contact mode under the declared
ABI-v16 policy. ABI v24 evaluates all interval corners and requires the same
instantaneous mode at every corner. Impact stick/slip classification uses each
contact's declared ABI-v16 effective masses, restitution, and friction template.
Support eligibility is a history-dependent post-resolution property and is proved
only by the downstream ABI-v23 composition gate. If the box crosses separation, impact,
stick/slip, or support thresholds, the result is ambiguous and no ABI-v18 input is
published. This is a conservative finite-box corner proof for the existing threshold
classifier, not general interval dynamics.

## Calibration registry

The request supplies a finite registry of trusted calibration identities paired with
sensor identities, contact frames, validity intervals, and maximum certified gap and
velocity half-widths. Records outside those declared bounds or validity intervals are
unsupported. Registry membership establishes only caller-declared provenance; ABI v24
does not verify laboratory calibration quality, signatures, device authenticity, or
ongoing sensor health.

## ABI-v24 requirements

- at most 8 contacts, 4 sensors per contact, and 32 calibration entries;
- exact stable identities, frames, units, timestamps, visibility, and cardinalities;
- interval intersection and deterministic midpoint publication;
- full-corner mode consistency using unchanged ABI-v16 threshold semantics;
- optional direct adapter into ABI-v23 only after every contact passes;
- fixed caller-owned buffers, no heap, no partial contact publication;
- full output/input overlap rejection and malformed-contract no-write behavior;
- proposal-only, runtime-false, hardware-false, execution-false authority.

## Sealed gates

1. independent scalar interval-intersection and midpoint reference;
2. two-sensor consistent evidence publishes exact ABI-v18 inputs;
3. disjoint cross-sensor intervals conflict and publish nothing;
4. gap/velocity interval crossing each relevant hybrid threshold abstains;
5. occlusion, invalidity, stale/future time, unknown/expired calibration, excessive
   certified width, missing/duplicate sensor/contact evidence abstain;
6. sensor, contact, calibration, and record permutation invariance;
7. accepted evidence composes through ABI-v23 with exact fused-input provenance and
   atomic resource commit;
8. downstream solver/support/contact/actuator/thermal/source failure commits nothing;
9. identity/frame/unit/time/nonfinite/capacity/alias malformed contracts fail without
   writing any output;
10. byte-deterministic replay, allocation-free warning-clean C17 ABI v24, ABI v1-v23
    package integrity, empirical timing disclosure, and nongranting authority.

## Claim boundary

Passing may establish deterministic consistency and conservative mode-safe adaptation
for finite caller-declared interval records and calibration registry entries. It cannot
establish raw perception, sensor calibration truth, device authenticity, probabilistic
fusion, statistical confidence, independence, optimal estimation, arbitrary nonlinear
interval completeness, asynchronous fusion, hardware safety, WCET, deployment, or
execution authority.
