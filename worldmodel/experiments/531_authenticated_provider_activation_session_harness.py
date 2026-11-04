"""Run the self-contained ABI195 native integration harness and seal its JSON."""
import json,pathlib,subprocess,sys
R=pathlib.Path(__file__).resolve().parents[1]
exe=R/"build-round531/Release/worldmodel_authenticated_provider_activation_session_harness.exe"
worker=R/"build-round531/Release/worldmodel_test_provider_worker.exe"
p=subprocess.run([str(exe),str(worker)],capture_output=True,text=True,timeout=60)
if not p.stdout.strip():
 print(p.stderr,file=sys.stderr);sys.exit(p.returncode or 1)
report=json.loads(p.stdout.strip().splitlines()[-1])
report["native_stderr"]=p.stderr.strip()
report["claim_boundary"]="Bounded Windows offline authenticated selection-to-worker activation for supplied fixtures; no universal TOCTOU elimination, malicious-code safety, provider quality, physical correctness, production availability, real-time, safety, deployment, or execution authority."
(R/"data/round-531-authenticated-provider-activation-session-construction.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
sys.exit(0 if p.returncode==0 and report.get("result")=="PASS" else 1)
