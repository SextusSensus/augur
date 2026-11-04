# Round 136 Plan: Reflection-Paired Program-Conditional Uncertainty

Date: 2026-08-09  
Status: preregistered before implementation

## Hypothesis

Round 135 fails because one global envelope mixes passive and contact-rich
action programs. Source-calibrated radii conditioned on the known future action
program can cover heteroskedastic outcomes without reading solver identity,
goals, rewards, or realized contact.

## Model

- Preserve the Round 131 point model bit-for-bit.
- Calibrate one five-coordinate conformal radius vector for each orbit of the
  Round 130 reflection map.
- Pool a program and its exact reflected partner before calibration; self-mirror
  programs form singleton orbits.
- Couple x/y displacement radii and vx/vy velocity radii within every orbit.
- At inference, dispatch only from the exact ten-action program tuple. Reject
  unknown, shortened, or ambiguous programs.
- Solver configuration is not an inference input.

## Frozen protocol

Reuse the complete Round 135 factorial population and source/transfer split.
Use only the 10,800 source rows to calibrate at target `0.90`. Open the 6,480
transfer rows once after every orbit artifact is frozen. Retain pooled transfer
coverage `>=0.90`, worst-solver minimum coordinate coverage `>=0.85`, exact
point/set reflection, interval-width bounds, and all isolation gates.

## Required reporting

- coverage and width per orbit, individual program, solver, friction, and
  observable action/contact-potential class;
- comparison with Round 135 global intervals and zero-width points;
- source calibration cases and finite-sample rank per orbit;
- worst transfer subgroup and whether any failure remains concentrated by
  friction after action heteroskedasticity is removed.

## Decision rule

Accept only if all frozen authorities pass without transfer adjustment. If
high-friction transfer still fails, the next model may condition scale on a
source-learned observable episode/contact-risk feature, but may not condition on
simulator identity or realized outcome.
