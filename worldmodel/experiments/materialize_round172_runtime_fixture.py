"""Materialize matched physical/virtual examples without simulation or training."""
import json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.runtime_abi import prepare,decide
from runtime_reference_adapter import generate
from src.sealed_evaluation import canonical

def write(path,value):path.write_bytes(canonical(value))
def main():
    out=ROOT/"examples"/"round172_runtime_abi"
    if out.exists():shutil.rmtree(out)
    out.mkdir(parents=True)
    goal={"object_target_position_m":[0.4,0.0],"tolerance_m":0.03}
    actions=[{"action_id":"idle","velocity_m_s":[0.0,0.0],"duration_s":0.2},{"action_id":"push_negative_x","velocity_m_s":[-0.5,0.0],"duration_s":0.2},{"action_id":"push_positive_x","velocity_m_s":[0.5,0.0],"duration_s":0.2}]
    embodiment=json.loads((ROOT/"examples"/"round165_expanded_future_test"/"embodiment_manifest.json").read_text())
    write(out/"goal.json",goal);write(out/"actions.json",actions);write(out/"embodiment.json",embodiment)
    for kind in ("physical","virtual"):
        obs={"observation_id":f"round172-{kind}-001","timestamp_s":0.0,"environment_kind":kind,"frame":"world",
             "units":{"position":"m","velocity":"m/s","impulse":"N*s","time":"s"},"robot_position_m":[-0.2,0.0],
             "object_position_m":[0.0,0.0],"object_velocity_m_s":[0.0,0.0],"contact_occurred":False,
             "normal_impulse_n_s":0.0,"confidence":1.0,"missing_fields":[]}
        op=out/f"{kind}_observation.json";rp=out/f"{kind}_request.json";sp=out/f"{kind}_response.json"
        write(op,obs);prepare(op,out/"goal.json",out/"embodiment.json",out/"actions.json",rp)
        write(sp,generate(json.loads(rp.read_text())));decide(rp,sp,out/f"{kind}_decision")
    print(json.dumps({"output":str(out),"training_calls":0,"environments":["physical","virtual"]},sort_keys=True))
if __name__=="__main__":main()
