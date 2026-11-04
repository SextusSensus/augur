from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multibody_contact_lifecycle_audit import MultibodyLifecycleError,compile_multibody_contact_lifecycle
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 p={"gate7":ROOT/"data/round-649-multibody-event-driven-transition-evidence.json","gate6":ROOT/"data/round-649-multibody-monolithic-coulomb-response-evidence.json","gate5":ROOT/"data/round-649-multibody-coupled-delassus-evidence.json","gate4":ROOT/"data/round-649-multibody-contact-frame-jacobian-evidence.json","gate3":ROOT/"data/round-649-multibody-continuous-event-order-evidence.json","gate2":ROOT/"data/round-649-multibody-contact-candidate-witness-evidence.json","gate1":ROOT/"data/round-649-multibody-contact-graph-scene-contract-evidence.json","predecessor":ROOT/"data/round-648-packaging-regression-seal-evidence.json","mesh":ROOT/"examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json","scene":ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json","candidate_query":ROOT/"examples/round649_multibody_contact_graph/contact-candidate-query.json","event_query":ROOT/"examples/round649_multibody_contact_graph/continuous-event-order-query.json","jacobian_query":ROOT/"examples/round649_multibody_contact_graph/contact-jacobian-query.json","delassus_query":ROOT/"examples/round649_multibody_contact_graph/coupled-delassus-query.json","response_query":ROOT/"examples/round649_multibody_contact_graph/monolithic-coulomb-response-query.json","transition_query":ROOT/"examples/round649_multibody_contact_graph/event-driven-transition-query.json","lifecycle_query":ROOT/"examples/round649_multibody_contact_graph/contact-lifecycle-query.json"};names=tuple(p);q=json.loads(p["lifecycle_query"].read_text(encoding="utf-8"))
 def compile_value(value=q,g7=p["gate7"]):
  with tempfile.TemporaryDirectory(prefix="wm649-g8-value-") as t:
   x=Path(t)/"query.json";x.write_bytes(canonical(value));return compile_multibody_contact_lifecycle(g7,*[p[n] for n in names[1:-1]],x)
 def rejected(value=q,g7=p["gate7"]):
  try:compile_value(value,g7)
  except (MultibodyLifecycleError,OSError,ValueError):return True
  return False
 r=compile_multibody_contact_lifecycle(*[p[n] for n in names]);obs=r["observations"]
 check("gate7_identity_and_receipt_bound",r["gate_7_evidence_identity"]=="5d33a0423f50e958fe6c35a6e5d5232623d674c5e62813d06fceac1b47b99ca9" and r["multibody_transition_receipt_id"]=="85d56c2ad25de85d6dde31aab319da8a7483a6a5ddce7f849e31796a66121eac")
 check("lifecycle_contract_verified",r["schema"]=="worldmodel.multibody-contact-lifecycle-audit.v1" and r["status"]=="identity_hysteresis_and_no_zeno_verified")
 check("body_environment_contact_identities_preserved",r["identity_preserved"] and len(r["body_ids"])==2 and len(r["environment_ids"])==1 and len(r["contact_ids"])==2)
 check("contact_body_endpoints_stable",r["contact_body_endpoints"]=={"environment:sphere--moving-ceiling":["rigid:sphere","environment:moving-ceiling"],"interbody:sphere--chain-face":["rigid:sphere","deformable:chain"]})
 check("pre_event_contacts_inactive",set(obs[0]["states"].values())=={"inactive"} and min(obs[0]["signed_gap_m"].values())>0)
 check("simultaneous_creation_coalesced",r["coalesced_simultaneous_creation_count"]==2 and r["event_groups"][0]["coalesced"] and set(r["event_groups"][0]["contact_ids"])==set(r["contact_ids"]))
 check("environment_contact_persists",obs[-1]["states"]["environment:sphere--moving-ceiling"]=="persistent" and abs(obs[-1]["signed_gap_m"]["environment:sphere--moving-ceiling"])<=1e-10)
 check("interbody_contact_releases_by_gap_and_speed",obs[-1]["states"]["interbody:sphere--chain-face"]=="released" and obs[-1]["signed_gap_m"]["interbody:sphere--chain-face"]>=2e-5 and obs[-1]["normal_relative_speed_m_s"]["interbody:sphere--chain-face"]>=.02)
 check("transition_counts_bounded",r["transition_counts"]=={"environment:sphere--moving-ceiling":1,"interbody:sphere--chain-face":2})
 check("minimum_dwell_certified",r["minimum_contact_dwell_s"]>=.0015)
 check("distinct_event_separation_certified",r["minimum_distinct_event_separation_s"]>=.0015)
 check("terminal_active_and_released_sets_exact",r["terminal_active_contacts"]==["environment:sphere--moving-ceiling"] and r["terminal_released_contacts"]==["interbody:sphere--chain-face"])
 check("finite_no_zeno_certificate",not r["zeno_detected"] and r["finite_transition_bound_verified"])
 check("audit_only_nonexecuting_boundary",not any(r[n] for n in ("simulation_step_computed","physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_multibody_contact_lifecycle(*[p[n] for n in names])["multibody_lifecycle_receipt_id"]==r["multibody_lifecycle_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm649-g8-") as t:
  root=Path(t);out=root/"deep/output.json";cmd=[sys.executable,str(ROOT/"build_multibody_contact_lifecycle_audit.py")]
  for n,x in p.items():cmd.extend(["--"+n.replace("_","-"),str(x)])
  cmd.extend(["--output",str(out)]);run=subprocess.run(cmd,cwd=root,capture_output=True,text=True);relocated=run.returncode==0 and json.loads(out.read_text(encoding="utf-8"))["multibody_lifecycle_receipt_id"]==r["multibody_lifecycle_receipt_id"]
  release=copy.deepcopy(q);release["release_gap_threshold_m"]=.001;dwell=copy.deepcopy(q);dwell["minimum_contact_dwell_s"]=.003;active=copy.deepcopy(q);active["expected_terminal_active_contacts"]=[];authority=copy.deepcopy(q);authority["authority"]["physical_execution_authorized"]=True;g=json.loads(p["gate7"].read_text(encoding="utf-8"));g["evidence_identity"]="0"*64;bad=root/"gate7.json";bad.write_bytes(canonical(g));check("cli_and_release_dwell_active_authority_lineage_controls",relocated and rejected(release) and rejected(dwell) and rejected(active) and rejected(authority) and rejected(g7=bad))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round649.multibody-contact-lifecycle-audit-evidence.v1","round":649,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"multibody_lifecycle_receipt_id":r["multibody_lifecycle_receipt_id"],"gate_7_evidence_identity":r["gate_7_evidence_identity"],"transition_counts":r["transition_counts"],"coalesced_simultaneous_creation_count":r["coalesced_simultaneous_creation_count"],"minimum_contact_dwell_s":r["minimum_contact_dwell_s"],"minimum_distinct_event_separation_s":r["minimum_distinct_event_separation_s"],"terminal_active_contacts":r["terminal_active_contacts"],"terminal_released_contacts":r["terminal_released_contacts"],"zeno_detected":r["zeno_detected"],"repository_fixture_only":True,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-649-multibody-contact-lifecycle-audit-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
