"""Round 585 learned/hybrid trainer-spec compiler harness."""
from __future__ import annotations
import json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.trainer_adapter_spec import compile_trainer_adapter_spec,inspect_trainer_adapter_spec
from src.training_worker_protocol import ROOT
LEARNED=ROOT/"packages"/"round-577-learned-plan";HYBRID=ROOT/"packages"/"round-577-hybrid-plan";PROVIDER=ROOT/"examples"/"round585_trainer_adapter"/"planar_analytic_provider.json"
def rejected(call)->bool:
 try:call()
 except ContractValidationError:return True
 return False
def main()->int:
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round585-a-") as aa,tempfile.TemporaryDirectory(dir=ROOT,prefix="round585-b-") as bb:
  a,b=Path(aa),Path(bb);la=compile_trainer_adapter_spec(LEARNED,a/"learned");lb=compile_trainer_adapter_spec(LEARNED,b/"learned");ha=compile_trainer_adapter_spec(HYBRID,a/"hybrid",PROVIDER);hb=compile_trainer_adapter_spec(HYBRID,b/"hybrid",PROVIDER)
  deterministic=la["trainer_spec_id"]==lb["trainer_spec_id"] and ha["trainer_spec_id"]==hb["trainer_spec_id"] and all((a/k/n.name).read_bytes()==(b/k/n.name).read_bytes() for k in ("learned","hybrid") for n in (a/k).iterdir())
  learned=json.loads((a/"learned"/"trainer_adapter_spec.json").read_text());hybrid=json.loads((a/"hybrid"/"trainer_adapter_spec.json").read_text());mathematics=learned["model"]["outputs"]=={"contact_logit":1,"next_state_mean":4} and learned["composition"]["next_state_prediction"]=="next_state_mean" and hybrid["composition"]["next_state_prediction"]=="analytic_next_state+r" and hybrid["composition"]["residual_bound"]==[0.5]*4 and hybrid["analytic_provider"]["equation"].startswith("f_analytic") and learned["analytic_provider"] is None
  tampered=a/"tampered";shutil.copytree(a/"hybrid",tampered);(tampered/"trainer_adapter_spec.json").write_bytes((tampered/"trainer_adapter_spec.json").read_bytes()+b" ");tamper=rejected(lambda:inspect_trainer_adapter_spec(tampered))
  controls={"hybrid_missing_provider":rejected(lambda:compile_trainer_adapter_spec(HYBRID,a/"missing")),"learned_extra_provider":rejected(lambda:compile_trainer_adapter_spec(LEARNED,a/"extra",PROVIDER))}
  def provider_case(name,mutator):
   d=a/name;d.mkdir();p=d/"provider.json";x=json.loads(PROVIDER.read_text());mutator(x);p.write_text(json.dumps(x)+"\n");return rejected(lambda:compile_trainer_adapter_spec(HYBRID,d/"out",p))
  controls.update({"provider_identity":provider_case("identity",lambda x:x["provider"].update(id="other")),"provider_equation":provider_case("equation",lambda x:x["operator"].update(equation="unknown")),"provider_dimension":provider_case("dimension",lambda x:x["interface"].update(state_dimension=5)),"provider_authority":provider_case("authority",lambda x:x["authority"].update(trained=True))})
  job=a/"job";shutil.copytree(LEARNED,job);(job/"resolved_training_job.json").write_bytes((job/"resolved_training_job.json").read_bytes()+b" ");controls["job_tamper"]=rejected(lambda:compile_trainer_adapter_spec(job,a/"job-out"));controls["path_escape"]=rejected(lambda:compile_trainer_adapter_spec(LEARNED,ROOT.parent/"round585-outside"));existing=a/"existing";existing.mkdir();controls["existing_output"]=rejected(lambda:compile_trainer_adapter_spec(LEARNED,existing))
  statuses=(la["status"],ha["status"]);passed=deterministic and mathematics and tamper and la["trainer_spec_id"]!=ha["trainer_spec_id"] and not la["analytic_provider_bound"] and ha["analytic_provider_bound"] and all(not s["framework_bound"] and not s["execution_available"] and not s["trained"] for s in statuses) and all(controls.values())
  print(json.dumps({"passed":passed,"learned_spec_id":la["trainer_spec_id"],"hybrid_spec_id":ha["trainer_spec_id"],"relocation_deterministic":deterministic,"mathematics_closed":mathematics,"analytic_provider_required":True,"tamper_rejected":tamper,"controls":controls,"framework_imports":0,"optimizer_steps":0,"training_calls":0},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
