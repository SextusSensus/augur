from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
INSTALLED_PYTHON = SCRIPT_DIR.parent / "share" / "worldmodel" / "python"
if (INSTALLED_PYTHON / "src").is_dir(): sys.path.insert(0, str(INSTALLED_PYTHON))

from src.external_dataset_semantic_qualification import DatasetQualificationError, qualify_dataset


def main() -> int:
    parser = argparse.ArgumentParser(description="Qualify external dataset provenance and physical semantics without training.")
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--qualification", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try: record = qualify_dataset(args.campaign, args.qualification)
    except (DatasetQualificationError, OSError, ValueError) as exc: parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(record["qualification_id"])
    return 0


if __name__ == "__main__": raise SystemExit(main())
