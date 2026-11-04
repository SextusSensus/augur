"""Round 587 portable launch/preflight and no-confirmation refusal harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.pytorch_user_training_runtime import run_user_training_fit
from src.training_worker_protocol import ROOT
from src.user_training_launch import build_user_training_launch,preflight_user_training_launch
LEARNED=(ROOT/"packages"/"round-577-learned-plan",ROOT/"packages"/"round-580-fit-envelope",ROOT/"packages"/"round-585-learned-trainer-spec",ROOT/"packages"/"round-586-learned-pytorch-binding");HYBRID=(ROOT/"packages"/"round-577-hybrid-plan",ROOT/"packages"/"round-587-hybrid-fit-envelope",ROOT/"packages"/"round-585-hybrid-trainer-spec",ROOT/"packages"/"round-586-hybrid-pytorch-binding")
def rejected(call)->bool:
 try:call()
 except ContractValidationError:return True
 return False
def rehash(package:Path,name:str)->None:
 m=package/"artifact_manifest.json";x=json.loads(m.read_text());x["files"][name]=hashlib.sha256((package/name).read_bytes()).hexdigest();m.write_text(json.dumps(x,separators=(",",":"),sort_keys=True)+"\n")
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round587-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round587-b-") as bb:
  a,b=Path(aa),Path(bb);la=build_user_training_launch(*LEARNED,a/"learned");lb=build_user_training_launch(*LEARNED,b/"learned");ha=build_user_training_launch(*HYBRID,a/"hybrid");hb=build_user_training_launch(*HYBRID,b/"hybrid");deterministic=la["launch_id"]==lb["launch_id"] and ha["launch_id"]==hb["launch_id"] and all((a/k/n.name).read_bytes()==(b/k/n.name).read_bytes() for k in ("learned","hybrid") for n in (a/k).iterdir())
  wrong_confirmation=rejected(lambda:run_user_training_fit(a/"learned",a/"must-not-exist","WRONG",1)) and not (a/"must-not-exist").exists();controls={"cross_job_fit":rejected(lambda:build_user_training_launch(LEARNED[0],HYBRID[1],LEARNED[2],LEARNED[3],a/"cross-fit")),"cross_spec":rejected(lambda:build_user_training_launch(LEARNED[0],LEARNED[1],HYBRID[2],LEARNED[3],a/"cross-spec")),"cross_binding":rejected(lambda:build_user_training_launch(LEARNED[0],LEARNED[1],LEARNED[2],HYBRID[3],a/"cross-binding"))}
  leak=a/"leak";shutil.copytree(a/"learned",leak);p=leak/"fit_rows.jsonl";p.write_text(p.read_text().replace('"role":"train"','"role":"validation"',1));launch=json.loads((leak/"training_launch.json").read_text());launch["fit_payload"]["sha256"]=hashlib.sha256(p.read_bytes()).hexdigest();(leak/"training_launch.json").write_text(json.dumps(launch,separators=(",",":"),sort_keys=True)+"\n");rehash(leak,"fit_rows.jsonl");rehash(leak,"training_launch.json");controls["role_leakage"]=rejected(lambda:preflight_user_training_launch(leak))
  model=a/"model-tamper";shutil.copytree(a/"learned",model);(model/"initialized_model.safetensors").write_bytes(b"substituted");controls["checkpoint_tamper"]=rejected(lambda:preflight_user_training_launch(model));status=a/"status";shutil.copytree(a/"learned",status);x=json.loads((status/"status.json").read_text());x["execution_started"]=True;(status/"status.json").write_text(json.dumps(x,separators=(",",":"),sort_keys=True)+"\n");rehash(status,"status.json");controls["started_status"]=rejected(lambda:preflight_user_training_launch(status));controls["path_escape"]=rejected(lambda:build_user_training_launch(*LEARNED,ROOT.parent/"round587-outside"));existing=a/"existing";existing.mkdir();controls["existing_output"]=rejected(lambda:build_user_training_launch(*LEARNED,existing))
  source=(ROOT/"src"/"pytorch_user_training_runtime.py").read_text();runtime_present="loss.backward()" in source and "optimizer.step()" in source and "confirmation!=CONFIRMATION" in source;preflights=(la,ha);zero=all(x["fit_rows_verified"]==4 and x["execution_started"] is False and x["dataset_rows_consumed"]==x["backward_calls"]==x["optimizer_steps"]==x["training_calls"]==0 for x in preflights);passed=deterministic and la["launch_id"]!=ha["launch_id"] and wrong_confirmation and runtime_present and zero and all(controls.values())
  print(json.dumps({"passed":passed,"learned_launch_id":la["launch_id"],"hybrid_launch_id":ha["launch_id"],"relocation_deterministic":deterministic,"real_fit_entrypoint_present":runtime_present,"wrong_confirmation_rejected_before_output":wrong_confirmation,"controls":controls,"fit_rows_verified_each":4,"dataset_rows_consumed":0,"backward_calls":0,"optimizer_steps":0,"training_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
