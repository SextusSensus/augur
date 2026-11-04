from __future__ import annotations

import argparse
from pathlib import Path

from src.external_aloha_insertion_role_commitment import materialize_external_aloha_insertion_roles
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Commit four disjoint ALOHA insertion episode roles before inference.")
    parser.add_argument("--gate2-evidence", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = materialize_external_aloha_insertion_roles(args.gate2_evidence, args.policy, args.cache_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
