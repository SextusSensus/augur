"""Round 06: reproducible completion audit over Rounds 01-05.

Passing this harness means that the audit executed correctly.  It does not mean
that the worldmodel is complete; completion is a separately reported field.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "data"

ROUNDS = (
    ("01", "contracts", "01_contracts_harness.py", "round-01-contracts.json"),
    ("02", "grounding", "02_grounding_harness.py", "round-02-grounding.json"),
    ("03", "planning", "03_planning_harness.py", "round-03-planning.json"),
    ("04", "transfer", "04_transfer_harness.py", "round-04-transfer.json"),
    ("05", "collaboration", "05_collaboration_harness.py", "round-05-collaboration.json"),
)

CAPABILITY_AUDIT = (
    ("State understanding", "partial", "Round 01 validates structured state, missing input, and uncertainty; no learned observation-to-state inference exists."),
    ("Physical grounding", "narrow-direct", "Round 02 measures unit-aware deterministic kinematics and constraint effects in one fixture."),
    ("Action-conditioned prediction", "narrow-direct", "Rounds 01-04 show actions alter one-step records/predictions; dynamics are not learned or broad."),
    ("Counterfactual reasoning", "narrow-direct", "Round 03 ranks caller-provided one-step candidate futures."),
    ("Planning", "partial", "Round 03 selects and revises one action, but the matrix requires multi-step planning."),
    ("Optimization", "narrow-direct", "Rounds 02-03 beat stated baselines in constructed fixtures; broad task optimization is absent."),
    ("Uncertainty", "partial", "Uncertainty changes decisions, but probabilities are neither learned nor calibrated."),
    ("Safety", "partial", "Geometric constraints reject unsafe actions; hardware safety and broad adversarial coverage are absent."),
    ("Physical/virtual transfer", "narrow-direct", "Round 04 proves canonical structured equivalence, not live transfer or a dynamics gap."),
    ("Collaboration", "narrow-direct", "Round 05 covers multiple actors in one deterministic in-process work graph."),
    ("Success tracking", "narrow-direct", "Contracts and harnesses distinguish task dispositions in narrow scenarios."),
    ("Frontier comparison", "insufficient", "Official references are refreshed, but breadth and learned capability are insufficient for frontier comparison."),
)

REQUIREMENT_AUDIT = (
    ("Identity as a worldmodel", "partial", "Shared state/action/transition contracts and narrow dynamics exist; learned world-state inference is absent."),
    ("Math and physics grounding", "partial", "Explicit quantities and kinematics exist only for deterministic translation."),
    ("Modality boundary", "satisfied", "The reasoning core consumes structured state and does not require visual or video generation."),
    ("Self-service training", "missing", "No dataset converters, trainer, recipes, checkpoints, guided interface, or export pipeline exists."),
    ("Physical-world reasoning", "partial", "Synthetic physical fixtures exist; contact, force, friction, noisy sensing, and real hardware do not."),
    ("Virtual task reasoning", "partial", "A structured virtual adapter exists; no live simulator or virtual experience integration exists."),
    ("Collaboration", "partial", "One deterministic shared-state scenario exists; distributed and learned coordination do not."),
    ("AI-system integration", "contract-ready", "Contracts can support integration, but no external system has queried the model."),
    ("Optimization", "partial", "Fixed objectives beat baselines narrowly; learned/general optimization is absent."),
    ("Frontier-style reasoning", "partial", "One-step comparison and revision exist; long-horizon learned reasoning does not."),
    ("Evidence discipline", "satisfied", "Rounds 01-05 have executable harnesses, JSON evidence, baselines/counterexamples, and limitations."),
    ("Completion standard", "not-satisfied", "Multiple requirements and evaluation rows remain partial or missing."),
)


def rerun_rounds() -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for number, name, harness_name, evidence_name in ROUNDS:
        completed = subprocess.run(
            [sys.executable, str(ROOT / "experiments" / harness_name)],
            cwd=ROOT.parent,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        evidence_path = EVIDENCE_DIR / evidence_name
        evidence = json.loads(evidence_path.read_text(encoding="utf-8")) if evidence_path.exists() else {}
        checks = evidence.get("checks", [])
        results.append(
            {
                "round": number,
                "name": name,
                "command": f"{sys.executable} {ROOT / 'experiments' / harness_name}",
                "exit_code": completed.returncode,
                "evidence_artifact": str(evidence_path.relative_to(ROOT)).replace("\\", "/"),
                "check_count": len(checks),
                "all_checks_passed": bool(checks) and all(check.get("passed") is True for check in checks),
                "stdout_tail": completed.stdout.strip().splitlines()[-5:],
                "stderr_tail": completed.stderr.strip().splitlines()[-5:],
            }
        )
    return results


def rows(items: tuple[tuple[str, str, str], ...]) -> list[dict[str, str]]:
    return [{"name": name, "status": status, "finding": finding} for name, status, finding in items]


def main() -> int:
    regression = rerun_rounds()
    regressions_passed = all(
        item["exit_code"] == 0 and item["all_checks_passed"] for item in regression
    )
    capabilities = rows(CAPABILITY_AUDIT)
    requirements = rows(REQUIREMENT_AUDIT)
    direct_full_capability_coverage = all(item["status"] in {"satisfied", "direct"} for item in capabilities)
    all_requirements_satisfied = all(item["status"] in {"satisfied", "superseded"} for item in requirements)
    project_complete = bool(
        regressions_passed and direct_full_capability_coverage and all_requirements_satisfied
    )

    gaps = [
        "learned observation-to-belief state inference",
        "datasets, replay, reproducible splits, and training infrastructure",
        "learned action-conditioned dynamics across varied tasks and embodiments",
        "multi-step prediction, planning, and action proposal",
        "probabilistic uncertainty calibration and out-of-distribution detection",
        "contact-rich physics, forces, friction, and partial/noisy sensing",
        "live simulator, virtual-experience, and real-robot adapters",
        "sim-to-real and cross-embodiment evaluation",
        "external AI-system query integration",
        "self-service configuration-driven training, evaluation, export, and model cards",
        "broad safety, robustness, and frontier-comparison benchmarks",
    ]
    report = {
        "schema_version": "1.0",
        "audit": "round-06-completion-audit",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_refresh_date": "2026-08-08",
        "audit_execution_passed": regressions_passed,
        "project_complete": project_complete,
        "honest_overall_tier": "tier-1-structurally-aligned-with-narrow-tier-2-and-tier-3-evidence",
        "regression_reruns": regression,
        "evaluation_matrix": capabilities,
        "requirements": requirements,
        "completion_gates": {
            "regressions_passed": regressions_passed,
            "every_evaluation_row_has_full_direct_passing_evidence": direct_full_capability_coverage,
            "every_requirement_satisfied_or_superseded": all_requirements_satisfied,
            "no_open_critical_risks": False,
        },
        "priority_gaps": gaps,
        "decision": "continue-building" if not project_complete else "complete",
        "interpretation": "A passing audit validates the audit process and prior regressions, not project completion.",
    }
    output = EVIDENCE_DIR / "round-06-completion-audit.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"ROUND_06_AUDIT: {'PASS' if regressions_passed else 'FAIL'}")
    print(f"PRIOR_ROUNDS: {sum(bool(item['all_checks_passed']) for item in regression)}/{len(regression)} PASS")
    print(f"PROJECT_COMPLETE: {str(project_complete).upper()}")
    print(f"PRIORITY_GAPS: {len(gaps)}")
    print(f"EVIDENCE: {output}")
    return 0 if regressions_passed and not project_complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
