from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round678_protected_comparison_custody import canonical_id
from src.round678_training_authorization_package import verify_package


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Independently verify all four Round 678 training authorizations.")
    parser.add_argument("package", type=Path)
    parser.add_argument("--require-authorized", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((args.package / "authorization-package.json").read_text(encoding="utf-8"))
    authorizations = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in args.package.glob("*.authorization.json")}
    result = verify_package(ROOT, manifest, authorizations, require_authorized=args.require_authorized)
    result["verification_id"] = canonical_id(result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
