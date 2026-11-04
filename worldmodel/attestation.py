"""Verify and inspect dual-role provenance attestations."""
import argparse,json,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.trust_attestation import inspect_attestation,verify_attestation
def main():
 p=argparse.ArgumentParser();c=p.add_subparsers(dest="command",required=True);v=c.add_parser("verify");v.add_argument("--provenance",required=True,type=Path);v.add_argument("--trust-root",required=True,type=Path);v.add_argument("--pinned-root-sha256",required=True);v.add_argument("--policy",required=True,type=Path);v.add_argument("--policy-signature",required=True,type=Path);v.add_argument("--attestations",required=True,type=Path);v.add_argument("--evaluation-time",required=True);v.add_argument("--output",required=True,type=Path);i=c.add_parser("inspect");i.add_argument("--package",required=True,type=Path);a=p.parse_args()
 try:r=verify_attestation(a.provenance,a.trust_root,a.pinned_root_sha256,a.policy,a.policy_signature,a.attestations,a.evaluation_time,a.output)if a.command=="verify"else inspect_attestation(a.package)
 except(ContractValidationError,OSError,ValueError,KeyError,TypeError,json.JSONDecodeError)as exc:print(json.dumps({"ok":False,"command":a.command,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
