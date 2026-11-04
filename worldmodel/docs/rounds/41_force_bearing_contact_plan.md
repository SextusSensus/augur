# Round 41 Force-Bearing Contact Target Plan

Date preregistered: 2026-08-09  
Status: **preregistered before Round 41 implementation or relabel inspection**

## Question

Does a fixed force-bearing definition resolve Round 40's geometric-contact
ambiguity while preserving balanced, intervention-sensitive targets?

## Frozen target

Regenerate the exact Round 40 dataset and verify its digest. Define:

- `geometric_contact = simulator contact.occurred`;
- `force_bearing_contact = future_normal_impulse >= 1e-6 N s`;
- `geometric_only_contact = geometric_contact and not force_bearing_contact`.

The `1e-6 N s` threshold is frozen before inspecting relabeled results. It is
above exact zero but far below the observed chase-family mean impulse near
`0.15 N s`. No trajectories, commands, roles, or targets are regenerated
differently from Round 40.

## Frozen gates

1. exact Round 40 dataset digest, episode count, roles, traces, actions, and
   Round 40 evidence identity;
2. immutable target artifact binds threshold, unit, inequality, source dataset,
   and semantic version;
3. force-bearing prevalence in every role lies between 20% and 80%;
4. every role has both force-bearing and non-force-bearing examples for at least
   three friction levels;
5. fast chase force-bearing rate exceeds retract by at least 60 percentage
   points in every role;
6. force-bearing labels imply impulse at least threshold, negative labels imply
   impulse below threshold, and no geometric-false episode is force-bearing;
7. at least one geometric-only event exists, empirically demonstrating why the
   semantic split is necessary;
8. pre-forecast traces remain identical within all matched groups and inputs
   contain no force-bearing label, geometric label, future impulse, friction, or
   descriptor;
9. invalid thresholds, units, inequalities, changed dataset identity, target
   injection, and nonfinite impulse are refused;
10. artifact, labels, metrics, refusals, and evidence reproduce byte-identically
    in another process while Round 40 remains unchanged.

## Decision after the round

Only a passing result justifies training calibrated force-bearing occurrence and
impulse models. Geometric contact may be modeled later as a separate topological
event.

## Planned artifacts

- `src/force_contact.py`;
- `configs/round41_force_bearing_contact.json`;
- `experiments/41_force_bearing_contact_harness.py`;
- `data/round-41-force-bearing-contact.json`;
- `docs/rounds/41_force_bearing_contact.md`.
