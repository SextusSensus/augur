# Round 642 — Single-Command Training Orchestration Plan

Status: frozen before implementation  
Predecessor: sealed Round 641  
Overall completion at entry: 94.40%

## Motivation

Round 641 implements and seals the platform-owned authorization, dataset intake,
sampler, optimizer step, checkpoint, validation selection, post-freeze evaluation,
signed export, and independent component audit. A post-seal filesystem and install-tree
audit nevertheless finds no `run_platform_owned_training_job.py`. The Round 640
`RUN.txt` still names that absent command.

This means the components are executable individually, but a company cannot yet run
the promised full lifecycle through one installed entry point. Round 642 closes that
integration gap instead of treating component availability as end-user orchestration.

## Ten gates

1. Freeze one strict job document and implement the named installed command with a
   side-effect-free, actionable preflight.
2. Execute the lifecycle through an atomic, hash-chained stage state machine that
   cannot skip, reorder, or silently repeat stages.
3. Run the authorized number of real optimizer steps over whole causal groups, with
   bounded gradients and explicit authentic-versus-probe accounting.
4. Commit periodic checkpoints and resume the whole job exactly after interruption,
   including optimizer, scheduler, sampler, RNG, and lifecycle state.
5. Evaluate immutable checkpoints on validation only and apply the frozen early-stop
   policy without calibration or test leakage.
6. Freeze selection, calibrate once, commit blind predictions, open targets once, and
   compute final metrics without post-test mutation.
7. Produce the signed SafeTensors/JSON inference export and an honest terminal status
   that cannot self-promote to deployment readiness.
8. Prove crash recovery, atomic output, idempotent replay, audit-log integrity, and
   fail-closed behavior under payload, lineage, and authority substitution.
9. Independently execute the one-command journey from a clean installed tree with zero
   user code and separately report implementation acceptance versus missing authentic
   external evidence.
10. Replay all focused evidence, verify source/install parity, run a strict build, and
    pass the complete registered regression suite.

## Boundaries

Repository fixtures may prove orchestration, mathematical execution, recovery, and
serialization. They may not be labeled authentic external training, independent
learned-quality evidence, production signing, hardware validation, deployment, or
physical actuation. The runner must stop before optimizer execution unless the exact
dataset bytes and explicit user authorization are valid.
