"""Round 586 real-PyTorch construction and zero-step conformance harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.pytorch_trainer_adapter import bind_pytorch_trainer_adapter,inspect_pytorch_trainer_adapter
from src.training_worker_protocol import ROOT
LEARNED=ROOT/"packages"/"round-585-learned-trainer-spec";HYBRID=ROOT/"packages"/"round-585-hybrid-trainer-spec"
def rejected(call)->bool:
 try:call()
 except ContractValidationError:return True
 return False
def mutate(source:Path,target:Path,change)->Path:
 shutil.copytree(source,target);p=target/"trainer_adapter_spec.json";x=json.loads(p.read_text());change(x);p.write_text(json.dumps(x,separators=(",",":"),sort_keys=True)+"\n");m=target/"artifact_manifest.json";manifest=json.loads(m.read_text());manifest["files"][p.name]=hashlib.sha256(p.read_bytes()).hexdigest();m.write_text(json.dumps(manifest,separators=(",",":"),sort_keys=True)+"\n");return target
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round586-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round586-b-") as bb:
  a,b=Path(aa),Path(bb);la=bind_pytorch_trainer_adapter(LEARNED,a/"learned");lb=bind_pytorch_trainer_adapter(LEARNED,b/"learned");ha=bind_pytorch_trainer_adapter(HYBRID,a/"hybrid");hb=bind_pytorch_trainer_adapter(HYBRID,b/"hybrid")
  deterministic=la["binding_id"]==lb["binding_id"] and ha["binding_id"]==hb["binding_id"] and all((a/k/n.name).read_bytes()==(b/k/n.name).read_bytes() for k in ("learned","hybrid") for n in (a/k).iterdir());distinct=la["parameter_count"]==18565 and ha["parameter_count"]==19593 and la["checkpoint_sha256"]!=ha["checkpoint_sha256"]
  tampered=a/"tampered";shutil.copytree(a/"learned",tampered);(tampered/"initialized_model.safetensors").write_bytes(b"substituted");tamper=rejected(lambda:inspect_pytorch_trainer_adapter(tampered))
  cases={"family":lambda x:x["model"].update(family="unsupported"),"input_dimension":lambda x:x["model"].update(input_dimension=7),"activation":lambda x:x["model"].update(activation="relu"),"optimizer":lambda x:x["optimizer"].update(id="sgd"),"dtype":lambda x:x["tensor_contract"].update(dtype="float64"),"execution_status":lambda x:x["status"].update(execution_available=True),"authority":lambda x:x["authority"].update(trained=True)};controls={}
  for name,change in cases.items():controls[name]=rejected(lambda name=name,change=change:bind_pytorch_trainer_adapter(mutate(LEARNED,a/f"spec-{name}",change),a/f"out-{name}"))
  spec_tamper=a/"raw-tamper";shutil.copytree(LEARNED,spec_tamper);(spec_tamper/"trainer_adapter_spec.json").write_bytes((spec_tamper/"trainer_adapter_spec.json").read_bytes()+b" ");controls["spec_hash"]=rejected(lambda:bind_pytorch_trainer_adapter(spec_tamper,a/"raw-out"));controls["path_escape"]=rejected(lambda:bind_pytorch_trainer_adapter(LEARNED,ROOT.parent/"round586-outside"));existing=a/"existing";existing.mkdir();controls["existing_output"]=rejected(lambda:bind_pytorch_trainer_adapter(LEARNED,existing))
  statuses=(la["status"],ha["status"]);zero=all(s["dataset_rows_consumed"]==s["backward_calls"]==s["optimizer_steps"]==s["training_calls"]==0 and s["framework_bound"] and s["initialized_parameters_only"] and not s["execution_available"] and not s["trained"] for s in statuses);passed=deterministic and distinct and zero and tamper and all(controls.values())
  print(json.dumps({"passed":passed,"learned_binding_id":la["binding_id"],"hybrid_binding_id":ha["binding_id"],"parameter_counts":{"learned":la["parameter_count"],"hybrid":ha["parameter_count"]},"relocation_deterministic":deterministic,"distinct_modules":distinct,"safetensors_tamper_rejected":tamper,"controls":controls,"dataset_rows_consumed":0,"backward_calls":0,"optimizer_steps":0,"training_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
