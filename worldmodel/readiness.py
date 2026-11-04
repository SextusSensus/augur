"""Guided no-training lifecycle: create, validate, resolve, and inspect readiness."""
import argparse,json,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.integrated_readiness import ARTIFACTS,SEALED_ARTIFACT,create_readiness_project,inspect_readiness,resolve_readiness,validate_readiness
def main():
 p=argparse.ArgumentParser();s=p.add_subparsers(dest="command",required=True)
 c=s.add_parser("create");c.add_argument("--project-dir",required=True,type=Path);c.add_argument("--name",required=True);c.add_argument("--owner",required=True);c.add_argument("--purpose",required=True)
 for key in ARTIFACTS:c.add_argument("--"+key.replace("_","-"),required=True,type=Path,dest=key)
 c.add_argument("--sealed-evaluation-reservation",type=Path,dest=SEALED_ARTIFACT)
 v=s.add_parser("validate");v.add_argument("--project",required=True,type=Path);r=s.add_parser("resolve");r.add_argument("--project",required=True,type=Path);i=s.add_parser("inspect");i.add_argument("--package",required=True,type=Path);a=p.parse_args()
 try:
  if a.command=="create":
   artifacts={k:getattr(a,k)for k in ARTIFACTS}
   if getattr(a,SEALED_ARTIFACT)is not None:artifacts[SEALED_ARTIFACT]=getattr(a,SEALED_ARTIFACT)
   result=create_readiness_project(a.project_dir,name=a.name,owner=a.owner,purpose=a.purpose,artifacts=artifacts)
  elif a.command=="validate":
   report,_=validate_readiness(a.project);result={"readiness_id":report["readiness_id"],"status":report["status"],"learning_support":report["learning_support"],"runtime_authority":report["runtime_authority"]}
   if "record_semantics"in report:result["record_semantics"]=report["record_semantics"]
   if "sealed_evaluation"in report:result["sealed_evaluation"]=report["sealed_evaluation"]
  elif a.command=="resolve":result=resolve_readiness(a.project)
  else:result=inspect_readiness(a.package)
 except(ContractValidationError,OSError,ValueError,KeyError,json.JSONDecodeError)as exc:
  print(json.dumps({"ok":False,"error":str(exc),"command":a.command},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps(result,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
