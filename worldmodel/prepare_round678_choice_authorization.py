from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_choice_authorization import build_authorization, verify_authorization


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare a fully bound Round 678 outcome-blind choice authorization.")
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--input-manifest", type=Path, required=True)
    parser.add_argument("--completion", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--authorized-by", required=True)
    parser.add_argument("--nonce", required=True)
    parser.add_argument("--authorize", action="store_true", help="Explicitly authorize one outcome-blind provider pass; omit for a safe draft.")
    args = parser.parse_args()
    record = build_authorization(ROOT, args.package_root, args.input_manifest, args.completion, authorized=args.authorize, authorized_by=args.authorized_by, authorization_nonce=args.nonce)
    verify_authorization(ROOT, args.package_root, args.input_manifest, args.completion, record, require_authorized=args.authorize)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"authorization_id": record["authorization_id"], "authorized": record["authorized"], "episode_count": record["episode_count"], "provider_execution_budget": 4 * record["episode_count"], "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
