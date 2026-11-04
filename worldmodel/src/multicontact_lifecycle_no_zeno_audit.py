from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.event_driven_implicit_multicontact_transition import EventDrivenImplicitMulticontactTransitionError,compile_event_driven_implicit_multicontact_transition
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
GATE6=("worldmodel.round648.event-driven-implicit-multicontact-transition-evidence.v1","a8b508f7a0e9e60f47350925bb7e19b3682ee6851cfaf6a271361297de1a3e8c","f7060bec803a2a31f01df2a12d2230c82439bbe9449d05fdea40bb3fe0f342db")
CONTACTS=("environment:n3--moving-plane","self:n0--n4-n5-n6")
class MulticontactLifecycleNoZenoAuditError(ValueError):pass
def compile_multicontact_lifecycle_no_zeno_audit(gate1_path:Path,gate2_path:Path,gate3_path:Path,gate4_path:Path,gate5_path:Path,gate6_path:Path,predecessor_path:Path,mesh_path:Path,scenario_path:Path,event_query_path:Path,jacobian_query_path:Path,delassus_query_path:Path,solve_query_path:Path,transition_query_path:Path,lifecycle_query_path:Path)->dict[str,Any]:
 e=json.loads(gate6_path.read_text(encoding="utf-8"));unsigned=dict(e);stored=unsigned.pop("evidence_identity",None)
 if e.get("schema")!=GATE6[0] or e.get("status")!="pass" or stored!=GATE6[1] or e.get("implicit_multicontact_transition_receipt_id")!=GATE6[2] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or e.get("physical_execution_authorized") is not False:raise MulticontactLifecycleNoZenoAuditError("Gate 6 evidence differs")
 try:transition=compile_event_driven_implicit_multicontact_transition(gate1_path,gate2_path,gate3_path,gate4_path,gate5_path,predecessor_path,mesh_path,scenario_path,event_query_path,jacobian_query_path,delassus_query_path,solve_query_path,transition_query_path)
 except (EventDrivenImplicitMulticontactTransitionError,OSError,ValueError) as exc:raise MulticontactLifecycleNoZenoAuditError(str(exc)) from exc
 if transition["implicit_multicontact_transition_receipt_id"]!=GATE6[2]:raise MulticontactLifecycleNoZenoAuditError("Gate 6 replay differs")
 q=json.loads(lifecycle_query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate6_evidence_identity","gate6_receipt_id","activation_gap_m","release_gap_m","minimum_release_speed_m_s","minimum_dwell_time_s","minimum_event_separation_s","maximum_transitions_per_contact","observations","authority"}
 if set(q)!=fields or q["schema"]!="worldmodel.multicontact-lifecycle-audit-query.v1" or q["query_id"]!="round648-create-persist-release-no-zeno" or q["gate6_evidence_identity"]!=GATE6[1] or q["gate6_receipt_id"]!=GATE6[2] or q["activation_gap_m"]!=0. or q["release_gap_m"]!=.0002 or q["minimum_release_speed_m_s"]!=.1 or q["minimum_dwell_time_s"]!=.0002 or q["minimum_event_separation_s"]!=.0001 or q["maximum_transitions_per_contact"]!=2 or q["authority"]!=AUTHORITY:raise MulticontactLifecycleNoZenoAuditError("lifecycle query differs")
 observations=q["observations"]
 if not isinstance(observations,list) or len(observations)!=6:raise MulticontactLifecycleNoZenoAuditError("observation schedule differs")
 expected_times=[.0089,.0090272059936781,.01,.01025,.0105,.011]
 for i,item in enumerate(observations):
  if not isinstance(item,dict) or set(item)!={"time_s","gaps_m","normal_relative_speeds_m_s"} or item["time_s"]!=expected_times[i] or set(item["gaps_m"])!=set(CONTACTS) or set(item["normal_relative_speeds_m_s"])!=set(CONTACTS) or any(not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) for field in ("gaps_m","normal_relative_speeds_m_s") for value in item[field].values()):raise MulticontactLifecycleNoZenoAuditError("observation differs")
 if abs(observations[2]["gaps_m"][CONTACTS[0]]-transition["environment_final_gap_m"])>1e-18 or abs(observations[2]["gaps_m"][CONTACTS[1]]-transition["self_final_gap_m"])>1e-18:raise MulticontactLifecycleNoZenoAuditError("Gate 6 terminal observation differs")
 # The two pre-event affine gaps are independently reconstructed from the exact tie.
 tie=transition["event_time_s"]
 if abs(observations[0]["gaps_m"][CONTACTS[0]]-11.077624690300814*(tie-.0089))>1e-15 or abs(observations[0]["gaps_m"][CONTACTS[1]]-5.*(tie-.0089))>1e-15:raise MulticontactLifecycleNoZenoAuditError("pre-event affine gaps differ")
 histories={contact:[] for contact in CONTACTS};active={contact:False for contact in CONTACTS};created={contact:None for contact in CONTACTS}
 for item in observations:
  time=float(item["time_s"])
  for contact in CONTACTS:
   gap=float(item["gaps_m"][contact]);speed=float(item["normal_relative_speeds_m_s"][contact])
   if not active[contact] and gap<=q["activation_gap_m"] and speed<0:
    active[contact]=True;created[contact]=time;histories[contact].append({"time_s":time,"transition":"created"})
   elif active[contact] and gap>=q["release_gap_m"] and speed>=q["minimum_release_speed_m_s"] and time-float(created[contact])>=q["minimum_dwell_time_s"]:
    active[contact]=False;histories[contact].append({"time_s":time,"transition":"released"})
 if any([event["transition"] for event in histories[c]]!=["created","released"] for c in CONTACTS):raise MulticontactLifecycleNoZenoAuditError("required create/release lifecycle differs")
 transition_times=sorted(event["time_s"] for events in histories.values() for event in events);unique_times=sorted(set(transition_times));separations=[b-a for a,b in zip(unique_times,unique_times[1:])];minimum_separation=min(separations) if separations else math.inf;counts={contact:len(events) for contact,events in histories.items()};dwell={contact:events[1]["time_s"]-events[0]["time_s"] for contact,events in histories.items()}
 if any(counts[c]>q["maximum_transitions_per_contact"] for c in CONTACTS) or minimum_separation<q["minimum_event_separation_s"] or any(active.values()) or any(dwell[c]<q["minimum_dwell_time_s"] for c in CONTACTS):raise MulticontactLifecycleNoZenoAuditError("lifecycle/no-Zeno certificate differs")
 receipt={"schema":"worldmodel.multicontact-lifecycle-no-zeno-audit.v1","status":"creation_persistence_release_no_zeno_verified","gate6_evidence_identity":stored,"gate6_receipt_id":GATE6[2],"query_id":q["query_id"],"contact_order":list(CONTACTS),"observation_count":len(observations),"lifecycle_histories":histories,"transition_counts":counts,"dwell_times_s":dwell,"minimum_distinct_event_separation_s":minimum_separation,"maximum_transitions_per_contact":q["maximum_transitions_per_contact"],"hysteresis_gap_width_m":q["release_gap_m"]-q["activation_gap_m"],"simultaneous_ties_coalesced":len(transition_times)-len(unique_times),"final_active_contacts":[],"zeno_detected":False,"release_probe_fixture_only":True,"repository_fixture_only":True,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["multicontact_lifecycle_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
