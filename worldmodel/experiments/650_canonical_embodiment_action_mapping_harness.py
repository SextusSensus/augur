from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.canonical_embodiment_action_mapping import EmbodimentActionMappingError,compile_embodiment_action_mapping
from src.nonlocal_tetrahedral_chain_contract import canonical
D=ROOT/"examples/round650_embodied_action_planning";G=[ROOT/f"data/round-650-{n}-evidence.json" for n in ("fresh-state-receding-horizon","robust-physical-action-minimax","physical-goal-cost-constraint-evaluation","matched-action-causal-effect-attribution","action-conditioned-coupled-transition","action-conditioned-multibody-event-timing","multibody-actuator-action-injection")];REQ=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";EX=ROOT/"examples";EV=ROOT/"data";F=[D/x for x in ("actuator-action.json","action-conditioned-event-query.json","action-conditioned-coupled-transition-query.json","causal-effect-attribution-query.json","physical-goal-cost-constraint-query.json","robust-minimax-selection-query.json","fresh-state-replanning-query.json","embodiment-action-mapping-query.json")]
def compile(q=F[-1],g7=G[0]):return compile_embodiment_action_mapping(g7,*G[1:],REQ,EX,EV,*F[:-1],q)
def main()->int:
 r=compile();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 rec=r["mapping_records"];nonzero=[x for x in rec if x["branch_id"]!="hold"]
 ck("gate7_lineage_and_receipt_bound",r["gate_7_evidence_identity"]=="c798e18fcd900341eaee73553beed5358a77059af7e9588f4c8e5dc34697a1a7" and bool(r["fresh_state_replan_receipt_id"]))
 ck("two_distinct_embodiments",r["embodiment_count"]==2 and {x["embodiment_id"] for x in rec}=={"canonical-si","yaw90-mounted-si"})
 ck("complete_three_branch_mapping",r["branch_count"]==3 and r["mapped_record_count"]==len(rec)==6)
 ck("full_fifteen_dimensional_action",r["canonical_action_dimension"]==15 and r["three_vector_group_count"]==5 and all(len(x["device_command"])==15 for x in rec))
 ck("nontrivial_reverse_and_forward_mapped",len(nonzero)==4 and all(any(abs(v)>0 for v in x["device_command"]) for x in nonzero))
 ck("selected_hold_propagated",r["selected_branch_id"]=="hold" and sum(x["selected"] for x in rec)==2 and all(not any(x["device_command"]) for x in rec if x["selected"]))
 ck("proper_orthogonal_profiles",r["maximum_orthogonality_error"]<=1e-12 and r["maximum_proper_determinant_error"]<=1e-12)
 ck("exact_roundtrip",r["maximum_roundtrip_error"]<=1e-12 and all(x["roundtrip_error"]<=1e-12 for x in rec))
 ck("virtual_power_invariant",r["maximum_virtual_power_error_w"]<=1e-12 and all(x["virtual_power_error_w"]<=1e-12 for x in rec))
 ck("all_group_limits_preserved",r["all_mappings_within_limits"] and all(x["within_limits"] and all(n<=lim+1e-12 for n,lim in zip(x["group_norms"],x["group_limits"])) for x in rec))
 ck("dimensioned_units_preserved",r["units_preserved"] and all(x["group_units"]==["N","N m","N","N","N"] for x in rec))
 ck("signed_branch_symmetry",all(next(x for x in rec if x["embodiment_id"]==e and x["branch_id"]=="reverse")["device_command"]==[-v for v in next(x for x in rec if x["embodiment_id"]==e and x["branch_id"]=="forward")["device_command"]] for e in {x["embodiment_id"] for x in rec}))
 ck("proposal_only_no_dispatch",r["proposal_only"] and not r["action_dispatched"] and not r["hardware_dispatch_performed"])
 ck("no_execution_training_deployment_authority",not any(r[x] for x in ("physical_dynamics_executed","training_executed","deployment_approved","physical_execution_authorized")))
 ck("deterministic_receipt",compile()["embodiment_action_mapping_receipt_id"]==r["embodiment_action_mapping_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g8-") as td:
  td=Path(td);out=td/"o.json";args=[sys.executable,str(ROOT/"build_embodiment_action_mapping.py")]
  for n,p in zip(("gate7","gate6","gate5","gate4","gate3","gate2","gate1"),G):args += ["--"+n,str(p)]
  for n,p in zip(("action","event-query","transition-query","attribution-query","evaluation-query","minimax-query","replan-query","mapping-query"),F):args += ["--"+n,str(p)]
  args += ["--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--output",str(out)];run=subprocess.run(args,capture_output=True,text=True,timeout=120);q=json.loads(F[-1].read_text());att=[]
  for mut in (lambda x:x["profiles"][1].__setitem__("vector_transform",[[2,0,0],[0,1,0],[0,0,1]]),lambda x:x["profiles"][1].__setitem__("vector_transform",[[-1,0,0],[0,1,0],[0,0,1]]),lambda x:x.__setitem__("selected_branch_id","forward"),lambda x:x.__setitem__("limit_policy","clip"),lambda x:x.__setitem__("proposal_only",False),lambda x:x["authority"].__setitem__("hardware_dispatch_permitted",True)):
   z=copy.deepcopy(q);mut(z);p=td/f"q{len(att)}.json";p.write_bytes(canonical(z))
   try:compile(p);att.append(False)
   except (EmbodimentActionMappingError,ValueError,OSError):att.append(True)
  bad=json.loads(G[0].read_text());bad["evidence_identity"]="0"*64;bp=td/"bad.json";bp.write_bytes(canonical(bad))
  try:compile(F[-1],bp);att.append(False)
  except (EmbodimentActionMappingError,ValueError,OSError):att.append(True)
  ck("cli_and_transform_policy_authority_lineage_controls",run.returncode==0 and json.loads(out.read_text())["embodiment_action_mapping_receipt_id"]==r["embodiment_action_mapping_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round650.canonical-embodiment-action-mapping-evidence.v1","round":650,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"embodiment_action_mapping_receipt_id":r["embodiment_action_mapping_receipt_id"],"gate_7_evidence_identity":r["gate_7_evidence_identity"],"embodiment_count":2,"branch_count":3,"mapped_record_count":6,"maximum_roundtrip_error":r["maximum_roundtrip_error"],"maximum_virtual_power_error_w":r["maximum_virtual_power_error_w"],"all_mappings_within_limits":r["all_mappings_within_limits"],"selected_branch_id":r["selected_branch_id"],"proposal_only":True,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-650-canonical-embodiment-action-mapping-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
