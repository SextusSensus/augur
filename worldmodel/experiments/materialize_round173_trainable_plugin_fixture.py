"""Create deterministic structured smoke-training data and ABI outputs."""
import json,math,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.runtime_abi import decide
from src.sealed_evaluation import canonical
from src.trainable_dynamics_plugin import DATA_SCHEMA,infer,train
def write(path,value):path.write_bytes(canonical(value))
def main():
    out=ROOT/"examples"/"round173_trainable_dynamics_plugin"
    if out.exists():shutil.rmtree(out)
    out.mkdir(parents=True);rows=[]
    actions=[-0.5,-0.25,0.0,0.25,0.5]
    for index in range(240):
        ax=actions[index%5];ay=actions[(index//5)%5];vx=((index%7)-3)*.02;vy=(((index//7)%7)-3)*.02;rx=-.2+((index%3)-1)*.02;ry=((index%4)-1.5)*.01
        contact=abs(ax)+abs(ay)>.01;nv=[.2*vx+.35*ax,.2*vy+.35*ay];impulse=.08*(abs(ax)+abs(ay)) if contact else 0.0
        rows.append({"row_id":f"r{index:04d}","split":"train" if index<200 else "calibration","environment_kind":"virtual","robot_position_m":[rx,ry],"object_position_m":[0.0,0.0],"object_velocity_m_s":[vx,vy],"action_velocity_m_s":[ax,ay],"next_object_velocity_m_s":nv,"contact_occurred":contact,"normal_impulse_n_s":impulse})
    dataset={"schema_version":DATA_SCHEMA,"units":{"position":"m","velocity":"m/s","impulse":"N*s","time":"s"},"rows":rows};dp=out/"dataset.json";cp=out/"checkpoint.json";write(dp,dataset);train(dp,cp)
    base=ROOT/"examples"/"round172_runtime_abi"
    for kind in ("physical","virtual"):
        request=json.loads((base/f"{kind}_request.json").read_text());response=infer(request,json.loads(cp.read_text()));write(out/f"{kind}_response.json",response);decide(base/f"{kind}_request.json",out/f"{kind}_response.json",out/f"{kind}_decision")
    print(json.dumps({"output":str(out),"training_calls":1,"command_executions":0,"rows":len(rows)},sort_keys=True))
if __name__=="__main__":main()
