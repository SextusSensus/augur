"""Uncertainty-aware persistent identity tracking for structured contact detections."""
from __future__ import annotations
import numpy as np
from scipy.optimize import linear_sum_assignment
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def initialize_structured_contact_tracker():return{"schema_version":"worldmodel-structured-contact-tracker/1.0","status":"initialized_structured_contact_tracker","step":0,"next_track_index":0,"tracks":[],"authority":_authority()}
def _normalize(x):n=np.linalg.norm(x);return x/n
def _frames(bodies,a,b,point,normal):
 pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);anchor=ra.T@(point-pa)
 if b>=0:rb=np.asarray(bodies[b]["pose"]["rotation"],float);normal_local=rb.T@normal;frame="body_b"
 else:normal_local=normal.copy();frame="world"
 return anchor,normal_local,frame
def _world(bodies,t):
 a=t["body_a"];b=t["body_b"];pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);point=pa+ra@np.asarray(t["anchor_a"],float)
 normal=(np.asarray(bodies[b]["pose"]["rotation"],float)@np.asarray(t["normal_coordinates"],float))if b>=0 else np.asarray(t["normal_coordinates"],float)
 return point,_normalize(normal)

def update_structured_contact_tracker(previous,bodies,detections,association_gate=4.,ambiguity_margin=.35,
        max_missed_steps=3,process_position_std=.002,process_normal_std=.003,process_gap_std=.001,confidence_sigma=3.):
 if previous.get("schema_version")!="worldmodel-structured-contact-tracker/1.0"or not isinstance(detections,list)or not isinstance(bodies,list)or not bodies:raise ContractValidationError("structured tracker population differs")
 if association_gate<=0 or ambiguity_margin<0 or max_missed_steps<0 or confidence_sigma<=0:raise ContractValidationError("structured tracker policy differs")
 obs=[]
 for d in detections:
  oid=d.get("observation_id");a=d.get("body_a");b=d.get("body_b");p=np.asarray(d.get("point_world"),float);n=np.asarray(d.get("normal_b_to_a"),float);gap=float(d.get("gap"));ps=float(d.get("position_std"));ns=float(d.get("normal_std_radians"));gs=float(d.get("gap_std"))
  if not isinstance(oid,str)or not oid or not isinstance(a,int)or isinstance(a,bool)or not isinstance(b,int)or isinstance(b,bool)or a<0 or a>=len(bodies)or b<-1 or b>=len(bodies)or b==a or p.shape!=(3,)or n.shape!=(3,)or np.linalg.norm(n)<=1e-15 or min(ps,ns,gs)<=0 or not np.isfinite([gap,ps,ns,gs]).all():raise ContractValidationError("structured contact detection differs")
  anchor,nlocal,frame=_frames(bodies,a,b,p,_normalize(n));obs.append({"observation_id":oid,"body_a":a,"body_b":b,"anchor":anchor,"normal":nlocal,"normal_frame":frame,"gap":gap,"position_var":ps*ps,"normal_var":ns*ns,"gap_var":gs*gs})
 if len({x["observation_id"]for x in obs})!=len(obs):raise ContractValidationError("structured observation identities differ")
 obs.sort(key=lambda x:x["observation_id"]);tracks=[dict(t)for t in previous["tracks"]];nt=len(tracks);no=len(obs);cost=np.full((nt,no),1e9)
 for i,t in enumerate(tracks):
  for j,o in enumerate(obs):
   if(t["body_a"],t["body_b"])!=(o["body_a"],o["body_b"]):continue
   pv=t["position_var"]+process_position_std**2+o["position_var"];nv=t["normal_var"]+process_normal_std**2+o["normal_var"];gv=t["gap_var"]+process_gap_std**2+o["gap_var"];angle=np.arccos(np.clip(np.asarray(t["normal_coordinates"])@o["normal"],-1.,1.));cost[i,j]=np.sqrt(np.sum((np.asarray(t["anchor_a"])-o["anchor"])**2)/pv+angle*angle/nv+(t["gap_mean"]-o["gap"])**2/gv)
 ambiguous=set()
 for j in range(no):
  viable=np.sort(cost[:,j][cost[:,j]<=association_gate])
  if len(viable)>=2 and viable[1]-viable[0]<ambiguity_margin:ambiguous.add(j)
 assignments=[]
 if nt and no:
  work=cost.copy()
  for j in ambiguous:work[:,j]=1e9
  rows,cols=linear_sum_assignment(work)
  assignments=[(int(i),int(j))for i,j in zip(rows,cols)if work[i,j]<=association_gate]
 matched_t={i for i,j in assignments};matched_o={j for i,j in assignments};born=[];retained=[];emitted=[];associations=[]
 def update_track(t,o):
  pv=t["position_var"]+process_position_std**2;kp=pv/(pv+o["position_var"]);anchor=np.asarray(t["anchor_a"])+kp*(o["anchor"]-np.asarray(t["anchor_a"]));pvar=(1-kp)*pv
  nv=t["normal_var"]+process_normal_std**2;kn=nv/(nv+o["normal_var"]);normal=_normalize((1-kn)*np.asarray(t["normal_coordinates"])+kn*o["normal"]);nvar=(1-kn)*nv
  gv=t["gap_var"]+process_gap_std**2;kg=gv/(gv+o["gap_var"]);gap=t["gap_mean"]+kg*(o["gap"]-t["gap_mean"]);gvar=(1-kg)*gv
  t.update({"anchor_a":anchor,"normal_coordinates":normal,"gap_mean":float(gap),"position_var":float(pvar),"normal_var":float(nvar),"gap_var":float(gvar),"missed_steps":0,"age_steps":t["age_steps"]+1,"last_observation_id":o["observation_id"]})
 for i,j in assignments:update_track(tracks[i],obs[j]);retained.append(tracks[i]["track_id"]);associations.append({"observation_id":obs[j]["observation_id"],"track_id":tracks[i]["track_id"],"cost":float(cost[i,j])})
 next_index=int(previous["next_track_index"])
 for j,o in enumerate(obs):
  if j in matched_o or j in ambiguous:continue
  if np.any(cost[:,j]<=association_gate):continue
  tid=f"contact-track-{next_index:06d}";next_index+=1;t={"track_id":tid,"body_a":o["body_a"],"body_b":o["body_b"],"anchor_a":o["anchor"],"normal_coordinates":o["normal"],"normal_frame":o["normal_frame"],"gap_mean":o["gap"],"position_var":o["position_var"],"normal_var":o["normal_var"],"gap_var":o["gap_var"],"age_steps":1,"missed_steps":0,"last_observation_id":o["observation_id"]};tracks.append(t);born.append(tid);matched_t.add(len(tracks)-1);matched_o.add(j);associations.append({"observation_id":o["observation_id"],"track_id":tid,"cost":0.})
 for i,t in enumerate(tracks[:nt]):
  if i not in matched_t:t["missed_steps"]+=1
 dead=tuple(t["track_id"]for t in tracks if t["missed_steps"]>max_missed_steps);tracks=[t for t in tracks if t["missed_steps"]<=max_missed_steps];observed_ids={a["track_id"]for a in associations}
 for t in tracks:
  if t["track_id"]not in observed_ids:continue
  point,normal=_world(bodies,t);gap_std=np.sqrt(t["gap_var"]);emitted.append({"contact_id":t["track_id"],"body_a":t["body_a"],"body_b":t["body_b"],"point_world":point,"normal_b_to_a":normal,"gap":float(max(0.,t["gap_mean"]-confidence_sigma*gap_std)),"gap_mean":t["gap_mean"],"position_std":float(np.sqrt(t["position_var"])),"normal_std_radians":float(np.sqrt(t["normal_var"])),"gap_std":float(gap_std),"confidence_sigma":float(confidence_sigma)})
 state={"schema_version":"worldmodel-structured-contact-tracker/1.0","status":"updated_structured_contact_tracker","step":previous["step"]+1,"next_track_index":next_index,"tracks":tracks,"authority":_authority()}
 return{"schema_version":"worldmodel-structured-contact-tracking-result/1.0","status":"partial_ambiguous_observation"if ambiguous else"accepted_structured_contact_tracking","next_tracker":state,"contacts":emitted,"associations":associations,"born":tuple(born),"retained":tuple(retained),"dead":dead,"ambiguous_observation_ids":tuple(obs[j]["observation_id"]for j in sorted(ambiguous)),"authority":_authority()}

__all__=["initialize_structured_contact_tracker","update_structured_contact_tracker"]
