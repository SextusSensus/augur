# Gauntlet Protocol

The gauntlet is the prompting and harness method for this project. It is not the
worldmodel. It is the discipline we use to make sure each build step actually
improves the worldmodel.

## Round Shape

Each round must include:

- a capability target,
- the reason this target matters,
- the contract or model behavior under test,
- the pass/fail bar,
- the expected failure mode,
- the implementation change,
- the evidence artifact,
- a critic note explaining what the round still does not prove.

## Prompting Pattern

Each round should be prompted in four roles:

1. Builder

The builder proposes the smallest useful change that advances the model.

2. Critic

The critic attacks the claim. It asks whether the harness can be gamed, whether
the implementation is too narrow, and whether the evidence proves the stated
capability.

3. Verifier

The verifier runs the harness and checks artifacts, logs, and source structure.

4. Integrator

The integrator updates docs, keeps contracts coherent, and rejects changes that
make the system harder to reason about.

These roles can be performed by one person or one agent, but the reasoning must
remain separate.

## Acceptance Rule

A round is accepted only when:

- the implementation maps to a requirement in the evaluation matrix,
- the harness directly tests that requirement,
- the harness includes at least one counterexample or failure case,
- the round passes without hard-coded answers,
- the source remains aligned with the core contracts,
- docs record what the round proves and what it does not prove.

## Rejection Rule

A round should be rejected if:

- it adds code without a clear capability target,
- it only proves that a demo works,
- it hides task-specific behavior behind a general name,
- it weakens physical or mathematical grounding,
- it ignores uncertainty or safety where they matter,
- it claims frontier progress without frontier-style evidence,
- it makes the worldmodel identity depend on a single downstream use case.

## Anti-Cheating Rules

Future harnesses should avoid:

- checking only final strings or labels,
- using one scripted path as proof of planning,
- using constants that only solve the harness scenario,
- testing only happy paths,
- skipping negative cases,
- passing because invalid state was silently ignored,
- treating adapter behavior as model intelligence.

## Evidence Artifacts

Each accepted round should produce:

- source changes,
- a harness or test,
- a machine-readable result artifact when useful,
- a round log,
- updated docs if the model contract or scope changed.

## Stop Conditions

The loop should stop and report the gap when:

- a harness fails,
- the next change would require a new design decision,
- the source no longer matches the documented contracts,
- the evidence is too weak to support the claimed capability,
- implementation pressure is causing slop.

Stopping is not failure. It is how the project avoids fake progress.
