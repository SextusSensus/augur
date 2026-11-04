"""Round 329 sealed native all-obstacle action-filter audit."""
import hashlib,importlib.util,json,os,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r328",ROOT/"experiments"/"328_native_bounded_jerk_safety_kernel_harness.py");r328=importlib.util.module_from_spec(spec);spec.loader.exec_module(r328)
spec=importlib.util.spec_from_file_location("r323",ROOT/"experiments"/"323_no_code_calibration_bundle_harness.py");r323=importlib.util.module_from_spec(spec);spec.loader.exec_module(r323)
from src.no_code_calibration_bundle import compile_no_code_calibration_bundle
from src.portable_bundle_runtime import load_verified_bundle_bytes,select_runtime_configuration
from src.sealed_evaluation import canonical
CPP=ROOT/"native"/"multi_obstacle_action_filter.cpp";KERNEL=ROOT/"native"/"bounded_jerk_safety_kernel.cpp";VS=r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\Common7\Tools\VsDevCmd.bat"
def action(identity,start,end=None):
 start=np.array(start,dtype=float);return{"id":identity,"start":start,"end":start.copy()if end is None else np.array(end,dtype=float)}
def obstacle(identity,center=(0,0,0),**kw):
 x={"id":identity,"center_start":np.array(center,dtype=float),"center_end":np.array(center,dtype=float),"orientation":np.eye(3),"axes":np.array([.04,.005,.003]),"omega":np.zeros(3),"alpha":np.zeros(3),"omega_std":0.,"alpha_std":0.};x.update(kw);return x
def fixture(actions=None,obstacles=None,**kw):
 x={"actions":[action(11,[0,-.08,0]),action(12,[0,-.02,0])]if actions is None else actions,"obstacles":[obstacle(101)]if obstacles is None else obstacles,"slices":32,"dt":.01,"sigma":3.,"radius":0.,"margin":0.,"jerk":0.};x.update(kw);return x
def pair_input(f,a,o):return{"slices":f["slices"],"dt":f["dt"],"sigma":f["sigma"],"radius":f["radius"],"margin":f["margin"],"start":a["start"]-o["center_start"],"end":a["end"]-o["center_end"],"orientation":o["orientation"],"axes":o["axes"],"omega":o["omega"],"alpha":o["alpha"],"omega_std":o["omega_std"],"alpha_std":o["alpha_std"],"jerk":f["jerk"]}
def reference(f):
 rows=[]
 for a in f["actions"]:
  certificates=[(o["id"],r328.reference(pair_input(f,a,o)))for o in f["obstacles"]];minimum=min(c[1]["minimum_margin"]for c in certificates);witness=min(i for i,c in certificates if c["minimum_margin"]==minimum);safe=all(c["safe"]for _,c in certificates);rows.append({"action_id":a["id"],"blocking_obstacle_id":0 if safe else witness,"evaluated_pairs":len(certificates),"minimum_margin":minimum,"safe":safe})
 return rows
def line(f):
 values=[len(f["actions"]),len(f["obstacles"]),f["slices"],f["dt"],f["sigma"],f["radius"],f["margin"],f["jerk"]]
 for a in f["actions"]:values.extend([a["id"],*a["start"],*a["end"]])
 for o in f["obstacles"]:values.extend([o["id"],*o["center_start"],*o["center_end"],*o["orientation"].reshape(-1),*o["axes"],*o["omega"],*o["alpha"],o["omega_std"],o["alpha_std"]])
 return" ".join(str(v)for v in values)+"\n"
def native(exe,f=None,raw=None):
 p=subprocess.run([str(exe)],input=line(f)if raw is None else raw,text=True,capture_output=True);return json.loads(p.stdout),p.returncode
def semantic(x):return{k:v for k,v in x.items()if k!="filter_ns"}
def main():
 prior_path=ROOT/"data"/"round-328-native-bounded-jerk-safety-kernel.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);manifest,inputs=r323.fixtures();bundle=compile_no_code_calibration_bundle(manifest,inputs);config=select_runtime_configuration(load_verified_bundle_bytes(canonical(bundle)),"cam_a","pose_v1","fast","arm_v1")["runtime_configuration"];bound=config["angular_jerk_bound"]
 cases=[fixture(),fixture(actions=[action(1,[0,-.08,0]),action(2,[.1,-.08,0])],obstacles=[obstacle(7),obstacle(8,center=(.1,0,0))]),fixture(actions=[action(1,[0,-.02,0]),action(2,[.1,-.02,0])],obstacles=[obstacle(7),obstacle(8,center=(.1,0,0))]),fixture(actions=[action(21,[0,-.002,0]),action(22,[0,-.002,0])],obstacles=[obstacle(9),obstacle(3)]),fixture(actions=[action(31,[0,-.0050000001,0]),action(32,[0,-.0049999999,0])],obstacles=[obstacle(4)]),fixture(actions=[action(41,[0,-.02,0])],obstacles=[obstacle(5,omega=np.array([0.,0.,8.]),omega_std=2.,alpha_std=20.)],jerk=bound)]
 with tempfile.TemporaryDirectory()as directory:
  root=Path(directory);exe=root/"filter.exe";batch=root/"compile.bat";batch.write_text(f'@echo off\ncall "{VS}" -arch=x64 >nul\ncl /nologo /std:c++17 /O2 /W4 /WX /EHsc "{CPP}" /Fe:"{exe}"\n',encoding="ascii");compiled=subprocess.run([os.environ["ComSpec"],"/d","/c",str(batch)],text=True,capture_output=True);clean=compiled.returncode==0 and compiled.stderr.strip()==""and"warning"not in compiled.stdout.lower()and exe.is_file()
  outputs=[];decision_parity=True;max_margin=0.;pair_exact=True
  for case in cases:
   expected=reference(case);actual,code=native(exe,case);outputs.append(actual);decision_parity=decision_parity and code==0 and[(x["action_id"],x["safe"],x["blocking_obstacle_id"])for x in actual["results"]]==[(x["action_id"],x["safe"],x["blocking_obstacle_id"])for x in expected];max_margin=max(max_margin,max(abs(x["minimum_margin"]-y["minimum_margin"])for x,y in zip(actual["results"],expected)));pair_exact=pair_exact and actual["evaluated_pairs"]==len(case["actions"])*len(case["obstacles"])and all(x["evaluated_pairs"]==len(case["obstacles"])for x in actual["results"])
  perm={**cases[1],"obstacles":list(reversed(cases[1]["obstacles"]))};permuted,_=native(exe,perm);permutation=semantic(permuted)["results"]==semantic(outputs[1])["results"]
  replay1,_=native(exe,cases[0]);replay2,_=native(exe,cases[0]);replay=semantic(replay1)==semantic(replay2)
  malformed=[fixture(obstacles=[]),fixture(jerk=-1),fixture(actions=[action(1,[float("nan"),0,0])]),fixture(obstacles=[obstacle(1,axes=np.array([.04,-.005,.003]))]),fixture(actions=[action(1,[0,-.08,0]),action(1,[0,-.07,0])]),fixture(obstacles=[obstacle(2),obstacle(2,center=(1,0,0))]),fixture(actions=[action(i+1,[0,-.08-i*.001,0])for i in range(17)]),fixture(obstacles=[obstacle(i+1,center=(i,0,0))for i in range(33)])]
  rejected=0
  for bad in malformed:
   result,code=native(exe,bad);rejected+=int(code!=0 and result["status"]=="error"and result["admissible_count"]==0 and result["results"]==[])
  missing,missing_code=native(exe,raw="");rejected+=int(missing_code!=0 and missing["admissible_count"]==0 and missing["results"]==[])
  maximum=fixture(actions=[action(i+1,[0,-.08-i*.001,0])for i in range(16)],obstacles=[obstacle(i+1,center=(i*.1,0,0))for i in range(32)],slices=8,jerk=bound);timings=[native(exe,maximum)[0]["filter_ns"]for _ in range(20)];p50=float(np.percentile(timings,50));p99=float(np.percentile(timings,99));maximum_out,_=native(exe,maximum)
  source=CPP.read_text();region=source[source.index("static FilterOutput filter"):source.index("static void error")];allocation_free=all(t not in region for t in("new ","malloc","std::vector","push_back"))and"std::array<Action,MAX_ACTIONS>"in source and"std::array<Obstacle,MAX_OBSTACLES>"in source;source_hash=hashlib.sha256(CPP.read_bytes()).hexdigest();binary_hash=hashlib.sha256(exe.read_bytes()).hexdigest();binary_bytes=exe.stat().st_size
 gates=[("round328_native_geometry_evidence_is_preserved",prior["result"]=="PASS"and prior["summary"]["gates_passed"]==10 and hashlib.sha256(KERNEL.read_bytes()).hexdigest()==prior["summary"]["source_sha256"]),("python_all_pairs_decisions_margins_and_witnesses_match",decision_parity and max_margin<=1e-12),("every_declared_pair_is_evaluated_before_conjunctive_decision",pair_exact),("obstacle_permutation_candidate_order_duplicate_actions_and_ties_are_deterministic",permutation and replay and outputs[3]["results"][0]["blocking_obstacle_id"]==3 and[x["action_id"]for x in outputs[3]["results"]]==[21,22]),("empty_invalid_nonfinite_duplicate_missing_and_capacity_inputs_fail_closed",rejected==9),("fixed_capacity_checked_allocation_free_filtering_holds",allocation_free and maximum_out["evaluated_pairs"]==16*32 and all(x["allocation_free_fixed_capacity"]for x in outputs)),("warning_clean_build_replay_and_empirical_capacity_timing_hold",clean and p50>0 and p99<10_000_000),("round327_configuration_bound_and_round328_kernel_are_consumed_directly",cases[-1]["jerk"]==bound==prior["summary"]["configuration_jerk_bound"]and'#include "bounded_jerk_safety_kernel.cpp"'in source),("hashes_pair_counts_and_near_boundary_fixture_are_recorded",len(source_hash)==len(binary_hash)==64 and outputs[4]["results"][0]["safe"]!=outputs[4]["results"][1]["safe"]),("filter_is_proposal_only_without_hardware_or_execution_authority",all(x["proposal_only"]and not x["hardware_approved"]and not x["execution_authorized"]for x in outputs))]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":329,"title":"Native fixed-capacity multi-obstacle action filter","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"fixtures":len(cases),"malformed_rejections":rejected,"maximum_margin_error":max_margin,"maximum_capacity_pairs":maximum_out["evaluated_pairs"],"permutation_exact":permutation,"semantic_replay_exact":replay,"tie_blocking_obstacle_id":outputs[3]["results"][0]["blocking_obstacle_id"],"duplicate_action_order":[x["action_id"]for x in outputs[3]["results"]],"filter_ns_p50_at_16x32x8":p50,"filter_ns_p99_at_16x32x8":p99,"configuration_jerk_bound":bound,"binary_bytes":binary_bytes,"source_sha256":source_hash,"binary_sha256":binary_hash,"round328_evidence_sha256":hashlib.sha256(prior_bytes).hexdigest(),"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A warning-clean fixed-capacity C++17 filter composes the Round 328 certificate over every declared action-obstacle pair with deterministic conjunctive decisions for the sealed fixtures.","not_demonstrated":"Planner optimality, perception quality, ROS2/DDS integration, hard WCET, hardware safety, deployment approval, or authority."}}
 (ROOT/"data"/"round-329-native-multi-obstacle-action-filter.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
