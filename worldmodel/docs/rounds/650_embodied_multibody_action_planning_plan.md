# Round 650 — Embodied Multibody Action Planning

Status: preregistered before execution on 2026-08-20.

## Purpose

Round 649 answers how a structured multibody world changes. Round 650 adds the
missing embodied decision layer: how typed, bounded body actions enter those
dynamics, create causal alternatives, and support safe goal-conditioned choices.
The work remains non-visual and hardware-neutral.

## Frozen gates

1. Dimensioned actuator identities and action-to-generalized-force injection.
2. Action-conditioned candidate geometry and continuous event timing.
3. Action-conditioned coupled contact response and state transition.
4. Matched-state causal branches and action-effect attribution.
5. Dimensioned goal, task cost, and physical constraint evaluation.
6. Uncertainty-robust minimax action selection with abstention.
7. Receding-horizon feedback with fresh-state replanning.
8. Canonical-to-embodiment action mapping and limit preservation.
9. Unified zero-code state-to-action reasoning provider.
10. Clean packaging, installed parity, and complete regression seal.

Each scientific gate must pass 16 frozen checks. Gate 10 must replay every prior
gate, preserve the Round 649 seal, and pass the complete registered suite.

## Truth boundary

Repository actions are analytical commands evaluated against repository fixtures.
They are not robot commands, hardware dispatch, safety approval, deployment
approval, trained policy evidence, or physical execution authority. Overall product
completion remains 94.40% unless separately governed evidence closes a scored gap.
