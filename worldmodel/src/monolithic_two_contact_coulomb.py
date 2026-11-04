from __future__ import annotations

import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np

from src.coupled_multicontact_delassus import CoupledMulticontactDelassusError,compile_coupled_multicontact_delassus
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.stacked_multicontact_jacobian import compile_stacked_multicontact_jacobian

GATE4=("worldmodel.round648.coupled-multicontact-delassus-evidence.v1","41da534e3f7f6b31889427ca37d35232cfaf37fe1f0c836a703f4e83f62346bf","0b6015c0b612592dcc3bd744de17fee1e797ba9c647c61f61a3fe56516af7308")
CONTACTS=("environment:n3--moving-plane","self:n0--n4-n5-n6")
class MonolithicTwoContactCoulombError(ValueError):pass

def _golden(objective,center,width,iterations):
    a=center-width;b=center+width;r=(math.sqrt(5)-1)/2;c=b-r*(b-a);d=a+r*(b-a);fc=objective(c);fd=objective(d)
    for _ in range(iterations):
        if fc<=fd:b=d;d=c;fd=fc;c=b-r*(b-a);fc=objective(c)
        else:a=c;c=d;fc=fd;d=a+r*(b-a);fd=objective(d)
    x=(a+b)/2;return x,objective(x)

def _metric(mesh:dict[str,Any],order:list[str],step:float=.01,stiffness_value:float=1e6):
    positions={x["node_id"]:np.asarray(x["reference_position_m"],float) for x in mesh["nodes"]};density=float(mesh["material_regions"][0]["density_kg_m3"]);scalar=np.zeros((len(order),len(order)));edges=set()
    for element in mesh["elements"]:
        ids=element["node_ids"];q=[positions[x] for x in ids];volume=abs(float(np.linalg.det(np.column_stack((q[1]-q[0],q[2]-q[0],q[3]-q[0])))))/6;local=density*volume/20*(np.ones((4,4))+np.eye(4));indices=[order.index(x) for x in ids]
        for a in range(4):
            for b in range(4):scalar[indices[a],indices[b]]+=local[a,b]
            for b in range(a+1,4):edges.add(tuple(sorted((indices[a],indices[b]))))
    lap=np.zeros_like(scalar)
    for a,b in edges:lap[a,a]+=1;lap[b,b]+=1;lap[a,b]-=1;lap[b,a]-=1
    return np.kron(scalar,np.eye(3))+step**2*stiffness_value*np.kron(lap,np.eye(3))

def compile_monolithic_two_contact_coulomb(gate1_path:Path,gate2_path:Path,gate3_path:Path,gate4_path:Path,predecessor_path:Path,mesh_path:Path,scenario_path:Path,event_query_path:Path,jacobian_query_path:Path,delassus_query_path:Path,solve_query_path:Path)->dict[str,Any]:
    evidence=json.loads(gate4_path.read_text(encoding="utf-8"));unsigned=dict(evidence);stored=unsigned.pop("evidence_identity",None)
    if evidence.get("schema")!=GATE4[0] or evidence.get("status")!="pass" or stored!=GATE4[1] or evidence.get("coupled_delassus_receipt_id")!=GATE4[2] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:raise MonolithicTwoContactCoulombError("Gate 4 evidence differs")
    try:operator=compile_coupled_multicontact_delassus(gate1_path,gate2_path,gate3_path,predecessor_path,mesh_path,scenario_path,event_query_path,jacobian_query_path,delassus_query_path)
    except (CoupledMulticontactDelassusError,OSError,ValueError) as exc:raise MonolithicTwoContactCoulombError(str(exc)) from exc
    if operator["coupled_delassus_receipt_id"]!=GATE4[2]:raise MonolithicTwoContactCoulombError("Gate 4 replay differs")
    query=json.loads(solve_query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate4_evidence_identity","gate4_receipt_id","equality_constraints","normal_impact_law","friction_coefficients","friction_law","expected_regimes","angular_grid_count","angular_refinement_iterations","authority"};equality={"kind":"fixed_nodal_velocity","node_ids":["n1","n2"],"axes":["x","y","z"]};normal={"restitution":0.0,"both_contacts_active_required":True}
    if set(query)!=fields or query["schema"]!="worldmodel.monolithic-two-contact-coulomb-query.v1" or query["query_id"]!="round648-monolithic-two-contact-coulomb" or query["gate4_evidence_identity"]!=GATE4[1] or query["gate4_receipt_id"]!=GATE4[2] or query["equality_constraints"]!=equality or query["normal_impact_law"]!=normal or query["friction_law"]!="coulomb_disk_maximum_dissipation" or query["friction_coefficients"]!={CONTACTS[0]:.2,CONTACTS[1]:.25} or query["expected_regimes"]!={CONTACTS[0]:"sticking",CONTACTS[1]:"sliding"} or query["angular_grid_count"]!=256 or query["angular_refinement_iterations"]!=96 or query["authority"]!=AUTHORITY:raise MonolithicTwoContactCoulombError("solve query differs")
    kinematics=compile_stacked_multicontact_jacobian(gate1_path,gate2_path,predecessor_path,mesh_path,scenario_path,event_query_path,jacobian_query_path);mesh=json.loads(mesh_path.read_text(encoding="utf-8"));velocity_query=json.loads(jacobian_query_path.read_text(encoding="utf-8"));order=kinematics["node_order"];J=np.asarray(kinematics["stacked_contact_jacobian"],float);H=_metric(mesh,order);Hinv=np.linalg.inv(H);A=np.zeros((6,21))
    for group,node in enumerate(("n1","n2")):
        for axis in range(3):A[3*group+axis,3*order.index(node)+axis]=1
    Schur=A@Hinv@A.T;Sinv=np.linalg.inv(Schur);P=Hinv-Hinv@A.T@Sinv@A@Hinv;W=J@P@J.T;u=np.asarray(kinematics["relative_velocity_frame_m_s"],float);mus=(.2,.25)
    if min(np.linalg.eigvalsh(W))<=0 or u[0]>=0 or u[3]>=0:raise MonolithicTwoContactCoulombError("effective problem differs")
    regimes=(("sticking","sticking"),("sticking","sliding"),("sliding","sticking"),("sliding","sliding"));candidates=[]
    def candidate(regime,angles):
        B=np.zeros((6,sum(3 if x=="sticking" else 1 for x in regime)));rows=[];column=0
        for contact,state in enumerate(regime):
            base=3*contact
            if state=="sticking":B[base:base+3,column:column+3]=np.eye(3);rows.extend((base,base+1,base+2));column+=3
            else:
                theta=angles[contact];B[base:base+3,column]=[1,mus[contact]*math.cos(theta),mus[contact]*math.sin(theta)];rows.append(base);column+=1
        system=W[np.asarray(rows),:]@B
        try:x=np.linalg.solve(system,-u[np.asarray(rows)])
        except np.linalg.LinAlgError:return None
        p=B@x;post=u+W@p
        for contact,state in enumerate(regime):
            block=p[3*contact:3*contact+3]
            if block[0]<=0 or np.linalg.norm(block[1:])>mus[contact]*block[0]+1e-10:return None
            if state=="sliding" and np.linalg.norm(post[3*contact+1:3*contact+3])<=1e-10:return None
        value=float(u@p+.5*p@W@p);return value,p,post
    grid=query["angular_grid_count"];width=2*math.pi/grid
    for regime in regimes:
        sliding=[i for i,x in enumerate(regime) if x=="sliding"]
        if not sliding:
            item=candidate(regime,{})
        elif len(sliding)==1:
            c=sliding[0];coarse=min(((candidate(regime,{c:-math.pi+2*math.pi*i/grid}),-math.pi+2*math.pi*i/grid) for i in range(grid)),key=lambda x:math.inf if x[0] is None else x[0][0]);theta,_=_golden(lambda z:math.inf if candidate(regime,{c:z}) is None else candidate(regime,{c:z})[0],coarse[1],width,query["angular_refinement_iterations"]);item=candidate(regime,{c:theta})
        else:
            best=None
            for i in range(grid):
                a=-math.pi+2*math.pi*i/grid
                for j in range(grid):
                    b=-math.pi+2*math.pi*j/grid;trial=candidate(regime,{0:a,1:b})
                    if trial is not None and (best is None or trial[0]<best[0]):best=(trial[0],a,b)
            if best is None:item=None
            else:
                a,b=best[1],best[2]
                for _ in range(4):
                    a,_=_golden(lambda z:math.inf if candidate(regime,{0:z,1:b}) is None else candidate(regime,{0:z,1:b})[0],a,width,query["angular_refinement_iterations"])
                    b,_=_golden(lambda z:math.inf if candidate(regime,{0:a,1:z}) is None else candidate(regime,{0:a,1:z})[0],b,width,query["angular_refinement_iterations"])
                item=candidate(regime,{0:a,1:b})
        if item is not None:candidates.append((item[0],regime,item[1],item[2]))
    if not candidates:raise MonolithicTwoContactCoulombError("no active-set candidate")
    objective,regime,p,post=min(candidates,key=lambda x:(x[0],x[1]));expected=tuple(query["expected_regimes"][x] for x in CONTACTS)
    if regime!=expected:raise MonolithicTwoContactCoulombError(f"active regime differs: {regime!r}")
    delta=P@J.T@p;gamma=-Sinv@A@Hinv@J.T@p;normal_res=max(abs(float(p[i]*post[i])) for i in (0,3));cone_res=max(abs(float(np.linalg.norm(p[i+1:i+3])-mus[i//3]*p[i])) if regime[i//3]=="sliding" else max(0.,float(np.linalg.norm(p[i+1:i+3])-mus[i//3]*p[i])) for i in (0,3));align=[];works=[]
    for i in range(2):
        tangent=p[3*i+1:3*i+3];slip=post[3*i+1:3*i+3];align.append(0.0 if regime[i]=="sticking" else float(np.linalg.norm(tangent/np.linalg.norm(tangent)+slip/np.linalg.norm(slip))));works.append(float(tangent@slip))
    receipt={"schema":"worldmodel.monolithic-two-contact-coulomb.v1","status":"monolithic_equalities_two_normals_two_coulomb_verified","gate4_evidence_identity":stored,"gate4_receipt_id":GATE4[2],"query_id":query["query_id"],"contact_order":list(CONTACTS),"active_set_candidates_feasible":len(candidates),"selected_regimes":list(regime),"equality_row_count":6,"projected_delassus_operator_kg_inverse":W.tolist(),"pre_relative_velocity_frame_m_s":u.tolist(),"contact_impulse_frame_n_s":p.tolist(),"post_relative_velocity_frame_m_s":post.tolist(),"equality_impulse_multipliers_n_s":gamma.tolist(),"post_generalized_velocity_change_m_s":delta.tolist(),"equality_residual_m_s":float(np.linalg.norm(A@delta,np.inf)),"normal_complementarity_residual_n_m":normal_res,"coulomb_cone_residual_n_s":cone_res,"maximum_dissipation_alignment_residuals":align,"frictional_work_j":works,"total_frictional_work_j":sum(works),"metric_energy_change_j":float(u@p+.5*p@W@p),"monolithic_objective":objective,"sequential_overwrite_used":False,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["monolithic_two_contact_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
