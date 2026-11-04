"""Round 251 hybrid contact-persistence Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contact_persistence import initialize_contact_persistence,update_contact_persistence
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True

def update(state,g,v,m,dt=.01):return update_contact_persistence(state,np.asarray(g,float),np.asarray(v,float),m,dt,enter_gap=0.,exit_gap=.01,enter_velocity=0.,exit_velocity=.02)

def main():
 table=[]
 # separated: none or enter; active: refresh, retain, or release
 s=initialize_contact_persistence(1);table.append(update(s,[.1],[-1.],["stick"])["contacts"][0])
 entered=update(s,[0.],[0.],["stick"]);table.append(entered["contacts"][0]);table.append(update(entered,[.002],[0.],["slip"])["contacts"][0]);table.append(update(entered,[.002],[0.],["separate"])["contacts"][0]);table.append(update(entered,[.01],[.02],["separate"])["contacts"][0])
 exact=[(x["phase"],x["event"],x["age_steps"])for x in table]==[("separated","none",0),("engaged","enter",1),("engaged","refresh",2),("retained","retain",2),("separated","release",0)]
 state=update(initialize_contact_persistence(1),[-.001],[-.1],["stick"]);events=[state["contacts"][0]["event"]]
 for k in range(100):
  mode="separate"if k%2 else"stick";state=update(state,[.001 if k%3 else -.001],[.005 if k%4 else -.005],[mode]);events.append(state["contacts"][0]["event"])
 no_chatter=state["contacts"][0]["active"]and events.count("enter")==1 and"release"not in events
 released=update(state,[.02],[.03],["separate"]);reentered=update(released,[-.001],[-.03],["slip"]);release_reentry=released["contacts"][0]["event"]=="release"and reentered["contacts"][0]["event"]=="enter"and reentered["contacts"][0]["age_steps"]==1
 boundary=update(update(initialize_contact_persistence(1),[0.],[0.],["zero_friction"]),[.01],[.02],["separate"]);boundary_exact=boundary["contacts"][0]["event"]=="release"
 time_state=initialize_contact_persistence(1);time_state=update_contact_persistence(time_state,[1.],[0.],["separate"],.125);time_state=update_contact_persistence(time_state,[1.],[0.],["separate"],.375);time_ok=time_state["step"]==2 and time_state["time"]==.5
 rng=np.random.default_rng(25101);base=initialize_contact_persistence(4);hist=[]
 for _ in range(30):
  g=rng.uniform(-.02,.03,4);v=rng.uniform(-.05,.05,4);m=tuple(rng.choice(("separate","stick","slip","zero_friction"),4));hist.append((g,v,m));base=update(base,g,v,m)
 perm=np.array([2,0,3,1]);ps=initialize_contact_persistence(4)
 for g,v,m in hist:ps=update(ps,g[perm],v[perm],tuple(m[i]for i in perm))
 un=[None]*4
 for j,i in enumerate(perm):un[i]=ps["contacts"][j]
 permutation=un==base["contacts"]and ps["time"]==base["time"]and ps["step"]==base["step"]
 replay=initialize_contact_persistence(4)
 for g,v,m in hist:replay=update(replay,g,v,m)
 bad=initialize_contact_persistence(1);bad["contacts"][0]["active"]=True
 invalid=reject(lambda:update_contact_persistence(bad,[0.],[0.],["stick"],.1))and reject(lambda:update_contact_persistence(initialize_contact_persistence(1),[0.],[0.],["stick"],0.))and reject(lambda:update_contact_persistence(initialize_contact_persistence(1),[0.],[0.],["stick"],.1,enter_gap=.1,exit_gap=.1))
 states=[entered,state,released,reentered,boundary,time_state,base,ps,replay];gates=[("exact_hybrid_transition_table",exact),("threshold_equalities_are_inclusive",boundary_exact),("hysteresis_prevents_observation_chatter",no_chatter),("genuine_release_and_reentry_reset_age",release_reentry),("step_and_time_composition_are_additive",time_ok),("contact_permutation_equivariance",permutation),("deterministic_sequence_replay",replay==base),("malformed_state_and_invalid_policy_refuse",invalid),("tracker_never_invents_impulses",all(x["impulses"]is None for x in states)),("all_temporal_states_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in states))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":251,"title":"Hybrid contact persistence","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"no_chatter_observations":100,"sequence_contacts":4,"sequence_steps":30,"final_active_contacts":sum(x["active"]for x in base["contacts"]),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Explicit hybrid contact memory preserves deterministic causal relations across discrete observations with hysteretic release.","not_demonstrated":"Rigid-body integration, continuous collision detection, learned dynamics, hardware, or execution authority."}}
 (ROOT/"data"/"round-251-contact-persistence.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
