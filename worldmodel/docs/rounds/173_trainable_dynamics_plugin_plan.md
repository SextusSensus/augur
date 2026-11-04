# Round 173 — Trainable Dynamics Plugin Plan

## Hypothesis

A compact learned state-action transition model can be trained and exported as
a safe JSON checkpoint, then serve the frozen Round 172 runtime ABI without any
model-framework code inside the core runtime.

## Preregistered design

- Learn next object velocity, contact probability, and conditional impulse from
  structured SI-unit state/action rows; do not use pixels or video.
- Keep training, checkpoint loading, inference, runtime validation, planning,
  and command execution as separate authorities.
- Fit only declared training rows and estimate residual uncertainty only from a
  disjoint calibration split.
- Export finite weights, feature order, normalization-free dimensional
  semantics, support envelope, metrics, source hashes, and immutable run ID.
- Recursively generate nine-step ABI rollouts from the checkpoint. Abstain when
  the request is outside the learned support envelope.
- Use deterministic synthetic rows solely as an executable smoke test. They may
  prove mechanics and action conditioning, but not physical-world validity.

## Gates

The Gauntlet must test deterministic fitting, split isolation, checkpoint
integrity, action sensitivity, physical/virtual parity, out-of-support
abstention, malformed-checkpoint refusal, ABI compatibility, and zero command
or hardware authority. Full R154–R173 regression must remain green.
