"""Round 166 repeated-known-population bootstrap coverage Gauntlet."""
from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.bootstrap_coverage import audit,bootstrap_indices,population
from src.sealed_evaluation import canonical
CONFIG=ROOT/"configs"/"round166_bootstrap_coverage_audit.json";CLI=ROOT/"coverage_audit.py";EVIDENCE=ROOT/"data"/"round-166-bootstrap-coverage-audit.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def load(p):return json.loads(Path(p).read_text())
def main():
 cases=[];protocol=load(CONFIG);expected={"bca_fallback":True,"bootstrap_replicates":512,"clusters_per_population":18,"confidence_level":.9,"minimum_acceptable_coverage":.87,"populations":1000,"schema_version":"worldmodel-bootstrap-coverage-audit/1.0","seed":"round166-known-populations-v1","scenarios":["symmetric_gaussian","skewed_exponential","heteroscedastic_gaussian"]};assert protocol==expected
 cases.append(Case("frozen_known_population_protocol",True,{"populations":1000,"clusters":18,"replicates":512,"nominal_coverage":.9,"minimum_acceptable":.87,"fallback":"BCa"}))
 truths={name:population(name,0)[1]for name in protocol["scenarios"]};assert truths=={"symmetric_gaussian":.04,"skewed_exponential":2**.5*.04,"heteroscedastic_gaussian":((.02**2+.08**2)/2)**.5}
 cases.append(Case("analytically_known_rmse_targets",True,truths))
 core=audit(protocol);s=core["results"]["symmetric_gaussian"];assert s["percentile"]["covered"]==820 and s["percentile"]["empirical_coverage"]==.82 and s["percentile"]["wilson_95_interval"][1]<.9
 cases.append(Case("percentile_symmetric_undercoverage",True,{"covered":820,"coverage":.82,"wilson_95_interval":s["percentile"]["wilson_95_interval"]}))
 rates={name:core["results"][name]["percentile"]["empirical_coverage"]for name in protocol["scenarios"]};assert rates=={"symmetric_gaussian":.82,"skewed_exponential":.754,"heteroscedastic_gaussian":.835}
 cases.append(Case("percentile_cross_regime_failure",True,rates))
 bca={name:core["results"][name]["bca"]["empirical_coverage"]for name in protocol["scenarios"]};assert bca=={"symmetric_gaussian":.832,"skewed_exponential":.778,"heteroscedastic_gaussian":.864}and all(core["results"][name]["bca"]["wilson_95_interval"][1]<.9 for name in bca)
 cases.append(Case("bca_fallback_cross_regime_failure",True,bca))
 assert core["calibrated_authority"]=={"percentile":False,"bca":False}and core["accepted_method"]is None
 cases.append(Case("calibrated_authority_rejected",True,{"percentile_authorized":False,"bca_authorized":False,"accepted_method":None,"threshold_not_lowered":True}))
 indices=bootstrap_indices(protocol);assert indices.shape==(512,18)and indices.min()>=0 and indices.max()<18
 with tempfile.TemporaryDirectory(prefix="worldmodel-round166-")as raw:
  tmp=Path(raw);out1=tmp/"audit1";run1=subprocess.run([sys.executable,str(CLI),"--protocol",str(CONFIG),"--output",str(out1)],text=True,capture_output=True,timeout=30);assert run1.returncode==0,run1.stderr;out2=tmp/"audit2";run2=subprocess.run([sys.executable,str(CLI),"--protocol",str(CONFIG),"--output",str(out2)],text=True,capture_output=True,timeout=30);assert run2.returncode==0;assert(out1/"coverage_report.json").read_bytes()==(out2/"coverage_report.json").read_bytes();report=load(out1/"coverage_report.json")
  cases.append(Case("deterministic_cluster_index_and_report",True,{"index_shape":[512,18],"index_sha256":core["bootstrap_index_sha256"],"reports_byte_identical":True,"audit_id":report["audit_id"]}))
  overwrite=subprocess.run([sys.executable,str(CLI),"--protocol",str(CONFIG),"--output",str(out1)],text=True,capture_output=True,timeout=30);bad=tmp/"bad.json";mut={**protocol,"minimum_acceptable_coverage":.75};bad.write_bytes(canonical(mut));mutation=subprocess.run([sys.executable,str(CLI),"--protocol",str(bad),"--output",str(tmp/"bad-out")],text=True,capture_output=True,timeout=30);assert overwrite.returncode==mutation.returncode==2 and"output exists"in overwrite.stderr and"frozen contract"in mutation.stderr
  cases.append(Case("overwrite_and_threshold_mutation_refusals",True,{"overwrite":True,"coverage_threshold_mutation":True}))
  schema=load(ROOT/"schemas"/"bootstrap_coverage_report.schema.json");Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(report)
 source=(ROOT/"src"/"bootstrap_coverage.py").read_text()+(ROOT/"coverage_audit.py").read_text();assert all(token not in source for token in("fit(","optimizer","backward(",'add_parser("train")'))and report["status"]=={"coverage_calibrated":False,"training_access_allowed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}
 cases.append(Case("audit_only_authority_boundary",True,{"training_commands":0,"fitting_symbols":0,"training_calls":0,"coverage_calibrated":False,"hardware_approved":False}))
 assert len(cases)==9 and all(c.passed for c in cases);payload={"schema_version":"worldmodel-round166-evidence/1.0","round":166,"title":"Repeated-population bootstrap coverage audit","passed":True,"gates_passed":9,"gates_total":9,"training_calls":0,"project_complete":False,"accepted_claim":"nominal 90% percentile and BCa cluster-bootstrap RMSE intervals are not coverage-calibrated at 18 clusters under the audited regimes","cases":[asdict(c)for c in cases],"coverage_results":core["results"],"limits":["synthetic known distributions, not exhaustive physical error laws","fixed cluster count 18 and RMSE functional","Monte Carlo tolerance 0.87 does not replace formal coverage guarantees","descriptive Round 165 intervals remain available but uncalibrated"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
