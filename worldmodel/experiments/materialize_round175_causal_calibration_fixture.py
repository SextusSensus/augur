"""Create separate calibration and held-out analytical causal task sets."""
import json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.causal_abstraction_calibration import DATA_SCHEMA,calibrate,evaluate
from src.sealed_evaluation import canonical
def branches(index,hazard_risk):
 out=[];safe_probs=[.16,.16,.16,.16,.16,.2];aggressive_probs=[.19,.19,.19,.19,.19,.05]
 for j,p in enumerate(safe_probs):out.append({"branch_id":f"t{index:02d}-safe-{j}","action_id":"safe_push","probability":p,"terminal_position_m":[.79+.004*((j+index)%4),.001*(j%2)],"terminal_velocity_m_s":[.01*(j%2),0.0],"causal_persistence":.4+.03*(j%3),"risk":0.0,"irreversible":False})
 for j,p in enumerate(aggressive_probs[:-1]):out.append({"branch_id":f"t{index:02d}-aggressive-{j}","action_id":"aggressive_push","probability":p,"terminal_position_m":[.965+.003*((j+index)%4),0.0],"terminal_velocity_m_s":[.02*(j%2),0.0],"causal_persistence":.8+.04*(j%3),"risk":0.0,"irreversible":False})
 out.append({"branch_id":f"t{index:02d}-aggressive-z-hazard","action_id":"aggressive_push","probability":.05,"terminal_position_m":[.97,0.0],"terminal_velocity_m_s":[.02,0.0],"causal_persistence":.84,"risk":hazard_risk,"irreversible":False});return out
def dataset(split,count,offset,risk):return {"schema_version":DATA_SCHEMA,"split":split,"risk_weight":20.0,"true_hazard_threshold":.1,"tasks":[{"task_id":f"{split}-{i}","goal_position_m":[1.0,0.0],"branches":branches(i+offset,risk+(.07 if split=="heldout" and i%2 else .005*(i%2)))} for i in range(count)]}
def main():
 out=ROOT/"examples"/"round175_heldout_causal_calibration"
 if out.exists():shutil.rmtree(out)
 out.mkdir(parents=True);cal=out/"calibration_tasks.json";test=out/"heldout_tasks.json";policy=out/"policy.json";report=out/"heldout_report.json";cal.write_bytes(canonical(dataset("calibration",12,0,.19)));test.write_bytes(canonical(dataset("heldout",10,40,.12)));calibrate(cal,policy);r=evaluate(test,policy,report);print(json.dumps({"output":str(out),"heldout_tasks":10,"accepted":all(r["acceptance"].values()),"training_calls":0},sort_keys=True))
if __name__=="__main__":main()
