"""Prediction-only submission and metric-only evaluation for sealed test openings."""
from __future__ import annotations
import hashlib,json,math,re
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .streaming_coverage import sha

SUBMISSION_SCHEMA="worldmodel-prediction-submission/1.0"
RESULT_SCHEMA="worldmodel-metric-evaluation/1.0"
STRATIFIED_SCHEMA="worldmodel-candidate-blind-stratified-evaluation/1.0"
FIELDS={"record_id","post_robot_position_m","post_object_position_m","post_object_velocity_m_s","contact_probability","normal_impulse_n_s"}

def _load(path:Path,label:str)->Any:
 try:return json.loads(path.read_text(encoding="utf-8"))
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError(f"{label} is unreadable")from exc
def _finite(x:Any)->bool:return isinstance(x,(int,float))and not isinstance(x,bool)and math.isfinite(x)
def _vector(x:Any)->bool:return isinstance(x,list)and len(x)==2 and all(_finite(v)for v in x)
def _opening(directory:Path):
 directory=directory.resolve();report=_load(directory/"opening_report.json","opening report");manifest=_load(directory/"artifact_manifest.json","opening manifest")
 if set(manifest.get("files",{}))!={"test_records.jsonl","opening_report.json"}:raise ContractValidationError("opening artifact set differs")
 if any(sha(directory/name)!=digest for name,digest in manifest["files"].items()):raise ContractValidationError("opening artifact integrity failure")
 if report.get("schema_version")!="worldmodel-evaluation-opening/1.0" or report.get("status",{}).get("evaluation_only")is not True:raise ContractValidationError("evaluation-only opening required")
 return directory,report
def _validate_predictions(items:Any,expected:int):
 if not isinstance(items,list)or len(items)!=expected:raise ContractValidationError("prediction count differs from opening")
 ids=set()
 for row in items:
  if not isinstance(row,Mapping)or set(row)!=FIELDS:raise ContractValidationError("prediction fields differ")
  rid=row["record_id"]
  if not isinstance(rid,str)or not rid or rid in ids:raise ContractValidationError("prediction record ids must be unique nonempty strings")
  ids.add(rid)
  if not all(_vector(row[k])for k in("post_robot_position_m","post_object_position_m","post_object_velocity_m_s")):raise ContractValidationError("prediction vectors must be finite 2-vectors")
  if not _finite(row["contact_probability"])or not 0<=row["contact_probability"]<=1:raise ContractValidationError("contact probability must be within [0,1]")
  if not _finite(row["normal_impulse_n_s"])or row["normal_impulse_n_s"]<0:raise ContractValidationError("predicted impulse must be finite and nonnegative")

def create_submission(opening_directory:Path,candidate_path:Path,predictions_path:Path,output:Path):
 _,opening=_opening(opening_directory);candidate=_load(candidate_path,"candidate identity");predictions=_load(predictions_path,"predictions")
 if output.exists():raise ContractValidationError("submission output exists; overwrite disabled")
 if not isinstance(candidate,Mapping)or set(candidate)!={"candidate_id","checkpoint_sha256"}:raise ContractValidationError("candidate identity fields differ")
 if not isinstance(candidate["candidate_id"],str)or not candidate["candidate_id"]or not isinstance(candidate["checkpoint_sha256"],str)or re.fullmatch(r"[0-9a-f]{64}",candidate["checkpoint_sha256"])is None:raise ContractValidationError("candidate identity is invalid")
 _validate_predictions(predictions,opening["test_records"])
 payload={"schema_version":SUBMISSION_SCHEMA,"candidate":dict(candidate),"opening":{"opening_id":opening["opening_id"],"reservation_id":opening["reservation_id"],"test_artifact_sha256":opening["test_artifact_sha256"],"records":opening["test_records"]},"predictions":predictions,"status":{"externally_generated":True,"targets_read":False,"training_access_allowed":False,"training_started":False,"evaluated":False}}
 payload["submission_id"]=hashlib.sha256(canonical(payload)).hexdigest()[:16];output.mkdir(parents=True);(output/"submission.json").write_bytes(canonical(payload));(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-prediction-submission-manifest/1.0","files":{"submission.json":sha(output/"submission.json")}}));return{"submission_id":payload["submission_id"],"candidate_id":candidate["candidate_id"],"predictions":len(predictions),"output":str(output),"status":payload["status"]}
def inspect_submission(directory:Path):
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json","submission manifest")
 if set(manifest.get("files",{}))!={"submission.json"}or sha(directory/"submission.json")!=manifest["files"]["submission.json"]:raise ContractValidationError("submission artifact integrity failure")
 p=_load(directory/"submission.json","submission");identity=p.get("submission_id");base={k:v for k,v in p.items()if k!="submission_id"}
 if set(p)!={"schema_version","candidate","opening","predictions","status","submission_id"}or p.get("schema_version")!=SUBMISSION_SCHEMA or identity!=hashlib.sha256(canonical(base)).hexdigest()[:16]:raise ContractValidationError("submission identity mismatch")
 if p.get("status")!={"externally_generated":True,"targets_read":False,"training_access_allowed":False,"training_started":False,"evaluated":False}:raise ContractValidationError("submission status boundary differs")
 candidate=p.get("candidate",{});opening=p.get("opening",{})
 if set(candidate)!={"candidate_id","checkpoint_sha256"}or not isinstance(candidate["candidate_id"],str)or not candidate["candidate_id"]or not isinstance(candidate["checkpoint_sha256"],str)or re.fullmatch(r"[0-9a-f]{64}",candidate["checkpoint_sha256"])is None:raise ContractValidationError("submission candidate identity is invalid")
 if set(opening)!={"opening_id","reservation_id","test_artifact_sha256","records"}or not all(isinstance(opening[k],str)and opening[k]for k in("opening_id","reservation_id","test_artifact_sha256"))or len(opening["test_artifact_sha256"])!=64 or not isinstance(opening["records"],int)or isinstance(opening["records"],bool)or opening["records"]<=0:raise ContractValidationError("submission opening identity is invalid")
 _validate_predictions(p.get("predictions"),p.get("opening",{}).get("records"));return p
def _rmse(values):return math.sqrt(sum(v*v for v in values)/len(values))
def _metrics(pairs):
 errors={k:[]for k in("robot_position_m","object_position_m","object_velocity_m_s","normal_impulse_n_s")};brier=[];correct=tp=fp=fn=0
 for target,pred in pairs:
  for name,key in(("robot_position_m","post_robot_position_m"),("object_position_m","post_object_position_m"),("object_velocity_m_s","post_object_velocity_m_s")):errors[name].extend(pred[key][i]-target[key][i]for i in range(2))
  errors["normal_impulse_n_s"].append(pred["normal_impulse_n_s"]-target["normal_impulse_n_s"]);y=int(target["contact_occurred"]);p=pred["contact_probability"];label=int(p>=.5);brier.append((p-y)**2);correct+=label==y;tp+=label==y==1;fp+=label==1 and y==0;fn+=label==0 and y==1
 units={"robot_position_m":"m","object_position_m":"m","object_velocity_m_s":"m/s","normal_impulse_n_s":"N*s"};metrics={name:{"rmse":_rmse(v),"mae":sum(abs(x)for x in v)/len(v),"unit":units[name]}for name,v in errors.items()};metrics["contact"]={"accuracy":correct/len(pairs),"brier":sum(brier)/len(brier),"precision":tp/(tp+fp)if tp+fp else 0.0,"recall":tp/(tp+fn)if tp+fn else 0.0,"threshold":0.5};return metrics
def _joined(opening_directory,submission_directory):
 opening_dir,opening=_opening(opening_directory);submission=inspect_submission(submission_directory);bound=submission["opening"]
 if bound!={"opening_id":opening["opening_id"],"reservation_id":opening["reservation_id"],"test_artifact_sha256":opening["test_artifact_sha256"],"records":opening["test_records"]}:raise ContractValidationError("submission is bound to a different opening")
 truth={}
 with(opening_dir/"test_records.jsonl").open(encoding="utf-8")as stream:
  for line in stream:
   row=json.loads(line);rid=row["record_id"]
   if rid in truth:raise ContractValidationError("duplicate target record id")
   truth[rid]=row
 predictions={row["record_id"]:row for row in submission["predictions"]}
 if set(predictions)!=set(truth):raise ContractValidationError("prediction ids do not exactly cover opened targets")
 return opening,submission,[(truth[rid],predictions[rid])for rid in sorted(truth)]
def evaluate_submission(opening_directory:Path,submission_directory:Path,output:Path):
 opening,submission,pairs=_joined(opening_directory,submission_directory)
 if output.exists():raise ContractValidationError("evaluation result output exists; overwrite disabled")
 bound=submission["opening"];metrics=_metrics(pairs)
 result={"schema_version":RESULT_SCHEMA,"submission_id":submission["submission_id"],"candidate":submission["candidate"],"opening":bound,"metrics":metrics,"status":{"evaluated":True,"metric_only":True,"training_access_allowed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}}
 result["evaluation_id"]=hashlib.sha256(canonical(result)).hexdigest()[:16];output.mkdir(parents=True);(output/"evaluation.json").write_bytes(canonical(result));(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-metric-evaluation-manifest/1.0","files":{"evaluation.json":sha(output/"evaluation.json")}}));return{"evaluation_id":result["evaluation_id"],"submission_id":result["submission_id"],"candidate_id":result["candidate"]["candidate_id"],"metrics":metrics,"output":str(output),"status":result["status"]}
def evaluate_stratified(opening_directory:Path,submission_directory:Path,protocol_path:Path,output:Path):
 if output.exists():raise ContractValidationError("stratified evaluation output exists; overwrite disabled")
 protocol=_load(protocol_path.resolve(),"stratification protocol");expected={"schema_version":"worldmodel-stratification-protocol/1.0","dimensions":["mechanism","contact_regime","rollout_depth"],"minimum_support":15,"contact_threshold":0.5,"candidate_blind":True}
 if protocol!=expected:raise ContractValidationError("stratification protocol differs from frozen contract")
 opening,submission,pairs=_joined(opening_directory,submission_directory);groups={"mechanism":{},"contact_regime":{},"rollout_depth":{}}
 for target,pred in pairs:
  labels={"mechanism":"mechanism-"+hashlib.sha256(canonical(target["mechanism_fingerprint"])).hexdigest()[:12],"contact_regime":"contact"if target["contact_occurred"]else"noncontact","rollout_depth":f"depth-{target['branch_depth']:02d}"}
  for dimension,label in labels.items():groups[dimension].setdefault(label,[]).append((target,pred))
 strata={}
 for dimension,values in groups.items():
  strata[dimension]={}
  for label,items in sorted(values.items()):strata[dimension][label]={"support":len(items),"sufficient_support":len(items)>=protocol["minimum_support"],"metrics":_metrics(items)if len(items)>=protocol["minimum_support"]else None}
 report={"schema_version":STRATIFIED_SCHEMA,"protocol_sha256":sha(protocol_path),"test_artifact_sha256":opening["test_artifact_sha256"],"records":len(pairs),"minimum_support":protocol["minimum_support"],"aggregate":_metrics(pairs),"strata":strata,"status":{"candidate_blind":True,"metric_only":True,"training_access_allowed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}}
 report["report_id"]=hashlib.sha256(canonical(report)).hexdigest()[:16];lineage={"schema_version":"worldmodel-private-evaluation-lineage/1.0","report_id":report["report_id"],"submission_id":submission["submission_id"],"candidate":submission["candidate"],"opening_id":opening["opening_id"]};lineage["lineage_id"]=hashlib.sha256(canonical(lineage)).hexdigest()[:16];output.mkdir(parents=True);(output/"candidate_blind_report.json").write_bytes(canonical(report));(output/"private_lineage.json").write_bytes(canonical(lineage));(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-stratified-evaluation-manifest/1.0","files":{name:sha(output/name)for name in("candidate_blind_report.json","private_lineage.json")}}));return{"report_id":report["report_id"],"lineage_id":lineage["lineage_id"],"records":len(pairs),"strata":{k:len(v)for k,v in strata.items()},"output":str(output),"status":report["status"]}
def inspect_stratified(directory:Path):
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json","stratified evaluation manifest");names={"candidate_blind_report.json","private_lineage.json"}
 if set(manifest.get("files",{}))!=names or any(sha(directory/name)!=manifest["files"][name]for name in names):raise ContractValidationError("stratified evaluation artifact integrity failure")
 report=_load(directory/"candidate_blind_report.json","candidate-blind report");lineage=_load(directory/"private_lineage.json","private evaluation lineage");report_id=report.get("report_id");lineage_id=lineage.get("lineage_id")
 if report_id!=hashlib.sha256(canonical({k:v for k,v in report.items()if k!="report_id"})).hexdigest()[:16]:raise ContractValidationError("candidate-blind report identity mismatch")
 if lineage_id!=hashlib.sha256(canonical({k:v for k,v in lineage.items()if k!="lineage_id"})).hexdigest()[:16]or lineage.get("report_id")!=report_id:raise ContractValidationError("private evaluation lineage mismatch")
 if any(key in report for key in("candidate","submission_id","checkpoint_sha256","candidate_id"))or report.get("status",{}).get("candidate_blind")is not True:raise ContractValidationError("candidate-blind report discloses private identity")
 return{"report":report,"artifacts_verified":2,"private_lineage_verified":True}
def _scalar_metrics(items):
 m=_metrics(items);return{"object_position_rmse_m":m["object_position_m"]["rmse"],"object_velocity_rmse_m_s":m["object_velocity_m_s"]["rmse"],"normal_impulse_rmse_n_s":m["normal_impulse_n_s"]["rmse"],"contact_brier":m["contact"]["brier"]}
def _percentile(values,q):
 values=sorted(values);position=(len(values)-1)*q;low=int(math.floor(position));high=int(math.ceil(position));return values[low]if low==high else values[low]*(high-position)+values[high]*(position-low)
def _cluster_intervals(items,protocol):
 grouped={}
 for pair in items:grouped.setdefault(pair[0][protocol["cluster_field"]],[]).append(pair)
 clusters=sorted(grouped);point=_scalar_metrics(items);draws={key:[]for key in point}
 for replicate in range(protocol["bootstrap_replicates"]):
  sampled=[]
  for draw in range(len(clusters)):
   digest=hashlib.sha256(f"{protocol['seed']}|{replicate}|{draw}".encode()).digest();sampled.extend(grouped[clusters[int.from_bytes(digest[:8],'big')%len(clusters)]])
  values=_scalar_metrics(sampled)
  for key,value in values.items():draws[key].append(value)
 alpha=(1-protocol["confidence_level"])/2;units={"object_position_rmse_m":"m","object_velocity_rmse_m_s":"m/s","normal_impulse_rmse_n_s":"N*s","contact_brier":"1"};return{"rows":len(items),"clusters":len(clusters),"sufficient_support":len(items)>=protocol["minimum_rows"]and len(clusters)>=protocol["minimum_clusters"],"estimates":{key:{"point":point[key],"lower":_percentile(draws[key],alpha),"upper":_percentile(draws[key],1-alpha),"unit":units[key]}for key in point}}
def evaluate_cluster_bootstrap(opening_directory:Path,submission_directory:Path,protocol_path:Path,output:Path):
 if output.exists():raise ContractValidationError("cluster-bootstrap output exists; overwrite disabled")
 protocol=_load(protocol_path.resolve(),"cluster-bootstrap protocol");expected={"schema_version":"worldmodel-cluster-bootstrap-protocol/1.0","cluster_field":"causal_group_id","dimensions":["mechanism","contact_regime","rollout_depth"],"minimum_rows":15,"minimum_clusters":8,"bootstrap_replicates":512,"confidence_level":.9,"seed":"round165-cluster-bootstrap-v1","candidate_blind":True}
 if protocol!=expected:raise ContractValidationError("cluster-bootstrap protocol differs from frozen contract")
 opening,submission,pairs=_joined(opening_directory,submission_directory);groups={"mechanism":{},"contact_regime":{},"rollout_depth":{}}
 for target,pred in pairs:
  labels={"mechanism":"mechanism-"+hashlib.sha256(canonical(target["mechanism_fingerprint"])).hexdigest()[:12],"contact_regime":"contact"if target["contact_occurred"]else"noncontact","rollout_depth":f"depth-{target['branch_depth']:02d}"}
  for dimension,label in labels.items():groups[dimension].setdefault(label,[]).append((target,pred))
 def summarize(items):
  result=_cluster_intervals(items,protocol)
  if not result["sufficient_support"]:result["estimates"]=None
  return result
 report={"schema_version":"worldmodel-candidate-blind-cluster-bootstrap-evaluation/1.0","protocol_sha256":sha(protocol_path),"test_artifact_sha256":opening["test_artifact_sha256"],"records":len(pairs),"bootstrap":{"resampling_unit":"causal_group_id","replicates":protocol["bootstrap_replicates"],"confidence_level":protocol["confidence_level"],"seed":protocol["seed"],"minimum_rows":protocol["minimum_rows"],"minimum_clusters":protocol["minimum_clusters"]},"aggregate":summarize(pairs),"strata":{dimension:{label:summarize(items)for label,items in sorted(values.items())}for dimension,values in groups.items()},"status":{"candidate_blind":True,"metric_only":True,"cluster_aware":True,"coverage_calibrated":False,"training_access_allowed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}}
 report["report_id"]=hashlib.sha256(canonical(report)).hexdigest()[:16];lineage={"schema_version":"worldmodel-private-evaluation-lineage/1.0","report_id":report["report_id"],"submission_id":submission["submission_id"],"candidate":submission["candidate"],"opening_id":opening["opening_id"]};lineage["lineage_id"]=hashlib.sha256(canonical(lineage)).hexdigest()[:16];output.mkdir(parents=True);(output/"candidate_blind_report.json").write_bytes(canonical(report));(output/"private_lineage.json").write_bytes(canonical(lineage));(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-cluster-bootstrap-evaluation-manifest/1.0","files":{name:sha(output/name)for name in("candidate_blind_report.json","private_lineage.json")}}));return{"report_id":report["report_id"],"lineage_id":lineage["lineage_id"],"records":len(pairs),"bootstrap_replicates":protocol["bootstrap_replicates"],"output":str(output),"status":report["status"]}
__all__=["create_submission","evaluate_cluster_bootstrap","evaluate_submission","evaluate_stratified","inspect_stratified","inspect_submission"]
