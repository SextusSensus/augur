"""Evaluation custody CLI: reserve, inspect, and explicitly open future test."""
import argparse,json,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.sealed_evaluation import inspect_reservation,open_evaluation,reserve_evaluation
from src.metric_evaluation import create_submission,evaluate_cluster_bootstrap,evaluate_submission,evaluate_stratified,inspect_stratified,inspect_submission
from src.bounded_concentration import evaluate as evaluate_bounded_concentration
def main():
 parser=argparse.ArgumentParser();commands=parser.add_subparsers(dest="command",required=True);reserve=commands.add_parser("reserve");reserve.add_argument("--learning-manifest",required=True,type=Path);reserve.add_argument("--combined-manifest",required=True,type=Path);reserve.add_argument("--combined-policy",required=True,type=Path);reserve.add_argument("--output",required=True,type=Path);inspect=commands.add_parser("inspect");inspect.add_argument("--reservation",required=True,type=Path);open_cmd=commands.add_parser("open-evaluation-only");open_cmd.add_argument("--reservation",required=True,type=Path);open_cmd.add_argument("--test-artifact",required=True,type=Path);open_cmd.add_argument("--output",required=True,type=Path);submit=commands.add_parser("submit-predictions");submit.add_argument("--opening",required=True,type=Path);submit.add_argument("--candidate",required=True,type=Path);submit.add_argument("--predictions",required=True,type=Path);submit.add_argument("--output",required=True,type=Path);inspect_sub=commands.add_parser("inspect-submission");inspect_sub.add_argument("--submission",required=True,type=Path);evaluate=commands.add_parser("evaluate-metrics-only");evaluate.add_argument("--opening",required=True,type=Path);evaluate.add_argument("--submission",required=True,type=Path);evaluate.add_argument("--output",required=True,type=Path);stratified=commands.add_parser("evaluate-stratified-blind");stratified.add_argument("--opening",required=True,type=Path);stratified.add_argument("--submission",required=True,type=Path);stratified.add_argument("--protocol",required=True,type=Path);stratified.add_argument("--output",required=True,type=Path);bootstrap=commands.add_parser("evaluate-cluster-bootstrap-blind");bootstrap.add_argument("--opening",required=True,type=Path);bootstrap.add_argument("--submission",required=True,type=Path);bootstrap.add_argument("--protocol",required=True,type=Path);bootstrap.add_argument("--output",required=True,type=Path);bounded=commands.add_parser("evaluate-bounded-concentration-blind");bounded.add_argument("--opening",required=True,type=Path);bounded.add_argument("--submission",required=True,type=Path);bounded.add_argument("--protocol",required=True,type=Path);bounded.add_argument("--output",required=True,type=Path);inspect_strata=commands.add_parser("inspect-stratified-blind");inspect_strata.add_argument("--evaluation",required=True,type=Path);args=parser.parse_args()
 try:
  if args.command=="reserve":result=reserve_evaluation(args.learning_manifest,args.combined_manifest,args.combined_policy,args.output)
  elif args.command=="inspect":result=inspect_reservation(args.reservation)
  elif args.command=="open-evaluation-only":result=open_evaluation(args.reservation,args.test_artifact,args.output)
  elif args.command=="submit-predictions":result=create_submission(args.opening,args.candidate,args.predictions,args.output)
  elif args.command=="inspect-submission":result=inspect_submission(args.submission)
  elif args.command=="evaluate-metrics-only":result=evaluate_submission(args.opening,args.submission,args.output)
  elif args.command=="evaluate-stratified-blind":result=evaluate_stratified(args.opening,args.submission,args.protocol,args.output)
  elif args.command=="evaluate-cluster-bootstrap-blind":result=evaluate_cluster_bootstrap(args.opening,args.submission,args.protocol,args.output)
  elif args.command=="evaluate-bounded-concentration-blind":result=evaluate_bounded_concentration(args.opening,args.submission,args.protocol,args.output)
  else:result=inspect_stratified(args.evaluation)
 except(ContractValidationError,OSError,ValueError,KeyError,TypeError,json.JSONDecodeError)as exc:print(json.dumps({"ok":False,"command":args.command,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
 print(json.dumps(result,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
