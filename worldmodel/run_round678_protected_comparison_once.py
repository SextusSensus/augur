from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_protected_comparison_custody import canonical_id, sha256, validate_fresh_input_package
from src.round678_protected_comparison_evaluation import (
    consume_outcome_authorization,
    evaluate_opened_outcomes,
    read_authorized_outcome_once,
    validate_outcome_custody,
)
from src.round678_protected_result_verifier import verify_protected_result


ROOT = Path(__file__).resolve().parent
CAMPAIGN = ROOT / "specs/round678_protected_comparison_campaign.json"
EVALUATION_CORE = ROOT / "src/round678_protected_comparison_evaluation.py"
INDEPENDENT_VERIFIER = ROOT / "src/round678_protected_result_verifier.py"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--input-manifest", type=Path, required=True)
    parser.add_argument("--choices", type=Path, required=True)
    parser.add_argument("--choice-freeze", type=Path, required=True)
    parser.add_argument("--outcome-custody", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.input_manifest.read_text(encoding="utf-8"))
    input_custody = validate_fresh_input_package(args.package_root, manifest)
    choices = json.loads(args.choices.read_text(encoding="utf-8"))
    choice_freeze = json.loads(args.choice_freeze.read_text(encoding="utf-8"))
    if choice_freeze.get("choice_freeze_id") != canonical_id({key: value for key, value in choice_freeze.items() if key != "choice_freeze_id"}):
        raise ValueError("choice freeze identity differs")
    custody = validate_outcome_custody(
        json.loads(args.outcome_custody.read_text(encoding="utf-8")),
        input_custody_id=input_custody["custody_id"], choice_freeze_id=choice_freeze["choice_freeze_id"],
        episode_count=input_custody["episode_count"],
    )
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=False)
    receipt = consume_outcome_authorization(
        authorization, args.output / "protected-consumption-receipt.json",
        campaign_sha256=sha256(CAMPAIGN), evaluator_sha256=sha256(Path(__file__)),
        evaluation_core_sha256=sha256(EVALUATION_CORE), independent_verifier_sha256=sha256(INDEPENDENT_VERIFIER),
        input_custody_id=input_custody["custody_id"], choice_freeze_id=choice_freeze["choice_freeze_id"],
        outcome_custody_id=custody["outcome_custody_id"],
    )
    outcome_path = args.package_root / custody["protected_outcome_path"]
    outcomes = read_authorized_outcome_once(outcome_path, custody, receipt)
    result = evaluate_opened_outcomes(manifest, input_custody, choice_freeze, choices, outcomes, receipt)
    verification = verify_protected_result(manifest, input_custody, choice_freeze, choices, outcomes, receipt, result)
    (args.output / "protected-comparison-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (args.output / "protected-comparison-result-verification.json").write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    if not verification["passed"]:
        raise RuntimeError("independent protected-result verification failed")
    print(json.dumps({"result_id": result["result_id"], "verification_id": verification["verification_id"], "episode_count": result["episode_count"], "all_four_systems_reported": result["all_four_systems_reported"], "protected_outcome_open_count": result["protected_outcome_open_count"]}, indent=2))


if __name__ == "__main__":
    main()
