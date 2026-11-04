from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_training_authorization_package import build_package, verify_package


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare all four frozen Round 678 training authorizations.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--authorized-by", required=True)
    parser.add_argument("--independent-oversight-identity", required=True)
    parser.add_argument("--nonce", required=True)
    parser.add_argument("--authorize", action="store_true", help="Explicitly authorize the four real training runs; omit for safe drafts.")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("authorization package output already exists")
    manifest, authorizations = build_package(ROOT, authorized=args.authorize, authorized_by=args.authorized_by, independent_oversight_identity=args.independent_oversight_identity, campaign_nonce=args.nonce)
    verify_package(ROOT, manifest, authorizations, require_authorized=args.authorize)
    args.output.mkdir(parents=True)
    for name, record in authorizations.items():
        (args.output / name).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    (args.output / "authorization-package.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"package_id": manifest["package_id"], "authorized": manifest["authorized"], "run_count": manifest["run_count"], "total_maximum_optimizer_steps": manifest["total_maximum_optimizer_steps"], "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
