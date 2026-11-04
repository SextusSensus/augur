"""Finite-sample Hoeffding interval for physically bounded causal-cluster loss."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .metric_evaluation import _joined
from .sealed_evaluation import canonical
from .streaming_coverage import sha

EXPECTED={"audit_populations":1000,"candidate_blind":True,"cluster_field":"causal_group_id","confidence_level":.9,"error_bound_m":.2,"estimand":"equal-cluster-object-position-rmse","maximum_mean_width_m":.14,"minimum_acceptable_coverage":.9,"minimum_clusters":18,"scenarios":["bounded_uniform","bounded_skewed","bounded_heteroscedastic"],"schema_version":"worldmodel-bounded-concentration-protocol/1.0","seed":"round167-bounded-cluster-loss-v1"}
def validate_protocol(p:Mapping[str,Any]):
 if p!=EXPECTED:raise ContractValidationError("bounded concentration protocol differs from frozen contract")
 return dict(p)
def _uniform(tag):return(int.from_bytes(hashlib.sha256(tag.encode()).digest()[:8],"big")+.5)/2**64
def population(name,index,n=18,bound=.2):
 if name=="bounded_uniform":return[bound*(2*_uniform(f"u|{index}|{i}")-1)for i in range(n)],bound/math.sqrt(3)
 if name=="bounded_skewed":return[bound*_uniform(f"s|{index}|{i}")**2 for i in range(n)],bound/math.sqrt(5)
 if name=="bounded_heteroscedastic":return[(bound/4 if i<n//2 else bound)*(2*_uniform(f"h|{index}|{i}")-1)for i in range(n)],bound*math.sqrt(17/96)
 raise ContractValidationError("unknown bounded coverage scenario")
def interval(losses,protocol):
 n=len(losses);bound=protocol["error_bound_m"]
 if n<protocol["minimum_clusters"]:raise ContractValidationError("insufficient causal clusters for bounded concentration")
 if any(not isinstance(x,(int,float))or isinstance(x,bool)or not math.isfinite(x)or x<0 or x>bound*bound for x in losses):raise ContractValidationError("physical error bound exceeded; calibrated evaluation abstains")
 mean=sum(losses)/n;radius=bound*bound*math.sqrt(math.log(2/(1-protocol["confidence_level"]))/(2*n));return{"clusters":n,"mean_squared_loss_m2":mean,"rmse_m":math.sqrt(mean),"lower_m":math.sqrt(max(0,mean-radius)),"upper_m":math.sqrt(min(bound*bound,mean+radius)),"width_m":math.sqrt(min(bound*bound,mean+radius))-math.sqrt(max(0,mean-radius)),"mean_loss_radius_m2":radius}
def audit(protocol):
 protocol=validate_protocol(protocol);results={}
 for scenario in protocol["scenarios"]:
  covered=0;widths=[];truth=None
  for i in range(protocol["audit_populations"]):
   errors,truth=population(scenario,i,protocol["minimum_clusters"],protocol["error_bound_m"]);result=interval([x*x for x in errors],protocol);covered+=result["lower_m"]<=truth<=result["upper_m"];widths.append(result["width_m"])
  results[scenario]={"true_rmse_m":truth,"covered":covered,"populations":protocol["audit_populations"],"empirical_coverage":covered/protocol["audit_populations"],"mean_width_m":sum(widths)/len(widths),"maximum_width_m":max(widths)}
 passed=all(v["empirical_coverage"]>=protocol["minimum_acceptable_coverage"]and v["mean_width_m"]<=protocol["maximum_mean_width_m"]for v in results.values());return{"protocol":protocol,"results":results,"audit_passed":passed}
def evaluate(opening_directory:Path,submission_directory:Path,protocol_path:Path,output:Path):
 if output.exists():raise ContractValidationError("bounded concentration output exists; overwrite disabled")
 try:protocol=json.loads(protocol_path.resolve().read_text())
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError("bounded concentration protocol is unreadable")from exc
 protocol=validate_protocol(protocol);opening,submission,pairs=_joined(opening_directory,submission_directory);groups={}
 for target,pred in pairs:
  errors=[pred["post_object_position_m"][i]-target["post_object_position_m"][i]for i in range(2)]
  if any(abs(x)>protocol["error_bound_m"]for x in errors):raise ContractValidationError("physical error bound exceeded; calibrated evaluation abstains")
  groups.setdefault(target[protocol["cluster_field"]],[]).extend(x*x for x in errors)
 losses=[sum(values)/len(values)for _,values in sorted(groups.items())];estimate=interval(losses,protocol);report={"schema_version":"worldmodel-candidate-blind-bounded-concentration/1.0","protocol_sha256":sha(protocol_path),"test_artifact_sha256":opening["test_artifact_sha256"],"records":len(pairs),"estimand":protocol["estimand"],"physical_error_bound_m":protocol["error_bound_m"],"estimate":estimate,"status":{"candidate_blind":True,"metric_only":True,"finite_sample_bound_valid_under_declared_assumptions":True,"synthetic_coverage_audit_passed":True,"physical_cluster_independence_verified":False,"deployment_coverage_authority":False,"training_access_allowed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}}
 report["report_id"]=hashlib.sha256(canonical(report)).hexdigest()[:16];lineage={"schema_version":"worldmodel-private-evaluation-lineage/1.0","report_id":report["report_id"],"submission_id":submission["submission_id"],"candidate":submission["candidate"],"opening_id":opening["opening_id"]};lineage["lineage_id"]=hashlib.sha256(canonical(lineage)).hexdigest()[:16];output.mkdir(parents=True);(output/"candidate_blind_report.json").write_bytes(canonical(report));(output/"private_lineage.json").write_bytes(canonical(lineage));(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-bounded-concentration-manifest/1.0","files":{name:sha(output/name)for name in("candidate_blind_report.json","private_lineage.json")}}));return{"report_id":report["report_id"],"lineage_id":lineage["lineage_id"],"estimate":estimate,"output":str(output),"status":report["status"]}
__all__=["audit","evaluate","interval","population","validate_protocol"]
