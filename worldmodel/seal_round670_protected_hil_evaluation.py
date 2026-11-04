from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.protected_hil_decision_replay_seal import execute

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Replay and seal one protected Round 670 HIL evaluation.")
    parser.add_argument("--preregistration", type=Path, default=ROOT / "data/round-670-protected-hil-decision-evaluation-preregistration-evidence.json")
    parser.add_argument("--policy", type=Path, default=ROOT / "specs/round670_gate9_protected_hil_decision_evaluation_preregistration.json")
    parser.add_argument("--roles", type=Path, required=True)
    parser.add_argument("--choice-manifest", type=Path, required=True)
    parser.add_argument("--choices", type=Path, required=True)
    parser.add_argument("--outcome-verification", type=Path, required=True)
    parser.add_argument("--outcomes", type=Path, required=True)
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--external-qualification", type=Path)
    parser.add_argument("--hil-qualification", type=Path)
    parser.add_argument("--execution-authorization", type=Path)
    parser.add_argument("--contract", type=Path, default=ROOT / "specs/round670_gate10_protected_evaluation_replay_seal_contract.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data/round-670-protected-evaluation-replay-seal.json")
    parser.add_argument("--evidence-mode", choices=("readiness_fixture", "protected_external"), default="protected_external")
    args = parser.parse_args()
    result = execute(args.preregistration, args.policy, args.roles, args.choice_manifest, args.choices, args.outcome_verification, args.outcomes, args.evaluation, args.contract, args.output, evidence_mode=args.evidence_mode, external_qualification_path=args.external_qualification, hil_qualification_path=args.hil_qualification, execution_authorization_path=args.execution_authorization)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
