from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_collection_authorization import build_authorization, verify_authorization


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a hash-bound Round 678 collection authorization or safe draft.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--authorized-by", required=True)
    parser.add_argument("--custodian-identity", required=True)
    parser.add_argument("--nonce", required=True)
    parser.add_argument("--authorize", action="store_true", help="Explicitly authorize the one-use real collection. Omit for a non-executable draft.")
    args = parser.parse_args()
    record = build_authorization(
        ROOT,
        authorized=args.authorize,
        authorized_by=args.authorized_by,
        custodian_identity=args.custodian_identity,
        authorization_nonce=args.nonce,
    )
    verify_authorization(ROOT, record, require_authorized=args.authorize)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"authorization_id": record["authorization_id"], "authorized": record["authorized"], "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
