from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.round677_external_campaign_scaffold import scaffold
from src.round678_external_hil_handoff import build_handoff, verify_handoff
from src.round678_protected_comparison_custody import canonical_id


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser=argparse.ArgumentParser(description="Prepare a zero-dispatch Round 678 external HIL handoff package."); parser.add_argument("--target-declaration",type=Path,required=True); parser.add_argument("--protected-result",type=Path,required=True); parser.add_argument("--protected-verification",type=Path,required=True); parser.add_argument("--output",type=Path,required=True); args=parser.parse_args()
    handoff=build_handoff(ROOT,args.target_declaration,args.protected_result,args.protected_verification); scaffold(args.target_declaration,args.output); (args.output/"round678-handoff.json").write_text(json.dumps(handoff,indent=2)+"\n",encoding="utf-8"); verification=verify_handoff(ROOT,args.target_declaration,args.protected_result,args.protected_verification,handoff); verification["verification_id"]=canonical_id(verification); (args.output/"round678-handoff-verification.json").write_text(json.dumps(verification,indent=2)+"\n",encoding="utf-8"); print(json.dumps({"handoff_id":handoff["handoff_id"],"target_declaration_id":handoff["target_declaration_id"],"external_evidence_accepted":False,"hardware_dispatch_count":0,"output":str(args.output)},indent=2))


if __name__=="__main__": main()
