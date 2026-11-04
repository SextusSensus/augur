from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_choice_authorization import verify_authorization
from src.round678_protected_comparison_custody import canonical_id


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Independently verify a Round 678 choice-freeze authorization.")
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--input-manifest", type=Path, required=True)
    parser.add_argument("--completion", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--require-authorized", action="store_true")
    args = parser.parse_args()
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    result = verify_authorization(ROOT, args.package_root, args.input_manifest, args.completion, authorization, require_authorized=args.require_authorized)
    result["verification_id"] = canonical_id(result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
