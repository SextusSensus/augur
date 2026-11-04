# Round 588 training environment doctor: plan

Status: preregistered

## Objective

Capture an explicit host snapshot and deterministically decide whether a verified
learned or hybrid launch bundle meets Python, PyTorch, SafeTensors, deterministic
kernel, CPU, memory, disk, and device requirements before user confirmation.

## Gates and boundary

Snapshots and assessments are strict, content-addressed, independently inspectable,
and reproducible from the same inputs. Insufficient resources produce a useful
blocked report; malformed or tampered inputs fail closed. Both launch families pass
on the captured local environment. Assessment reads no rows into a model and makes
zero forward, backward, optimizer, or training calls. Readiness is not training
authorization, performance evidence, hardware safety, or deployment approval.
