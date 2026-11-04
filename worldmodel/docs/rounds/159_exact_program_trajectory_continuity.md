# Round 159: Exact Program Trajectory Continuity

Date: 2026-08-10  
Decision: accepted, 8/8 gates  
Training calls: 0

## Research question

Do depth-labelled canonical transitions form genuine recurrent programs, or are
they merely an unordered collection of individually valid records?

Round 159 introduces a continuous trajectory contract and a fixture in which
every post-state is the exact next pre-state.

## Trajectory contract

Dataset manifest `worldmodel-recursive-dataset-manifest/1.3` declares:

```text
depth start:       1
depth end:         9
ordering:          strict-contiguous
continuity:        exact-post-to-next-pre
invariant fields:  role, mechanism_fingerprint
```

For program \(p\) and depths \(d=1,\ldots,8\), readiness now requires

\[
s_{p,d}^{+}=s_{p,d+1}^{-}
\]

with exact equality for robot position, object position, and object velocity.
There is no numeric tolerance because the records are a serialized causal chain:
the next input must be the same stored quantity as the preceding output.

## Streaming state machine

The semantic validator maintains only the current program identity, role,
mechanism, depth, and last post-state, plus the previously required bounded
counters and identity sets. It rejects:

- a program that does not begin at depth one;
- a gap, duplicate depth, or reordered transition;
- a program that ends before depth nine;
- a program reopened after another program;
- duplicate record identity;
- a role or mechanism change inside a program; and
- any mismatch in the three recurrent state components.

The final program must also terminate at depth nine. Completed-program count
must equal unique-program count.

## Evidence

The accepted fixture contains:

- `42` programs;
- `9` transitions per program;
- `378` transitions total;
- `336` adjacent state equalities;
- `3` state components per equality; and
- maximum observed pre/post object speed of approximately `0.392326 m/s`
  against a declared `1.0 m/s` input envelope.

The Gauntlet additionally proves byte-identical portable reproduction after
source deletion and relocation. It rejects three exact state discontinuities,
four ordering/depth failures, three completeness/identity failures, two
within-program invariant failures, and one unsupported trajectory contract.

Readiness identity: `c42c009f6ad1f959`.

## Boundary and next proof

Accepted claim: the portable analytical fixture consists of complete,
strictly ordered nine-step recurrent programs with exact state continuity and
invariant role/mechanism metadata.

Not accepted: real-robot trajectory validity, arbitrary horizons, physical
accuracy of the analytical transition law, trained model behavior, predictive
evaluation, simulation eligibility, or hardware approval.

The next dataset boundary is causal split isolation. Program identifiers alone
can hide related or duplicated trajectories under different names. Round 160
should add an origin/group identity and prove that no causal group, initial-state
signature, or full trajectory digest crosses fit, calibration, and future-test
roles. This is necessary before a downstream training run can make honest
generalization or calibration claims.
