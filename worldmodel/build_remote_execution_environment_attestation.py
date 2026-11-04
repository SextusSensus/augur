from __future__ import annotations
import argparse,json,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent;INSTALLED_PYTHON=SCRIPT_DIR.parent/"share"/"worldmodel"/"python"
if (INSTALLED_PYTHON/"src").is_dir():sys.path.insert(0,str(INSTALLED_PYTHON))
from src.remote_execution_environment_attestation import RemoteEnvironmentAttestationError,compile_remote_environment_attestation
def main()->int:
 p=argparse.ArgumentParser(description="Verify a remote execution environment attestation without promoting fixture evidence.");p.add_argument("--gate4-evidence",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--attestation",type=Path,required=True);p.add_argument("--signature",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:r=compile_remote_environment_attestation(a.gate4_evidence,a.policy,a.attestation,a.signature)
 except (RemoteEnvironmentAttestationError,OSError,ValueError) as exc:p.error(str(exc))
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(r["remote_environment_attestation_receipt_id"]);return 0
if __name__=="__main__":raise SystemExit(main())
