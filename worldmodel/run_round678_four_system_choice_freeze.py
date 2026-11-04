from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_choice_execution import consume_choice_authorization, execute_and_freeze_choices
from src.round678_protected_comparison_custody import sha256, validate_fresh_input_package
from src.round678_trained_provider_bundle import TrainedProviderBundle


ROOT = Path(__file__).resolve().parent
BUNDLE_MODULE = ROOT / "src/round678_trained_provider_bundle.py"
CHOICE_CORE = ROOT / "src/round678_choice_execution.py"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--input-manifest", type=Path, required=True)
    parser.add_argument("--completion", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.input_manifest.read_text(encoding="utf-8"))
    custody = validate_fresh_input_package(args.package_root, manifest)
    completion = json.loads(args.completion.read_text(encoding="utf-8"))
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=False)
    receipt = consume_choice_authorization(
        authorization, args.output / "choice-consumption-receipt.json",
        runner_sha256=sha256(Path(__file__)), choice_core_sha256=sha256(CHOICE_CORE), provider_bundle_sha256=sha256(BUNDLE_MODULE),
        completion_id=completion["completion_id"], input_manifest_sha256=sha256(args.input_manifest),
        input_custody_id=custody["custody_id"], episode_count=custody["episode_count"],
    )
    bundle = TrainedProviderBundle(ROOT, args.completion)
    choices, freeze = execute_and_freeze_choices(args.package_root, manifest, custody, bundle.providers(), bundle.artifact_commitments(), bundle.resource_inventory(), receipt)
    (args.output / "four-system-choices.json").write_text(json.dumps(choices, indent=2) + "\n", encoding="utf-8")
    (args.output / "four-system-choice-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"choice_count": len(choices), "provider_execution_count": freeze["provider_execution_count"], "choice_freeze_id": freeze["choice_freeze_id"]}, indent=2))


if __name__ == "__main__":
    main()
