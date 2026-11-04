"""Run the deterministic bounded finite-sample coverage audit."""
import argparse,json,sys
from pathlib import Path
from src.bounded_concentration import audit
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
def main():
 p=argparse.ArgumentParser();p.add_argument("--protocol",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
 try:
  if a.output.exists():raise ContractValidationError("bounded coverage output exists; overwrite disabled")
  protocol=json.loads(a.protocol.read_text());result=audit(protocol);report={"schema_version":"worldmodel-bounded-coverage-audit-report/1.0",**result,"status":{"coverage_audit_passed":result["audit_passed"],"training_started":False,"hardware_approved":False}};report["audit_id"]=__import__('hashlib').sha256(canonical(report)).hexdigest()[:16];a.output.mkdir(parents=True);(a.output/"coverage_report.json").write_bytes(canonical(report))
 except(ContractValidationError,OSError,ValueError,KeyError,TypeError,json.JSONDecodeError)as exc:print(json.dumps({"ok":False,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps({"audit_id":report["audit_id"],"audit_passed":report["audit_passed"],"output":str(a.output)},indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
