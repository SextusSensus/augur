"""Train, run, and inspect the safe-JSON structured dynamics plugin."""
import argparse,json,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
from src.trainable_dynamics_plugin import infer,train,validate_checkpoint
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def main():
    p=argparse.ArgumentParser();subs=p.add_subparsers(dest="command",required=True)
    t=subs.add_parser("train");t.add_argument("--dataset",required=True,type=Path);t.add_argument("--output",required=True,type=Path)
    i=subs.add_parser("infer");i.add_argument("--request",required=True,type=Path);i.add_argument("--checkpoint",required=True,type=Path);i.add_argument("--output",required=True,type=Path)
    q=subs.add_parser("inspect");q.add_argument("--checkpoint",required=True,type=Path);a=p.parse_args()
    try:
        if a.command=="train":result=train(a.dataset,a.output);summary={"checkpoint_sha256":result["checkpoint_sha256"],"training_run_sha256":result["training_run_sha256"],"train_rows":result["training"]["train_rows"],"calibration_rows":result["training"]["calibration_rows"]}
        elif a.command=="infer":
            if a.output.exists():raise ContractValidationError("response output exists; overwrite disabled")
            result=infer(load(a.request),load(a.checkpoint));a.output.write_bytes(canonical(result));summary={"response_id":result["response_id"],"status":result["status"],"command_executed":False}
        else:
            result=validate_checkpoint(load(a.checkpoint));summary={"schema_version":result["schema_version"],"model_family":result["model_family"],"checkpoint_sha256":result["checkpoint_sha256"],"authority":result["authority"]}
    except (OSError,json.JSONDecodeError,ValueError,TypeError,KeyError,ContractValidationError) as exc:print(json.dumps({"ok":False,"command":a.command,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
    print(json.dumps({"ok":True,"command":a.command,**summary},indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
