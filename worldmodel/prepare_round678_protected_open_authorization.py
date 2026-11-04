from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_protected_open_authorization import build_authorization, verify_authorization


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare a metadata-bound Round 678 one-open authorization.")
    parser.add_argument("--package-root", type=Path, required=True); parser.add_argument("--input-manifest", type=Path, required=True); parser.add_argument("--choice-freeze", type=Path, required=True); parser.add_argument("--outcome-custody", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--authorized-by", required=True); parser.add_argument("--nonce", required=True); parser.add_argument("--authorize", action="store_true", help="Explicitly permit one outcome opening; omit for a zero-open draft.")
    args = parser.parse_args(); custody = json.loads(args.outcome_custody.read_text(encoding="utf-8"))
    record = build_authorization(ROOT, args.package_root, args.input_manifest, args.choice_freeze, custody, authorized=args.authorize, authorized_by=args.authorized_by, authorization_nonce=args.nonce)
    verify_authorization(ROOT, args.package_root, args.input_manifest, args.choice_freeze, custody, record, require_authorized=args.authorize)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream: json.dump(record, stream, indent=2); stream.write("\n")
    print(json.dumps({"authorization_id": record["authorization_id"], "authorized": record["authorized"], "maximum_outcome_open_count": record["maximum_outcome_open_count"], "output": str(args.output)}, indent=2))


if __name__ == "__main__": main()
