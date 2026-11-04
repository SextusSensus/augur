#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
INSTALLED_PYTHON = SCRIPT_DIR.parent / "share" / "worldmodel" / "python"
if (INSTALLED_PYTHON / "src").is_dir():
    sys.path.insert(0, str(INSTALLED_PYTHON))

from src.unified_nonlocal_self_contact_provider import UnifiedNonlocalSelfContactError, compile_unified_nonlocal_self_contact


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = compile_unified_nonlocal_self_contact(args.request, args.evidence_root)
    except (UnifiedNonlocalSelfContactError, OSError, ValueError) as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(result["unified_self_contact_transition_receipt_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
