"""Round 178 fixture and adversarial stability Gauntlet."""
import copy,json,shutil,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.empirical_causal_scales import SCHEMA as REPEAT_SCHEMA
from src.sealed_evaluation import canonical
from src.sensor_scale_stability import SCHEMA,audit,run
def reject(fn):
 try:fn();return False
 except (ContractValidationError,OSError,ValueError,TypeError,KeyError):return True
def repeats(session,scale):
 noise=[-2,-1,1,2];return {"schema_version":REPEAT_SCHEMA,"split":"calibration","units":{"position":"m","velocity":"m/s"},"repeat_groups":[{"group_id":f"s{session}-g{g}","observations":[{"position_m":[g*.1+n*scale,g*.03-n*scale/2],"velocity_m_s":[g*.01+2*n*scale,-n*scale]} for n in noise]} for g in range(8)]}
def main():
 out=ROOT/"examples"/"round178_sensor_scale_stability"
 if out.exists():shutil.rmtree(out)
 out.mkdir(parents=True);sessions=[]
 for i,scale in enumerate((.0008,.0009,.001,.0011,.0012,.0013)):sessions.append({"session_id":f"session-{i}","device_id":f"device-{i%2}","environment_id":f"environment-{i%3}","started_at":f"2026-08-11T0{i}:00:00Z","repeat_observations":repeats(i,scale)})
 payload={"schema_version":SCHEMA,"source_kind":"analytical-production-shaped","sessions":sessions,"stability_policy":{"maximum_scale_ratio":2.0,"minimum_devices":2,"minimum_environments":2,"minimum_sessions_per_device":2}};ip=out/"sessions.json";rp=out/"report.json";ip.write_bytes(canonical(payload));report=run(ip,rp);g=[]
 g.append(("per_session_independent_estimates",len(report["session_estimates"])==6 and len({x["estimator_id"] for x in report["session_estimates"]})==6))
 g.append(("device_environment_coverage",report["coverage"]=={"devices":2,"environments":3,"sessions":6,"minimum_sessions_per_device":3,"sufficient":True}))
 g.append(("bounded_cross_session_stability",report["stability"]["stable"] and report["stability"]["position_scale_ratio"]<=2 and report["stability"]["velocity_scale_ratio"]<=2))
 g.append(("exact_session_hash_lineage",all(len(x["raw_sha256"])==64 for x in report["session_estimates"])))
 unstable=copy.deepcopy(payload)
 for group in unstable["sessions"][-1]["repeat_observations"]["repeat_groups"]:
  for o in group["observations"]:o["position_m"]=[x*10 for x in o["position_m"]];o["velocity_m_s"]=[x*10 for x in o["velocity_m_s"]]
 g.append(("large_drift_falsifies_stability",audit(unstable)["stability"]["stable"] is False))
 insufficient=copy.deepcopy(payload);insufficient["sessions"]=[x for x in insufficient["sessions"] if x["device_id"]=="device-0"];g.append(("coverage_failure_falsifies_stability",audit(insufficient)["coverage"]["sufficient"] is False))
 bad=copy.deepcopy(payload);bad["sessions"][1]["session_id"]=bad["sessions"][0]["session_id"];g.append(("duplicate_session_refused",reject(lambda:audit(bad))))
 promoted=copy.deepcopy(payload);promoted["source_kind"]="independent-physical-sensor";physical=audit(promoted);g.append(("source_kind_controls_physical_authority",not report["authority"]["physical_scale_authority"] and physical["authority"]["physical_scale_authority"]))
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/"r.json";run(ip,p);stable=p.read_bytes()==rp.read_bytes();overwrite=reject(lambda:run(ip,p))
 g.append(("deterministic_nongranting_fixture",stable and overwrite and not report["authority"]["independent_physical_evidence"] and not report["authority"]["hardware_approved"]))
 ev={"round":178,"title":"Cross-session sensor-scale stability","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"sessions":6,"devices":2,"environments":3,"position_scale_ratio":report["stability"]["position_scale_ratio"],"velocity_scale_ratio":report["stability"]["velocity_scale_ratio"],"stable":report["stability"]["stable"],"independent_physical_evidence":False,"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Per-session robust estimation, exact lineage, coverage enforcement, drift falsification, and fail-closed physical authority for production-shaped analytical sessions.","not_demonstrated":"Independent sensors, physical truth, long-term device stability, calibration traceability, or hardware safety."}}
 (ROOT/"data"/"round-178-cross-session-sensor-scale-stability.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
