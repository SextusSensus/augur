"""Round 288 sealed uncertainty-aware structured contact tracker audit."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body
from src.structured_contact_tracker import initialize_structured_contact_tracker,update_structured_contact_tracker
from src.sealed_evaluation import canonical

def rotz(a):return np.array([[np.cos(a),-np.sin(a),0.],[np.sin(a),np.cos(a),0.],[0.,0.,1.]])
def frame_body(step,q=np.eye(3),origin=np.zeros(3)):
 p=np.array([.01*step,.1*np.sin(.03*step),.2]);r=rotz(.02*step);return initialize_spatial_rigid_body(q@p+origin,q@r,[0,0,0],[0,0,0])
def detections(rng,step,body,q=np.eye(3),reverse=False):
 truth={"A":np.array([-.3,0,0]),"B":np.array([.3,0,0]),"C":np.array([0,.4,0])};present=["A"]+(["B"]if step<30 else[])+(["C"]if step>=35 else[])
 if 20<=step<=22:present.remove("A")
 out=[];p=np.asarray(body["pose"]["position"]);r=np.asarray(body["pose"]["rotation"])
 for label in present:
  point=p+r@truth[label]+q@rng.normal(scale=.005,size=3);normal=q@np.array([0.,0.,1.]);normal=normal+q@rng.normal(scale=.006,size=3);normal/=np.linalg.norm(normal);gap=.012+.001*np.sin(.1*step)+rng.normal(scale=.001)
  out.append({"observation_id":f"{step:03d}-{label}","truth":label,"body_a":0,"body_b":-1,"point_world":point,"normal_b_to_a":normal,"gap":gap,"position_std":.005,"normal_std_radians":.01,"gap_std":.001})
 if reverse:out=out[::-1]
 return out,truth
def strip(ds):return[{k:v for k,v in d.items()if k!="truth"}for d in ds]
def run(q=np.eye(3),origin=np.zeros(3),reverse=False):
 rng=np.random.default_rng(28801);state=initialize_structured_contact_tracker();mapping={};swaps=0;reacquired=False;dead=[];born=[];max_norm=0.;coverage=[];outputs=[];variance=[]
 for step in range(50):
  body=frame_body(step,q,origin);ds,truth=detections(rng,step,body,q,reverse);res=update_structured_contact_tracker(state,[body],strip(ds));assoc={x["observation_id"]:x["track_id"]for x in res["associations"]}
  for d in ds:
   tid=assoc.get(d["observation_id"])
   if tid is None:continue
   label=d["truth"]
   if label not in mapping:mapping[label]=tid
   elif mapping[label]!=tid:swaps+=1
   if label=="A"and step==23:reacquired=tid==mapping["A"]
  for c in res["contacts"]:
   label=next((d["truth"]for d in ds if assoc.get(d["observation_id"])==c["contact_id"]),None)
   if label:
    truepoint=np.asarray(body["pose"]["position"])+np.asarray(body["pose"]["rotation"])@truth[label];err=np.linalg.norm(c["point_world"]-truepoint);coverage.append(err<=3*np.sqrt(3)*c["position_std"]);max_norm=max(max_norm,abs(np.linalg.norm(c["normal_b_to_a"])-1));variance.append(c["position_std"])
   assert 0<=c["gap"]<=c["gap_mean"]
  born.extend(res["born"]);dead.extend(res["dead"]);outputs.append(res);state=res["next_tracker"]
 return state,outputs,{"mapping":mapping,"swaps":swaps,"reacquired":reacquired,"dead":dead,"born":born,"coverage":coverage,"max_normal_norm_error":max_norm,"variance":variance}

def main():
 base,bo,bm=run();ordered,oo,om=run(reverse=True);rng=np.random.default_rng(28888);q,_=np.linalg.qr(rng.normal(size=(3,3)));q[:,0]*=np.sign(np.linalg.det(q));origin=np.array([2.,-1.,.5]);framed,fo,fm=run(q,origin,True);order_error=0.;frame_error=0.
 for a,b,c in zip(bo,oo,fo):
  ma={x["contact_id"]:x for x in a["contacts"]};mb={x["contact_id"]:x for x in b["contacts"]};mc={x["contact_id"]:x for x in c["contacts"]};order_error=max(order_error,max((np.max(np.abs(ma[k]["point_world"]-mb[k]["point_world"]))for k in ma),default=0.));frame_error=max(frame_error,max((np.max(np.abs(mc[k]["point_world"]-(q@ma[k]["point_world"]+origin)))for k in ma),default=0.),max((np.max(np.abs(mc[k]["normal_b_to_a"]-q@ma[k]["normal_b_to_a"]))for k in ma),default=0.))
 # Construct two nearby tracks, then present one exactly ambiguous midpoint.
 body=frame_body(0);st=initialize_structured_contact_tracker();initial=[{"observation_id":"x","body_a":0,"body_b":-1,"point_world":body["pose"]["position"]+np.array([-.01,0,0]),"normal_b_to_a":[0,0,1],"gap":.01,"position_std":.01,"normal_std_radians":.01,"gap_std":.001},{"observation_id":"y","body_a":0,"body_b":-1,"point_world":body["pose"]["position"]+np.array([.01,0,0]),"normal_b_to_a":[0,0,1],"gap":.01,"position_std":.01,"normal_std_radians":.01,"gap_std":.001}];st=update_structured_contact_tracker(st,[body],initial)["next_tracker"];middle=[{"observation_id":"middle","body_a":0,"body_b":-1,"point_world":body["pose"]["position"],"normal_b_to_a":[0,0,1],"gap":.01,"position_std":.01,"normal_std_radians":.01,"gap_std":.001}];amb=update_structured_contact_tracker(st,[body],middle);ambiguity_safe=amb["status"]=="partial_ambiguous_observation"and amb["ambiguous_observation_ids"]==("middle",)and not amb["contacts"]
 b_track=bm["mapping"]["B"];dead_b=b_track in bm["dead"];c_born=bm["mapping"]["C"]in bm["born"];cov_rate=sum(bm["coverage"])/len(bm["coverage"]);variance_reduced=min(bm["variance"])<.8*.005;source_hash=hashlib.sha256((ROOT/"src"/"structured_contact_tracker.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in bo+[amb])
 gates=[("no_identity_swaps_under_declared_noise",bm["swaps"]==0 and len(bm["mapping"])==3),
        ("bounded_occlusion_reacquires_original_identity",bm["reacquired"]),
        ("expired_track_dies_and_new_contact_is_born",dead_b and c_born),
        ("detection_order_is_exactly_invariant",order_error==0. and bm["mapping"]==om["mapping"]),
        ("world_frame_equivariance_holds",frame_error<=2e-10 and bm["mapping"]==fm["mapping"]),
        ("filtered_position_uncertainty_is_empirically_conservative",cov_rate>=.99),
        ("repeated_evidence_reduces_uncertainty",variance_reduced),
        ("normals_and_conservative_gaps_remain_valid",bm["max_normal_norm_error"]<=2e-12),
        ("near_tie_association_is_explicitly_suppressed",ambiguity_safe),
        ("implementation_is_hash_recorded_and_nongranting",len(source_hash)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":288,"title":"Uncertainty-aware structured contact tracking","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"frames":50,"truth_to_track":bm["mapping"],"identity_swaps":bm["swaps"],"occlusion_reacquired":bm["reacquired"],"dead_track_ids":bm["dead"],"born_track_ids":bm["born"],"three_sigma_position_coverage":float(cov_rate),"minimum_filtered_position_std":float(min(bm["variance"])),"maximum_normal_norm_error":float(bm["max_normal_norm_error"]),"detection_order_error":float(order_error),"world_frame_error":float(frame_error),"ambiguous_status":amb["status"],"ambiguous_contacts_emitted":len(amb["contacts"]),"tracker_sha256":source_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A structured probabilistic tracker maintains contact identity under declared Gaussian geometry noise, body motion, bounded occlusion, birth/death, ordering and frame changes, while suppressing near-tie ambiguity.","not_demonstrated":"Raw sensor perception, learned features, arbitrary clutter, identity recovery beyond the missed-frame bound, calibrated real sensor noise, physical-state integration, hardware, or authority."}}
 (ROOT/"data"/"round-288-uncertainty-aware-contact-tracking.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
