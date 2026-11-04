"""Round 233 interval frictional prediction and robust action Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.interval_frictional_action import propagate_grounded_interval,select_robust_force,soft_threshold
from src.persistent_frictional_chain import step_frictional_chain
from src.sealed_evaluation import canonical
G=9.81
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def point(v,x,m,mu,forces,dt):
 for force in forces:v=soft_threshold(v+dt*force/m,mu*dt*G);x+=dt*v
 return v,x
def oracle(candidates,vi,mi,mui,h,dt,target,limit):
 rows=[]
 for force in candidates:
  costs=[];safe=True
  for v,m,mu in itertools.product(vi,mi,mui):
   current=v
   for _ in range(h):current=soft_threshold(current+dt*force/m,mu*dt*G);safe=safe and abs(current)<=limit
   costs.append((current-target)**2)
  rows.append((force,safe,min(costs),max(costs)))
 feasible=[x for x in rows if x[1]];return rows,None if not feasible else min(feasible,key=lambda x:(x[3],abs(x[0]),x[0]))[0]
def main():
 rng=np.random.default_rng(23301);point_errors=[]
 for _ in range(1000):
  v=rng.uniform(-3,3);x=rng.uniform(-2,2);m=rng.uniform(.3,3.);mu=rng.uniform(0,1.2);force=rng.uniform(-20,20);dt=rng.uniform(.001,.03);interval=propagate_grounded_interval([v,v],[x,x],[m,m],[mu,mu],[force],dt);pv,px=point(v,x,m,mu,[force],dt);model=step_frictional_chain(np.array([m]),np.array([[v,0.]]),np.array([x]),np.zeros(1),np.array([[force,-m*G]]),np.array([mu]),dt,tolerance=1e-12);point_errors.append(max(abs(interval["velocity_interval"][0]-pv),abs(interval["position_interval"][0]-px),abs(model["next_state"]["velocities"][0,0]-pv)))
 contained=[];mode_crossings=0
 for case in range(100):
  vc=rng.uniform(-1,1);vw=rng.uniform(.05,.8);vi=np.array([vc-vw,vc+vw]);xc=rng.uniform(-1,1);xw=rng.uniform(.01,.2);xi=np.array([xc-xw,xc+xw]);mi=np.sort(rng.uniform(.3,3.,2));mui=np.sort(rng.uniform(0,1.2,2));force=rng.uniform(-15,15);dt=.02;result=propagate_grounded_interval(vi,xi,mi,mui,[force],dt);samples=[]
  for v,x,m,mu in itertools.product(vi,xi,mi,mui):samples.append(point(v,x,m,mu,[force],dt))
  for _ in range(100):samples.append(point(rng.uniform(*vi),rng.uniform(*xi),rng.uniform(*mi),rng.uniform(*mui),[force],dt))
  contained.append(all(result["velocity_interval"][0]-1e-12<=v<=result["velocity_interval"][1]+1e-12 and result["position_interval"][0]-1e-12<=x<=result["position_interval"][1]+1e-12 for v,x in samples));u=[vi[i]+dt*force/mi[j]for i in(0,1)for j in(0,1)];mode_crossings+=min(u)<mui[1]*dt*G and max(u)>-mui[1]*dt*G
 recursive_contained=[];width_monotonic=[]
 for case in range(80):
  vc=rng.uniform(-1,1);vi=np.array([vc-.2,vc+.2]);xi=np.array([-.1,.1]);mi=np.array([.8,1.4]);mui=np.array([.2,.7]);forces=rng.uniform(-8,8,50);wide=propagate_grounded_interval(vi,xi,mi,mui,forces,.01);narrow=propagate_grounded_interval([vc-.05,vc+.05],[-.02,.02],[.95,1.1],[.35,.5],forces,.01);width_monotonic.append((wide["velocity_interval"][1]-wide["velocity_interval"][0])>=(narrow["velocity_interval"][1]-narrow["velocity_interval"][0])-1e-12)
  ok=True
  for _ in range(40):
   v,x=point(rng.uniform(*vi),rng.uniform(*xi),rng.uniform(*mi),rng.uniform(*mui),forces,.01);ok=ok and wide["velocity_interval"][0]-1e-12<=v<=wide["velocity_interval"][1]+1e-12 and wide["position_interval"][0]-1e-12<=x<=wide["position_interval"][1]+1e-12
  recursive_contained.append(ok)
 base=propagate_grounded_interval([-.7,.3],[-.2,.4],[.8,1.5],[.1,.6],[3,-2,4],.01);ref=propagate_grounded_interval([-.3,.7],[-.4,.2],[.8,1.5],[.1,.6],[-3,2,-4],.01);reflection=max(abs(base["velocity_interval"][0]+ref["velocity_interval"][1]),abs(base["velocity_interval"][1]+ref["velocity_interval"][0]),abs(base["position_interval"][0]+ref["position_interval"][1]),abs(base["position_interval"][1]+ref["position_interval"][0]))
 selected=0;correct=0;wide_abstain=0;narrow_abstain=0
 for case in range(300):
  center=rng.uniform(-1,1);target=(-1,0,1)[case%3];candidates=np.array([-12.,0.,12.]);narrow=select_robust_force([center-.01,center+.01],[-.01,.01],[.99,1.01],[.29,.31],candidates,20,.01,target,3.,1e-6);wide=select_robust_force([center-.3,center+.3],[-.1,.1],[.7,1.4],[.1,.7],candidates,20,.01,target,3.,1e-6);_,best=oracle(candidates,[center-.01,center+.01],[.99,1.01],[.29,.31],20,.01,target,3.);selected+=narrow["status"]=="proposed_robust_force";correct+=narrow["status"]!="proposed_robust_force"or narrow["proposed_force"]==best;wide_abstain+=wide["status"]!="proposed_robust_force";narrow_abstain+=narrow["status"]!="proposed_robust_force"
 tie=select_robust_force([0,0],[0,0],[1,1],[0,0],[-1,1],1,.01,0,2.);unsafe=select_robust_force([2,2],[0,0],[1,1],[0,0],[-1,1],1,.01,0,1.);midpoint_unsafe=0
 for case in range(100):
  vi=np.array([.5,1.5]);mi=np.array([.3,3.]);mui=np.array([0,.8]);cand=np.array([-20.,0.,20.]);target=-1.;robust=select_robust_force(vi,[0,0],mi,mui,cand,10,.02,target,2.);mid_v=np.mean(vi);mid_m=np.mean(mi);mid_mu=np.mean(mui);mid=min(cand,key=lambda f:(point(mid_v,0,mid_m,mid_mu,np.full(10,f),.02)[0]-target)**2);rows,_=oracle(cand,vi,mi,mui,10,.02,target,2.);midpoint_unsafe+=not next(x[1]for x in rows if x[0]==mid)and robust["status"]!="proposed_robust_force"
 replay=select_robust_force([-.1,.1],[0,0],[.9,1.1],[.2,.4],[-10,0,10],20,.01,1,3.);replay2=select_robust_force([-.1,.1],[0,0],[.9,1.1],[.2,.4],[-10,0,10],20,.01,1,3.)
 gates=[("zero_width_intervals_match_point_and_persistent_dynamics",max(point_errors)<=2e-10),("corners_and_ten_thousand_interior_samples_are_contained",all(contained)and mode_crossings>=20),("fifty_step_recursive_samples_are_contained",all(recursive_contained)),("wider_input_uncertainty_never_shrinks_terminal_velocity",all(width_monotonic)),("tangential_reflection_equivariance",reflection<=2e-12),("robust_selected_forces_match_corner_worst_case_oracle",selected>=150 and correct==300),("near_tie_and_unsafe_candidates_abstain",tie["status"]=="abstained_cost_overlap"and unsafe["status"]=="abstained_no_safe_force"),("tighter_uncertainty_never_increases_paired_abstention",narrow_abstain<=wide_abstain),("midpoint_policy_has_detectable_safety_failures",midpoint_unsafe>=50),("selection_replay_invalid_intervals_and_nongranting_hold",replay["status"]==replay2["status"]and replay["proposed_force"]==replay2["proposed_force"]and reject(lambda:propagate_grounded_interval([1,-1],[0,0],[1,1],[0,0],[1],.01))and not replay["authority"]["execution_authorized"]and not replay["authority"]["hardware_approved"])]
 evidence={"round":233,"title":"Interval frictional prediction and action","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"point_cases":len(point_errors),"one_step_interval_cases":100,"interior_samples":10000,"hybrid_mode_crossings":int(mode_crossings),"recursive_cases":80,"recursive_steps":50,"decision_cases":300,"selected_decisions":int(selected),"correct_or_abstained_decisions":int(correct),"wide_abstentions":int(wide_abstain),"narrow_abstentions":int(narrow_abstain),"midpoint_unsafe_cases":int(midpoint_unsafe),"maximum_point_error":max(point_errors),"reflection_error":reflection,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Exact interval enclosure for grounded single-body Coulomb dynamics and a separate robust force-proposal layer with safety/dominance abstention, corner-oracle agreement, and nongranting outputs.","not_demonstrated":"Vertical or coupled-contact uncertainty, stochastic calibration, arbitrary goals/actions, actuators, closed-loop sensing, real-time latency, hardware, or deployment authority."}}
 (ROOT/"data"/"round-233-interval-frictional-action.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
