"""Repeated-known-population coverage audit for causal-cluster RMSE intervals."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from statistics import NormalDist
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .streaming_coverage import sha

EXPECTED={"schema_version":"worldmodel-bootstrap-coverage-audit/1.0","bca_fallback":True,"bootstrap_replicates":512,"clusters_per_population":18,"confidence_level":.9,"minimum_acceptable_coverage":.87,"populations":1000,"seed":"round166-known-populations-v1","scenarios":["symmetric_gaussian","skewed_exponential","heteroscedastic_gaussian"]}
ND=NormalDist()
def validate_protocol(value:Mapping[str,Any]):
 if value!=EXPECTED:raise ContractValidationError("bootstrap coverage protocol differs from frozen contract")
 return dict(value)
def _uniform(tag:str)->float:return(int.from_bytes(hashlib.sha256(tag.encode()).digest()[:8],"big")+.5)/2**64
def _normal(tag:str)->float:return math.sqrt(-2*math.log(max(_uniform(tag+"|a"),1e-15)))*math.cos(2*math.pi*_uniform(tag+"|b"))
def population(scenario:str,index:int,n:int=18):
 if scenario=="symmetric_gaussian":return np.asarray([.04*_normal(f"sym|{index}|{i}")for i in range(n)]),.04
 if scenario=="skewed_exponential":return np.asarray([-.04*math.log(max(_uniform(f"skew|{index}|{i}"),1e-15))for i in range(n)]),math.sqrt(2)*.04
 if scenario=="heteroscedastic_gaussian":return np.asarray([(.02 if i<n//2 else.08)*_normal(f"het|{index}|{i}")for i in range(n)]),math.sqrt((.02**2+.08**2)/2)
 raise ContractValidationError("unknown coverage scenario")
def bootstrap_indices(protocol:Mapping[str,Any]):
 n=protocol["clusters_per_population"];return np.asarray([[int.from_bytes(hashlib.sha256(f"{protocol['seed']}|{b}|{j}".encode()).digest()[:8],"big")%n for j in range(n)]for b in range(protocol["bootstrap_replicates"])],dtype=np.int64)
def _wilson(successes:int,total:int,z:float=1.959963984540054):
 p=successes/total;den=1+z*z/total;center=(p+z*z/(2*total))/den;radius=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/den;return[center-radius,center+radius]
def intervals(values:np.ndarray,indices:np.ndarray,confidence:float):
 theta=float(np.sqrt(np.mean(values**2)));boot=np.sqrt(np.mean(values[indices]**2,axis=1));alpha=(1-confidence)/2;percentile=np.quantile(boot,[alpha,1-alpha],method="linear");fraction=min(1-1/(2*len(boot)),max(1/(2*len(boot)),float(np.mean(boot<theta))));z0=ND.inv_cdf(fraction);jack=np.asarray([np.sqrt(np.mean(np.delete(values,i)**2))for i in range(len(values))]);mean=float(np.mean(jack));den=6*float(np.sum((mean-jack)**2))**1.5;acc=float(np.sum((mean-jack)**3))/den if den else 0.;adjusted=[]
 for q in(alpha,1-alpha):
  z=ND.inv_cdf(q);adjusted.append(ND.cdf(z0+(z0+z)/(1-acc*(z0+z))))
 bca=np.quantile(boot,adjusted,method="linear");return theta,percentile,bca
def audit(protocol:Mapping[str,Any]):
 protocol=validate_protocol(protocol);indices=bootstrap_indices(protocol);results={}
 for scenario in protocol["scenarios"]:
  hits={"percentile":0,"bca":0};widths={"percentile":[],"bca":[]};truth=None
  for p in range(protocol["populations"]):
   values,truth=population(scenario,p,protocol["clusters_per_population"]);_,percentile,bca=intervals(values,indices,protocol["confidence_level"])
   for name,bounds in(("percentile",percentile),("bca",bca)):hits[name]+=int(bounds[0]<=truth<=bounds[1]);widths[name].append(float(bounds[1]-bounds[0]))
  results[scenario]={"true_rmse":truth,**{name:{"covered":hits[name],"populations":protocol["populations"],"empirical_coverage":hits[name]/protocol["populations"],"wilson_95_interval":_wilson(hits[name],protocol["populations"]),"mean_interval_width":float(np.mean(widths[name]))}for name in hits}}
 calibrated={method:all(results[s][method]["empirical_coverage"]>=protocol["minimum_acceptable_coverage"]for s in results)for method in("percentile","bca")};return{"protocol":protocol,"results":results,"calibrated_authority":calibrated,"accepted_method":next((m for m,v in calibrated.items()if v),None),"bootstrap_index_sha256":hashlib.sha256(indices.tobytes()).hexdigest()}
def write_audit(protocol_path:Path,output:Path):
 protocol_path=protocol_path.resolve();output=output.resolve()
 if output.exists():raise ContractValidationError("coverage audit output exists; overwrite disabled")
 try:protocol=json.loads(protocol_path.read_text())
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError("coverage audit protocol is unreadable")from exc
 core=audit(protocol);report={"schema_version":"worldmodel-bootstrap-coverage-report/1.0","protocol_sha256":sha(protocol_path),**core,"status":{"coverage_calibrated":core["accepted_method"]is not None,"training_access_allowed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}};report["audit_id"]=hashlib.sha256(canonical(report)).hexdigest()[:16];output.mkdir(parents=True);(output/"coverage_report.json").write_bytes(canonical(report));(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-bootstrap-coverage-report-manifest/1.0","files":{"coverage_report.json":sha(output/"coverage_report.json")}}));return{"audit_id":report["audit_id"],"accepted_method":report["accepted_method"],"calibrated_authority":report["calibrated_authority"],"output":str(output),"status":report["status"]}
__all__=["audit","bootstrap_indices","intervals","population","validate_protocol","write_audit"]
