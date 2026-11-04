# Milestone Checklist

This checklist tracks readiness and completion without pretending the model is
done before evidence exists.

Status values:

- `ready`: documentation or design is sufficient for the next step,
- `not-started`: no implementation evidence exists yet,
- `in-progress`: work exists but evidence is incomplete,
- `blocked`: progress needs a design decision or external dependency,
- `complete`: direct evidence proves the milestone.

## Current Status

| Milestone | Status | Evidence |
| --- | --- | --- |
| Project framing | ready | `01_project_foundation.md` |
| Build roadmap | ready | `02_build_roadmap.md` |
| Frontier reference bar | ready | `03_reference_bar.md` |
| Evaluation matrix | ready | `04_evaluation_matrix.md` |
| Core contract requirements | ready | `05_core_contracts.md` |
| Gauntlet protocol | ready | `06_gauntlet_protocol.md` |
| First implementation plan | ready | `07_first_implementation_plan.md` |
| Architecture decisions | ready | `09_architecture_decisions.md`, including ADR-004 Python for Round 1 |
| Glossary | ready | `10_glossary.md` |
| Source provenance | ready | `11_source_provenance.md` |
| Model requirements | ready | `12_model_requirements.md` |
| Traceability map | ready | `13_traceability_map.md` |
| Canonical scenarios | ready | `14_canonical_scenarios.md` |
| Metrics and baselines | ready | `15_metrics_and_baselines.md` |
| Minimum viable model slice | ready | `16_minimum_viable_model_slice.md` |
| Evidence ledger standard | ready | `17_evidence_ledger.md` |
| Design risk register | ready | `18_design_risk_register.md` |
| Architecture blueprint | ready | `19_architecture_blueprint.md` |
| Ready-to-code checklist | ready | `20_ready_to_code_checklist.md` |
| Round 1 gauntlet prompt | ready | `21_round_01_gauntlet_prompt.md` |
| Frontier comparison protocol | ready | `22_frontier_comparison_protocol.md` |
| Current state audit | ready | `23_current_state_audit.md` |
| Round 2 math/physics plan | ready | `24_round_02_math_physics_plan.md` |
| Round 3 planning plan | ready | `25_round_03_planning_counterfactual_plan.md` |
| Round 4 physical/virtual transfer plan | ready | `26_round_04_physical_virtual_transfer_plan.md` |
| Round 5 collaboration plan | ready | `27_round_05_collaboration_plan.md` |
| Round 6 frontier evaluation plan | ready | `28_round_06_frontier_evaluation_plan.md` |
| Implementation backlog | ready | `29_implementation_backlog.md` |
| Implementation handoff brief | ready | `30_implementation_handoff_brief.md` |
| Docs manifest | ready | `31_docs_manifest.md` |
| Assumptions and open questions | ready | `32_assumptions_and_open_questions.md` |
| Docs change control | ready | `33_docs_change_control.md` |
| Core contract implementation | complete | `src/contracts.py` and Round 01 evidence |
| Contract harness | complete | Seven passing groups in `data/round-01-contracts.json` |
| Mathematical and physical core | in-progress | Round 02 proves narrow unit-aware kinematics and constraints; broader dynamics remain |
| Planning and counterfactual reasoning | in-progress | Round 03 proves narrow one-step comparison and revision; long-horizon planning remains |
| Physical/virtual transfer | in-progress | Round 04 proves structured adapter equivalence; live and robust transfer remain |
| Collaboration reasoning | in-progress | Round 05 proves narrow shared assignment and handoff behavior; broad coordination remains |
| Round 06 completion audit | complete | Five regressions pass; `data/round-06-completion-audit.json` records project completion false |
| Dataset, benchmark, and replay substrate | complete | Round 07 passes 8/8 checks with frozen dataset artifacts |
| Learned one-step dynamics | complete | Round 08 passes 8/8 checks; frozen test beats both baselines |
| Multi-step dynamics and calibrated uncertainty | complete | Round 09 passes 7/7; useful horizon six and test coverage 89.583% |
| Learned-model planning and action proposal | complete | Round 10 passes 6/6; learned MPC succeeds on all four held-out episodes |
| Cross-embodiment transfer | complete | Round 11 passes 8/8 for a narrow synthetic held-out embodiment; sim-to-real remains open |
| Configuration-driven training Stage A | complete | Round 12 passes 7/7 with reproducible package export and refusal tests |
| External virtual runtime deployment | complete | Round 13A passes 9/9 across reference and PyBullet processes |
| Hardware/HIL deployment | not-started | Full Round 13 requires independent physical safety ownership and recorded trials |
| Frozen broad structured evaluation | complete | Round 14 passes 5/5 across five fresh seeds, all held-out embodiments/tasks, and PyBullet baselines |
| Matched frontier evaluation | not-started | No shared modality, dataset, robot, or public benchmark exists yet |
| Learned observation-to-belief inference | complete-narrow | Round 15 passes 9/9 on unseen structured corruption; clean-noise and control-efficiency negatives remain |
| External consequence-query integration | complete-narrow | Round 16 passes 6/6; actual one-step goal distance ratio is 0.3769 with zero unsafe selections |
| Revisioned shared-state coordination | complete-narrow | 24/24 complete with zero conflicts/rework versus 36 conflicts and 4.6 rework under stale private views |
| Broad learned collaboration | in-progress | Round 17 adds narrow synthetic ranking; external, decentralized, and physical evidence remains absent |
| Learned collaboration ranking | complete-narrow | Round 17 passes 7/7 across source and held-out synthetic graph families, including replacement ranking; broad/external evidence remains absent |
| Declarative external-style conversion | complete-narrow | Round 18 passes 4/4 for one strict CSV mapping and exact training equivalence; fixture is repository-derived |
| Independent dataset/user onboarding | not-started | Requires independently sourced compatible data and a user who did not implement the platform |

## Ready To Start Implementation When

Implementation has restarted. Rounds 01 through 05 are accepted within their
narrow claim boundaries. Round 06 is an evidence and gap audit, not a shortcut
to completion.

## Do Not Mark Complete Until

The project can only be marked complete when:

- every row in the evaluation matrix has direct passing evidence,
- the implementation matches the core contracts,
- physical and virtual tasks use the same model identity,
- collaboration is tested with multiple actors,
- safety and uncertainty are tested adversarially,
- optimization is measured against baselines,
- frontier-reference comparisons are documented,
- all relevant harnesses pass.

## Next Action

Onboard an independently sourced compatible dataset and conduct a fresh-user
pilot while a physical path is selected.
Complete Round 13B only with an available HIL or robot, defined middleware and
timing, force/collision/workspace interlocks, emergency-stop ownership,
calibration, shadow trials, and reviewed low-energy active trials.
