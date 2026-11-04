"""Run the Round 532 backend split harness without claiming Linux parity."""
import json
import pathlib
import subprocess
import sys

root=pathlib.Path(__file__).resolve().parents[1]
exe=root/"build-round531/Release/worldmodel_activation_file_backend_harness.exe"
worker=root/"build-round531/Release/worldmodel_test_provider_worker.exe"
run=subprocess.run([str(exe),str(worker)],capture_output=True,text=True,timeout=30)
if not run.stdout.strip():
 print(run.stderr,file=sys.stderr)
 sys.exit(run.returncode or 1)
report=json.loads(run.stdout.strip().splitlines()[-1])
report["native_stderr"]=run.stderr.strip()
report["wsl_runner"]="registered Ubuntu 2 distribution cannot start because its ext4.vhdx is missing"
report["claim_boundary"]="Windows backend split verified; Linux source path is fail-closed and not runtime-verified. Cross-platform parity remains open."
path=root/"data/round-532-cross-platform-activation-backend-construction.json"
path.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
sys.exit(0 if run.returncode==0 and report.get("result")=="PASS" else 1)
