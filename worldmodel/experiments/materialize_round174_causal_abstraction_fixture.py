"""Materialize analytical reconvergent, persistent, and rare-risk branches."""
import json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multi_horizon_causal_abstraction import INPUT_SCHEMA,_identity,run
from src.sealed_evaluation import canonical
def rollout(velocities,constraint=0.0):
    p=[0.0,0.0];v=[0.0,0.0];out=[]
    for depth,nv in enumerate(velocities,1):
        np=[p[i]+.5*(v[i]+nv[i])*.2 for i in range(2)];imp=[nv[i]-v[i] for i in range(2)]
        out.append({"depth":depth,"position_m":np,"velocity_m_s":nv,"net_impulse_n_s":imp,"constraint_probability":constraint});p=np;v=nv
    return out
def main():
    out=ROOT/"examples"/"round174_multi_horizon_causal_abstraction"
    if out.exists():shutil.rmtree(out)
    out.mkdir(parents=True);zero=[[0.0,0.0] for _ in range(9)]
    micro_a=[[.01,0.0],[-.01,0.0],[0.0,0.0]]+zero[:6];micro_b=[[.005,0.0],[-.005,0.0],[0.0,0.0]]+zero[:6];persistent=[[.2,0.0] for _ in range(9)]
    payload={"schema_version":INPUT_SCHEMA,"units":{"mass":"kg","position":"m","velocity":"m/s","time":"s","impulse":"N*s"},"initial_state":{"mass_kg":1.0,"position_m":[0.0,0.0],"velocity_m_s":[0.0,0.0]},"goal":{"target_position_m":[.4,0.0]},"temporal":{"dt_s":.2,"depth":9,"horizons":[1,3,9]},"thresholds":{"position_resolution_m":.02,"velocity_resolution_m_s":.05,"goal_resolution_m":.03,"persistence_resolution":1.0,"risk_retention_threshold":.1,"physics_momentum_tolerance_n_s":1e-10,"physics_position_tolerance_m":1e-10,"discount":.95},"branches":[
      {"branch_id":"baseline","probability":.4,"impact_cost":0.0,"irreversible":False,"rollout":rollout(zero)},
      {"branch_id":"micro_reconvergent_a","probability":.2,"impact_cost":0.0,"irreversible":False,"rollout":rollout(micro_a)},
      {"branch_id":"micro_reconvergent_b","probability":.2,"impact_cost":0.0,"irreversible":False,"rollout":rollout(micro_b)},
      {"branch_id":"persistent_progress","probability":.19,"impact_cost":0.0,"irreversible":False,"rollout":rollout(persistent)},
      {"branch_id":"rare_irreversible_hazard","probability":.01,"impact_cost":10.0,"irreversible":True,"rollout":rollout(zero,.02)}]}
    payload["branch_set_id"]=_identity(payload,"branch_set_id");ip=out/"branch_set.json";rp=out/"report.json";ip.write_bytes(canonical(payload));report=run(ip,rp);print(json.dumps({"output":str(out),"report_id":report["report_id"],"classes":len(report["abstraction"]["equivalence_classes"]),"training_calls":0},sort_keys=True))
if __name__=="__main__":main()
