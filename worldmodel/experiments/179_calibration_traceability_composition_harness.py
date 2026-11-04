"""Round 179 fixture and adversarial calibration-traceability Gauntlet."""
import copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.calibration_traceability import SCHEMA,run,verify
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
def reject(fn):
 try:fn();return False
 except (ContractValidationError,OSError,ValueError,TypeError,KeyError):return True
def main():
 subprocess.run([sys.executable,str(ROOT/"experiments"/"178_cross_session_sensor_scale_stability_harness.py")],check=True,capture_output=True);collection=json.loads((ROOT/"examples"/"round178_sensor_scale_stability"/"sessions.json").read_text());out=ROOT/"examples"/"round179_calibration_traceability"
 if out.exists():shutil.rmtree(out)
 out.mkdir(parents=True);h=lambda x:hashlib.sha256(x.encode()).hexdigest();standards=[{"standard_id":"position-standard","quantity":"position","unit":"m","value":1.0,"uncertainty":1e-6,"artifact_sha256":h("position")},{"standard_id":"velocity-standard","quantity":"velocity","unit":"m/s","value":1.0,"uncertainty":2e-6,"artifact_sha256":h("velocity")}];certs=[]
 for d in ("device-0","device-1"):certs.append({"certificate_id":f"certificate-{d}","device_id":d,"position_standard_id":"position-standard","velocity_standard_id":"velocity-standard","issued_at":"2026-08-01T00:00:00Z","expires_at":"2026-09-01T00:00:00Z","position_uncertainty_m":.0001,"velocity_uncertainty_m_s":.0002,"artifact_sha256":h(d)})
 payload={"schema_version":SCHEMA,"source_kind":"analytical-production-shaped","reference_standards":standards,"certificates":certs,"session_bindings":[{"session_id":s["session_id"],"certificate_id":f"certificate-{s['device_id']}"} for s in collection["sessions"]],"sensor_session_collection":collection};ip=out/"package.json";rp=out/"report.json";ip.write_bytes(canonical(payload));report=run(ip,rp);g=[]
 g.append(("complete_session_certificate_binding",len(report["verified_session_bindings"])==6 and report["traceability"]["structurally_complete"]))
 g.append(("si_reference_standard_traceability",report["traceability"]["standards"]==2 and all(len(s["artifact_sha256"])==64 for s in standards)))
 g.append(("validity_and_device_match",all(x["valid_at_acquisition"] for x in report["verified_session_bindings"])))
 g.append(("uncertainty_budgets_pass",all(x["uncertainty_budget_passed"] for x in report["verified_session_bindings"])))
 attacks=[]
 for kind in ("expired","device","missing","uncertainty","unit","hash"):
  bad=copy.deepcopy(payload)
  if kind=="expired":bad["certificates"][0]["expires_at"]="2026-08-05T00:00:00Z"
  elif kind=="device":bad["certificates"][0]["device_id"]="other"
  elif kind=="missing":bad["session_bindings"].pop()
  elif kind=="uncertainty":bad["certificates"][0]["position_uncertainty_m"]=1
  elif kind=="unit":bad["reference_standards"][0]["unit"]="cm"
  else:bad["certificates"][0]["artifact_sha256"]="bad"
  attacks.append(reject(lambda b=bad:verify(b)))
 g.append(("traceability_attacks_refused",all(attacks)))
 g.append(("numerical_stability_composed",report["authority"]["numerically_stable"] is True))
 g.append(("analytical_chain_cannot_grant_authority",not report["traceability"]["independent_metrology_chain"] and not report["authority"]["physical_scale_authority"]))
 promoted=copy.deepcopy(payload);promoted["source_kind"]="independent-metrology-chain";promoted["sensor_session_collection"]["source_kind"]="independent-physical-sensor";g.append(("independent_conjunction_is_explicit",verify(promoted)["authority"]["physical_scale_authority"] is True))
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/"r.json";run(ip,p);stable=p.read_bytes()==rp.read_bytes();overwrite=reject(lambda:run(ip,p))
 g.append(("deterministic_nongranting_fixture",stable and overwrite and not report["authority"]["hardware_approved"]))
 ev={"round":179,"title":"Calibration traceability composition","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"standards":2,"certificates":2,"verified_sessions":6,"traceability_attacks_rejected":sum(attacks),"numerically_stable":True,"independent_metrology_chain":False,"physical_scale_authority":False,"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Exact device-certificate-session composition, SI reference artifacts, validity and uncertainty budgets, numerical-stability conjunction, and fail-closed analytical authority.","not_demonstrated":"An independent metrology provider, genuine calibration artifacts, physical sensors, accredited uncertainty, or hardware safety."}}
 (ROOT/"data"/"round-179-calibration-traceability-composition.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
