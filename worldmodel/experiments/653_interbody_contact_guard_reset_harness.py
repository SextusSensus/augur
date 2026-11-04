from __future__ import annotations

import copy, hashlib, json, math, random, subprocess, sys, tempfile
from decimal import Decimal, getcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.interbody_contact_guard_reset import InterbodyContactGuardResetError, compile_interbody_contact_guard_reset
from src.nonlocal_tetrahedral_chain_contract import canonical

G4 = ROOT / "data/round-653-environment-contact-guard-reset-evidence.json"
POLICY = ROOT / "specs/round653_gate5_interbody_guard_reset_policy.json"


def compile_reset(policy: Path = POLICY, gate4: Path = G4) -> dict:
    return compile_interbody_contact_guard_reset(gate4, policy)


def contains(interval, value):
    return interval[0] <= value <= interval[1]


def root(dx, dv, gain):
    a, b, c = -gain, -(1.0 + dv), 0.001 - dx
    disc = b * b - 4.0 * a * c
    return min(x for x in ((-b + math.sqrt(disc)) / (2.0 * a), (-b - math.sqrt(disc)) / (2.0 * a)) if x >= 0.0)


def main() -> int:
    r = compile_reset(); q = json.loads(POLICY.read_text()); e = r["event_time_interval_s"]; pre = r["pre_reset_state_enclosure"]; post = r["post_reset_state_enclosure"]; checks = []
    def ck(name, value): checks.append({"name": name, "passed": bool(value)})
    ck("gate4_identity_and_bounded_truth_boundary", r["gate_4_evidence_identity"] == "0a0367fe9b9081a1c013c77ab8acf1a2e6ba7a297736f06b3ad933d51e5ed48c" and r["single_hybrid_transition_enclosed"] and not r["continuous_hybrid_reachability_executed"] and not r["continuous_containment_claimed"])
    ck("five_dimensional_uncertainty_lineage_preserved", r["uncertainty_dimension"] == 5 and r["named_symbols_preserved"] == sorted(q["uncertainty_axes"]))
    iso = r["guard_isolation"]
    ck("event_window_brackets_every_trajectory", iso["window_start_gap_interval_m"][0] > 0 and iso["window_end_gap_interval_m"][1] < 0)
    ck("event_interval_positive_and_budgeted", 0 < e[0] < e[1] < q["event_window_s"][1] and r["event_time_interval_width_s"] < 1e-6)
    ck("directed_boundary_signs_isolate_roots", iso["earliest_pre_event_gap_interval_m"][0] > 0 and iso["earliest_post_boundary_gap_interval_m"][0] <= 0 and iso["latest_pre_boundary_gap_interval_m"][1] >= 0 and iso["latest_post_event_gap_interval_m"][1] < 0 and iso["bisection_iterations_per_boundary"] == 64)
    ck("closing_and_separating_relative_signs", pre["body_a_linear_velocity_interval_m_s"][0][0] > 0 and r["post_reset_relative_separation_velocity_interval_m_s"][0] > 0 and r["strictly_closing_before_reset"] and r["strictly_separating_after_reset"])
    rng = random.Random(65305); roots = before = after = impulses = energies = momentum = restitution = True
    m1, m2 = q["body_a"]["mass_kg"], q["body_b"]["mass_kg"]; cor = q["reset"]["coefficient_of_restitution"]
    for _ in range(4096):
        dx=rng.uniform(-2e-7,2e-7);dy=rng.uniform(-2e-7,2e-7);dz=rng.uniform(-5e-9,5e-9);dv=rng.uniform(-2e-4,2e-4);gain=rng.uniform(.98,1.02);t=root(dx,dv,gain);roots &= contains(e,t)
        p0=q["body_a"]["center_m"];v0=q["body_a"]["linear_velocity_m_s"];f=q["body_a_constant_world_force_n"]; offsets=(dx,dy,dz); vo=(dv,0,0); p=[]; va=[]
        for i in range(3):
            vi=v0[i]+vo[i];ai=f[i]*gain/m1;p.append(p0[i]+offsets[i]+vi*t+.5*ai*t*t);va.append(vi+ai*t)
        p[0]=q["body_b"]["center_m"][0]-q["contact"]["clearance_m"]
        va2=((m1-cor*m2)/(m1+m2))*va[0];vb2=((1+cor)*m1/(m1+m2))*va[0];j=(1+cor)*m1*m2/(m1+m2)*va[0];loss=.5*(m1*m2/(m1+m2))*(1-cor*cor)*va[0]*va[0]
        before &= all(contains(pre["body_a_center_interval_m"][i],p[i]) and contains(pre["body_a_linear_velocity_interval_m_s"][i],va[i]) for i in range(3))
        after &= contains(post["body_a_linear_velocity_interval_m_s"][0],va2) and contains(post["body_b_linear_velocity_interval_m_s"][0],vb2) and all(contains(post["body_a_linear_velocity_interval_m_s"][i],va[i]) for i in (1,2))
        impulses &= contains(r["normal_impulse_interval_n_s"],j);energies &= contains(r["normal_energy_dissipated_interval_j"],loss)
        momentum &= math.isclose(m1*va[0],m1*va2+m2*vb2,rel_tol=0,abs_tol=1e-14);restitution &= math.isclose(vb2-va2,cor*va[0],rel_tol=0,abs_tol=1e-14)
    ck("4096_exact_quadratic_interbody_roots_enclosed",roots);ck("4096_exact_pre_reset_states_enclosed",before);ck("4096_exact_two_body_reset_states_enclosed",after);ck("4096_impulse_and_energy_values_enclosed",impulses and energies);ck("two_body_momentum_is_conserved_pointwise",momentum);ck("newton_relative_restitution_holds_pointwise",restitution)
    contact_x=q["body_b"]["center_m"][0]-q["contact"]["clearance_m"]
    ck("contact_manifold_and_tangential_impulse_invariants",contains(pre["body_a_center_interval_m"][0],contact_x) and post["body_a_center_interval_m"]==pre["body_a_center_interval_m"] and post["body_a_linear_velocity_interval_m_s"][1:]==pre["body_a_linear_velocity_interval_m_s"][1:] and post["body_b_linear_velocity_interval_m_s"][1:]==[[0.,0.],[0.,0.]])
    getcontext().prec=80; decimal_ok=True
    for dx in (Decimal("-0.0000002"),Decimal("0.0000002")):
     for dv in (Decimal("-0.0002"),Decimal("0.0002")):
      for gain in (Decimal("0.98"),Decimal("1.02")):
       a=-gain;b=-(Decimal(1)+dv);c=Decimal("0.001")-dx;d=b*b-Decimal(4)*a*c;roots_d=((-b+d.sqrt())/(Decimal(2)*a),(-b-d.sqrt())/(Decimal(2)*a));decimal_ok &= contains(e,float(min(x for x in roots_d if x>=0)))
    ck("high_precision_corner_root_oracle_enclosed",decimal_ok)
    ck("deterministic_interbody_receipt",compile_reset()["interbody_contact_guard_reset_receipt_id"]==r["interbody_contact_guard_reset_receipt_id"])
    with tempfile.TemporaryDirectory(prefix="wm653-g5-") as t:
     td=Path(t);out=td/"nested/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_interbody_contact_guard_reset.py"),"--gate4",str(G4),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);cli=json.loads(out.read_text()) if out.is_file() else {};attacks=[]
     muts=(lambda z:z.__setitem__("event_window_s",[0.,.0005]),lambda z:z["body_b"].__setitem__("mass_kg",1.),lambda z:z["contact"].__setitem__("clearance_m",.1),lambda z:z["reset"].__setitem__("coefficient_of_restitution",1.2),lambda z:z["uncertainty_axes"].__setitem__("actuator_gain",[.5,1.5]),lambda z:z["modalities"].__setitem__("video_input",True),lambda z:z["authority"].__setitem__("physical_execution_authorized",True))
     for i,mut in enumerate(muts):
      z=copy.deepcopy(q);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
      try:compile_reset(p);attacks.append(False)
      except (InterbodyContactGuardResetError,ValueError,OSError):attacks.append(True)
     bad=json.loads(G4.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad-g4.json";bp.write_bytes(canonical(bad))
     try:compile_reset(POLICY,bp);attacks.append(False)
     except (InterbodyContactGuardResetError,ValueError,OSError):attacks.append(True)
     ck("cli_policy_lineage_modality_authority_and_claim_controls",run.returncode==0 and cli.get("interbody_contact_guard_reset_receipt_id")==r["interbody_contact_guard_reset_receipt_id"] and all(attacks) and not any(r[k] for k in ("continuous_hybrid_reachability_executed","continuous_containment_claimed","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
    passed=sum(x["passed"] for x in checks);ev={"schema":"worldmodel.round653.interbody-contact-guard-reset-evidence.v1","round":653,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate_4_evidence_identity":r["gate_4_evidence_identity"],"interbody_contact_guard_reset_receipt_id":r["interbody_contact_guard_reset_receipt_id"],"uncertainty_dimension":5,"deterministic_continuum_sample_count":4096,"event_time_interval_s":e,"event_time_interval_width_s":r["event_time_interval_width_s"],"interbody_guard_isolated":True,"reset_map_enclosed":True,"single_hybrid_transition_enclosed":True,"continuous_hybrid_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};ev["evidence_identity"]=hashlib.sha256(canonical(ev)).hexdigest();(ROOT/"data/round-653-interbody-contact-guard-reset-evidence.json").write_bytes(canonical(ev));assert len(checks)==16,len(checks);assert passed==16,json.dumps(ev,indent=2);print(json.dumps(ev,indent=2));return 0


if __name__=="__main__":raise SystemExit(main())
