from __future__ import annotations
import argparse, json, sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent; INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir(): sys.path.insert(0,str(INSTALLED_PYTHON))
from src.external_compute_execution_envelope import ComputeEnvelopeError, compile_compute_envelope
def main()->int:
    parser=argparse.ArgumentParser(description="Build a non-executing external compute/resource envelope."); parser.add_argument("--envelope",type=Path,required=True); parser.add_argument("--output",type=Path,required=True); args=parser.parse_args()
    try: record=compile_compute_envelope(args.envelope)
    except (ComputeEnvelopeError,OSError,ValueError) as exc: parser.error(str(exc))
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(record,indent=2,sort_keys=True)+"\n",encoding="utf-8"); print(record["compute_envelope_id"]); return 0 if record["resource_envelope_ready"] else 2
if __name__=="__main__": raise SystemExit(main())
