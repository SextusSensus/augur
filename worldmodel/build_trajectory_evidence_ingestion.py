from __future__ import annotations

import argparse
from pathlib import Path

from src.trajectory_evidence_ingestion import ingest_trajectory_evidence
from src.variable_scene_reasoning_contract import canonical


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest Round 658 structured trajectory evidence")
    parser.add_argument("--gate1-evidence", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = ingest_trajectory_evidence(args.gate1_evidence, args.policy, args.dataset)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result))
    print(result["trajectory_evidence_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
