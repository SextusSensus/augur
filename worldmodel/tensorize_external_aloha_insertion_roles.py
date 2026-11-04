from __future__ import annotations

import argparse
from pathlib import Path

from src.external_aloha_insertion_tensorization import tensorize_external_aloha_insertion_roles
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Tensorize committed insertion roles while keeping test targets sealed.")
    parser.add_argument("--gate3-evidence", type=Path, required=True)
    parser.add_argument("--role-certificate", type=Path, required=True)
    parser.add_argument("--round659-seal", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = tensorize_external_aloha_insertion_roles(args.gate3_evidence, args.role_certificate, args.round659_seal, args.policy, args.cache_root, args.package_root, args.bundle_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
