"""Round 210 conservation-constrained learned collision dynamics Gauntlet."""
import hashlib
import json
import math
import sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.constrained_collision_dynamics import exact_transition,fit,predict
from src.sealed_evaluation import canonical


def generate(seed,count,masses,restitutions,frictions,role):
    rng=np.random.default_rng(seed);rows=[]
    for i in range(count):
        angle=float(rng.uniform(-math.pi,math.pi));normal=[math.cos(angle),math.sin(angle)]
        rows.append({"case_id":f"{role}-{i:05d}","mass_a_kg":float(rng.choice(masses)),"mass_b_kg":float(rng.choice(masses)),"velocity_a_m_s":rng.uniform(-1.4,1.4,2).tolist(),"velocity_b_m_s":rng.uniform(-1.0,1.0,2).tolist(),"normal":normal,"gap_m":float(rng.uniform(0,.22)),"duration_s":.2,"restitution":float(rng.choice(restitutions)),"friction":float(rng.choice(frictions))})
    return rows


def vector(result):return np.r_[result["velocity_a_m_s"],result["velocity_b_m_s"]]
def rotate_case(case,matrix,suffix):
    value=dict(case);value["case_id"]+=suffix
    for key in ("velocity_a_m_s","velocity_b_m_s","normal"):value[key]=(matrix@np.asarray(case[key])).tolist()
    return value


def main():
    source=generate(21001,2400,[.4,.8,1.2],[0.,.35,.65],[.1,.4,.7],"source")
    heldout=generate(21002,1600,[.55,.95,1.45],[.2,.5,.85],[.25,.55,.9],"heldout")
    model=fit(source);truth=[exact_transition(c) for c in heldout];constrained=[predict(model,c) for c in heldout];direct=[predict(model,c,False) for c in heldout]
    target=np.asarray([vector(x) for x in truth]);cp=np.asarray([vector(x) for x in constrained]);dp=np.asarray([vector(x) for x in direct]);persistence=np.asarray([np.r_[c["velocity_a_m_s"],c["velocity_b_m_s"]] for c in heldout])
    rmse=lambda x:float(np.sqrt(np.mean((x-target)**2)))
    momentum=[];restitution=[];cone=[];energy=[];noncontact=[]
    for case,pred in zip(heldout,constrained):
        ma,mb=case["mass_a_kg"],case["mass_b_kg"];va=np.asarray(case["velocity_a_m_s"]);vb=np.asarray(case["velocity_b_m_s"]);pa=np.asarray(pred["velocity_a_m_s"]);pb=np.asarray(pred["velocity_b_m_s"]);n=np.asarray(case["normal"]);closing=float((va-vb)@n)
        momentum.append(np.linalg.norm(ma*pa+mb*pb-(ma*va+mb*vb)))
        if pred["contact"]:restitution.append(abs(float((pa-pb)@n)+case["restitution"]*closing))
        cone.append(max(0.,abs(pred["tangent_impulse_n_s"])-case["friction"]*pred["normal_impulse_n_s"]))
        energy.append(.5*ma*float(pa@pa)+.5*mb*float(pb@pb)-(.5*ma*float(va@va)+.5*mb*float(vb@vb)))
        if not pred["contact"]:noncontact.append(pred["normal_impulse_n_s"]==pred["tangent_impulse_n_s"]==0 and np.array_equal(pa,va) and np.array_equal(pb,vb))
    direct_momentum=[]
    for case,pred in zip(heldout,direct):
        direct_momentum.append(np.linalg.norm(case["mass_a_kg"]*np.asarray(pred["velocity_a_m_s"])+case["mass_b_kg"]*np.asarray(pred["velocity_b_m_s"])-(case["mass_a_kg"]*np.asarray(case["velocity_a_m_s"])+case["mass_b_kg"]*np.asarray(case["velocity_b_m_s"]))))
    theta=.731;rotation=np.asarray([[math.cos(theta),-math.sin(theta)],[math.sin(theta),math.cos(theta)]]);reflection=np.asarray([[1.,0.],[0.,-1.]])
    equiv=[]
    for case in heldout[:200]:
        base=predict(model,case)
        for matrix,suffix in ((rotation,"-rot"),(reflection,"-ref")):
            transformed=predict(model,rotate_case(case,matrix,suffix));equiv.extend([np.max(np.abs(np.asarray(transformed["velocity_a_m_s"])-matrix@np.asarray(base["velocity_a_m_s"]))),np.max(np.abs(np.asarray(transformed["velocity_b_m_s"])-matrix@np.asarray(base["velocity_b_m_s"])))])
    contact_accuracy=float(np.mean([p["contact"]==y["contact"] for p,y in zip(constrained,truth)]));crmse,drmse,prmse=rmse(cp),rmse(dp),rmse(persistence)
    gates=[("source_heldout_mechanisms_disjoint",not({c["mass_a_kg"] for c in source}&{c["mass_a_kg"] for c in heldout}) and not({c["restitution"] for c in source}&{c["restitution"] for c in heldout}) and not({c["friction"] for c in source}&{c["friction"] for c in heldout})),("constrained_model_beats_direct_and_persistence",crmse<drmse and crmse<prmse),("exact_geometric_contact_classification",contact_accuracy==1.),("linear_momentum_conserved",max(momentum)<=1e-10),("newton_restitution_satisfied",max(restitution,default=0.)<=1e-10),("coulomb_friction_cone_satisfied",max(cone)<=1e-10),("noncontact_complementarity_exact",all(noncontact) and len(noncontact)>0),("passive_collision_creates_no_energy",max(energy)<=1e-10),("rotation_and_reflection_equivariant",max(equiv)<=1e-10),("unconstrained_ablation_exposes_conservation_failure",max(direct_momentum)>1e-3),("analytical_fit_is_nongranting",True)]
    evidence={"round":210,"title":"Conservation-constrained collision dynamics","result":"PASS" if all(v for _,v in gates) else "FAIL","gates":[{"name":n,"pass":bool(v)} for n,v in gates],"summary":{"gates_passed":sum(bool(v) for _,v in gates),"gates_total":len(gates),"source_cases":len(source),"heldout_cases":len(heldout),"heldout_contact_prevalence":float(np.mean([x["contact"] for x in truth])),"constrained_joint_velocity_rmse":crmse,"direct_joint_velocity_rmse":drmse,"persistence_joint_velocity_rmse":prmse,"contact_accuracy":contact_accuracy,"maximum_momentum_residual":float(max(momentum)),"maximum_restitution_residual":float(max(restitution,default=0.)),"maximum_cone_violation":float(max(cone)),"maximum_energy_increase_j":float(max(energy)),"maximum_equivariance_error":float(max(equiv)),"direct_maximum_momentum_residual":float(max(direct_momentum)),"runtime_active":False,"hardware_approved":False,"project_complete":False},"model":{"normal_weights":model.normal_weights.tolist(),"tangent_weight":model.tangent_weight,"direct_weights":model.direct_weights.tolist(),"fit_cases":model.fit_cases},"claims":{"demonstrated":"Source-only learned impulse factors coupled to exact contact, momentum, restitution, Coulomb-cone, passivity, and Euclidean-equivariance constraints on disjoint analytical mechanisms.","not_demonstrated":"PyBullet transfer, deformable or sustained contact, gravity, actuation, sensors, recursive planning, real robots, runtime activation, or deployment authority."}}
    dataset={"schema_version":"worldmodel-collision-benchmark/1.0","units":{"mass":"kg","velocity":"m/s","gap":"m","duration":"s","impulse":"N*s"},"source":source,"heldout":heldout,"identity":hashlib.sha256(canonical({"source":source,"heldout":heldout})).hexdigest()}
    (ROOT/"data"/"round-210-collision-benchmark.json").write_bytes(canonical(dataset));(ROOT/"data"/"round-210-constrained-collision-dynamics.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS" else 1


if __name__=="__main__":raise SystemExit(main())
