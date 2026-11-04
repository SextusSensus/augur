from __future__ import annotations

import argparse,json
from pathlib import Path
from src.round678_training_authorization_staging import stage

ROOT=Path(__file__).resolve().parent
def main()->None:
    parser=argparse.ArgumentParser(description="Verify and stage true Round 678 training authorizations at completion-verifier paths."); parser.add_argument("--package",type=Path,required=True); parser.add_argument("--output",type=Path,default=ROOT/"build-round678-training/authorizations"); args=parser.parse_args(); receipt=stage(ROOT,args.package,args.output); print(json.dumps({"receipt_id":receipt["receipt_id"],"staged_run_count":receipt["staged_run_count"],"all_bytes_exact":receipt["all_bytes_exact"],"output":str(args.output)},indent=2))
if __name__=="__main__":main()
