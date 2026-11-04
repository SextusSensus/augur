#!/usr/bin/env python3
"""Independent kinematic and contact-mechanics audit for Round 630 Gate 6."""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def scalar(block: str, name: str, default: float = 0.0) -> float:
    match = re.search(rf"(?m)^\s*{re.escape(name)}:\s*([-+0-9.eE]+)", block)
    return float(match.group(1)) if match else default


def section(block: str, name: str) -> str:
    start = re.search(rf"(?m)^\s*{re.escape(name)}\s*\{{", block)
    require(start is not None, f"missing protobuf section {name}")
    open_index = block.find("{", start.start()); depth = 1; index = open_index + 1
    while index < len(block) and depth:
        depth += (block[index] == "{") - (block[index] == "}"); index += 1
    require(depth == 0, f"unterminated protobuf section {name}")
    return block[open_index + 1:index - 1]


def pose_from_block(block: str) -> dict[str, Any]:
    name = re.search(r'(?m)^\s*name:\s*"([^"]+)"', block)
    require(name is not None, "unnamed pose")
    position = section(block, "position"); orientation = section(block, "orientation")
    return {"name": name.group(1), "position": [scalar(position, axis) for axis in "xyz"],
            "orientation": [scalar(orientation, axis) for axis in "xyz"] + [scalar(orientation, "w", 1.0)]}


def pose_messages(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    starts = [match.start() for match in re.finditer(r"(?m)^header \{", text)] + [len(text)]
    messages: list[dict[str, Any]] = []
    for begin, end in zip(starts, starts[1:]):
        block = text[begin:end]
        stamp = section(block, "stamp")
        timestamp_ns = int(scalar(stamp, "sec")) * 1_000_000_000 + int(scalar(stamp, "nsec"))
        poses: dict[str, Any] = {}; index = 0
        while True:
            match = re.search(r"(?m)^pose \{", block[index:])
            if not match: break
            open_index = block.find("{", index + match.start()); depth = 1; cursor = open_index + 1
            while cursor < len(block) and depth:
                depth += (block[cursor] == "{") - (block[cursor] == "}"); cursor += 1
            item = pose_from_block(block[open_index + 1:cursor - 1]); poses[item["name"]] = item; index = cursor
        messages.append({"timestamp_ns": timestamp_ns, "poses": poses})
    require(len(messages) >= 10, f"{path}: insufficient pose trajectory")
    require(all(b["timestamp_ns"] > a["timestamp_ns"] for a, b in zip(messages, messages[1:])),
            f"{path}: nonmonotonic pose time")
    return messages


def quat_multiply(a: list[float], b: list[float]) -> list[float]:
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return [aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx,
            aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz]


def axis_quaternion(axis: list[float], angle: float) -> list[float]:
    norm = math.sqrt(sum(value*value for value in axis)); require(norm > 0, "zero joint axis")
    scale = math.sin(angle/2.0)/norm
    return [axis[0]*scale, axis[1]*scale, axis[2]*scale, math.cos(angle/2.0)]


def quat_rotate(q: list[float], p: list[float]) -> list[float]:
    return quat_multiply(quat_multiply(q, [*p, 0.0]), [-q[0], -q[1], -q[2], q[3]])[:3]


def compose(a: dict[str, list[float]], b: dict[str, list[float]]) -> dict[str, list[float]]:
    rotated = quat_rotate(a["orientation"], b["position"])
    return {"position": [x+y for x, y in zip(a["position"], rotated)],
            "orientation": quat_multiply(a["orientation"], b["orientation"])}


def pose_text(element: ET.Element) -> list[float]:
    values = [float(value) for value in (element.findtext("pose") or "0 0 0 0 0 0").split()]
    require(len(values) == 6 and max(abs(value) for value in values[3:]) <= 1e-15,
            "Gate 6 FK oracle only accepts the preregistered zero-RPY link frames")
    return values


def arm_fk_from_sdf(path: Path, coordinates: dict[str, float]) -> dict[str, list[float]]:
    model = ET.parse(path).getroot().find("model"); require(model is not None, "arm model absent")
    links = {item.attrib["name"]: item for item in model.findall("link")}
    joints = {item.findtext("child"): item for item in model.findall("joint")}
    current = "arm_base"; transform = {"position":[0.0,0.0,0.0], "orientation":[0.0,0.0,0.0,1.0]}
    visited = {current}
    while current != "gripper_frame":
        children = [name for name, joint in joints.items() if joint.findtext("parent") == current]
        require(len(children) == 1, f"arm chain branches or terminates at {current}")
        child = children[0]; joint = joints[child]; fixed = pose_text(links[child])
        transform = compose(transform, {"position":fixed[:3], "orientation":[0.0,0.0,0.0,1.0]})
        axis = [float(value) for value in (joint.findtext("axis/xyz") or "").split()]
        value = coordinates[joint.attrib["name"]]
        if joint.attrib["type"] == "revolute":
            transform = compose(transform, {"position":[0.0,0.0,0.0], "orientation":axis_quaternion(axis, value)})
        elif joint.attrib["type"] == "prismatic":
            transform = compose(transform, {"position":[component*value for component in axis],
                                            "orientation":[0.0,0.0,0.0,1.0]})
        else: raise AssertionError(f"unsupported arm joint {joint.attrib['type']}")
        require(child not in visited, "arm cycle"); visited.add(child); current = child
    return transform


def quaternion_error(a: list[float], b: list[float]) -> float:
    return 2.0 * math.acos(min(1.0, abs(sum(x*y for x, y in zip(a, b)))))


def contact_rows(path: Path, required_names: list[str]) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    starts = [match.start() for match in re.finditer(r"(?m)^header \{", text)] + [len(text)]
    rows = []
    for begin, end in zip(starts, starts[1:]):
        block = text[begin:end]
        if not all(name in block for name in required_names): continue
        stamp = section(block, "stamp"); timestamp_ns = int(scalar(stamp,"sec"))*1_000_000_000+int(scalar(stamp,"nsec"))
        depths = [float(value) for value in re.findall(r"(?m)^\s*depth:\s*([-+0-9.eE]+)", block)]
        normals = []
        for match in re.finditer(r"(?m)^\s*normal \{", block):
            normal = section(block[match.start():], "normal"); normals.append([scalar(normal, axis) for axis in "xyz"])
        body1 = []; body2 = []
        for label, destination in (("body_1_wrench", body1), ("body_2_wrench", body2)):
            for match in re.finditer(rf"(?m)^\s*{label} \{{", block):
                wrench = section(block[match.start():], label); force = section(wrench, "force")
                destination.append([scalar(force, axis) for axis in "xyz"])
        require(depths and normals and len(body1) == len(body2) > 0, "incomplete contact mechanics")
        rows.append({"timestamp_ns":timestamp_ns, "depths":depths, "normals":normals,
                     "force1":[sum(force[i] for force in body1) for i in range(3)],
                     "force2":[sum(force[i] for force in body2) for i in range(3)]})
    require(len(rows) >= 100, "insufficient object-contact samples")
    return rows


def interpolate(samples: list[tuple[float, float]], time_s: float) -> float:
    index = bisect.bisect_left(samples, (time_s, -math.inf))
    if index == 0: return samples[0][1]
    if index == len(samples): return samples[-1][1]
    t0, x0 = samples[index-1]; t1, x1 = samples[index]
    return x0 + (x1-x0)*(time_s-t0)/(t1-t0)


def integrate_force(rows: list[dict[str, Any]], stride: int, positions: list[tuple[float,float]]) -> tuple[float,float]:
    selected = rows[::stride]; impulse = 0.0; work = 0.0
    for before, after in zip(selected, selected[1:]):
        t0=before["timestamp_ns"]/1e9; t1=after["timestamp_ns"]/1e9
        average_force=(before["force1"][0]+after["force1"][0])/2.0
        impulse += average_force*(t1-t0)
        work += average_force*(interpolate(positions,t1)-interpolate(positions,t0))
    return impulse, work


def obb_support(orientation: list[float], half_extents: list[float], normal: list[float]) -> float:
    axes = [quat_rotate(orientation, axis) for axis in ([1.0,0.0,0.0],[0.0,1.0,0.0],[0.0,0.0,1.0])]
    return sum(half*abs(sum(a*b for a,b in zip(axis,normal))) for half,axis in zip(half_extents,axes))


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--raw",type=Path,default=ROOT/"data"/"round-630-gazebo-independent-physical-audit-raw")
    parser.add_argument("--contract",type=Path,default=ROOT/"specs"/"round630_gate6_independent_physical_audit_contract.json")
    parser.add_argument("--image",default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(); contract=json.loads(args.contract.read_text(encoding="utf-8"))

    arm_trace=pose_messages(args.raw/"arm6_gripper_pose_trace.pbtxt")
    arm_adapter=read_jsonl(args.raw/"arm6_gripper_adapter.jsonl")
    arm_states=[item for item in arm_adapter if item["event"]=="gazebo_state_to_generated"]
    reach_contract=json.loads((ROOT/"specs/round630_gate5_reach_push_task_contract.json").read_text(encoding="utf-8"))
    targets=reach_contract["arm6_gripper"]["command_joint_position_rad"]
    settled=[item for item in arm_states if max(abs(a-b) for a,b in zip(item["values"],targets)) <= reach_contract["arm6_gripper"]["maximum_joint_error_rad"]]
    pose_candidates=[message for message in arm_trace if "arm6_gripper" in message["poses"] and "gripper_frame" in message["poses"]]
    _,state,candidate=min(((abs(item["simulator_time_ns"]-message["timestamp_ns"]),item,message)
                           for item in settled for message in pose_candidates), key=lambda joined: joined[0])
    require(abs(state["simulator_time_ns"]-candidate["timestamp_ns"]) <= 20_000_000,"arm state/pose not time aligned")
    coordinates=dict(zip(state["raw_names"],state["raw_positions"])); require(len(coordinates)>=contract["arm6_gripper"]["required_joint_coordinates"],"arm coordinates")
    local_oracle=arm_fk_from_sdf(ROOT/"integrations/round630_gazebo/models/arm6_gripper/model.sdf",coordinates)
    model_pose=candidate["poses"]["arm6_gripper"]; gripper_pose=candidate["poses"]["gripper_frame"]
    raw_world=compose(model_pose,gripper_pose); oracle_world=compose(model_pose,local_oracle)
    fk_position_error=math.dist(raw_world["position"],oracle_world["position"])
    fk_orientation_error=quaternion_error(raw_world["orientation"],oracle_world["orientation"])
    require(fk_position_error<=contract["arm6_gripper"]["maximum_fk_position_discrepancy_m"],"FK position discrepancy")
    require(fk_orientation_error<=contract["arm6_gripper"]["maximum_fk_orientation_discrepancy_rad"],"FK orientation discrepancy")

    mobile_trace=pose_messages(args.raw/"mobile_manipulator_pose_trace.pbtxt")
    trajectory=[(message["timestamp_ns"]/1e9,message["poses"]["push_object"]["position"][0]) for message in mobile_trace if "push_object" in message["poses"]]
    require(len(trajectory)>=100,"object trajectory incomplete")
    velocities=[((trajectory[i-1][0]+trajectory[i+1][0])/2.0,(trajectory[i+1][1]-trajectory[i-1][1])/(trajectory[i+1][0]-trajectory[i-1][0])) for i in range(1,len(trajectory)-1)]
    mobile=contract["mobile_manipulator"]
    displacement=trajectory[-1][1]-trajectory[0][1]; require(displacement>=mobile["minimum_object_displacement_x_m"],"object displacement")
    terminal_speed=max(abs(value) for _,value in velocities[-10:]); require(terminal_speed<=mobile["maximum_terminal_object_speed_m_s"],"object did not settle")
    rows=contact_rows(args.raw/"mobile_manipulator_contacts.pbtxt",["mobile_manipulator::mobile_base::base_collision","push_object::body::collision"])
    action_reaction=max(math.sqrt(sum((a+b)**2 for a,b in zip(row["force1"],row["force2"]))) for row in rows)
    max_depth=max(max(row["depths"]) for row in rows); min_alignment=min(normal[0]/math.sqrt(sum(v*v for v in normal)) for row in rows for normal in row["normals"])
    require(action_reaction<=mobile["maximum_action_reaction_force_residual_n"],"action-reaction residual")
    require(max_depth<=mobile["maximum_contact_depth_m"],"penetration bound")
    require(min_alignment>=mobile["minimum_contact_normal_alignment_x"],"contact normal alignment")
    pose_times=[message["timestamp_ns"] for message in mobile_trace]; reconstructed_gaps=[]; maximum_pose_offset=0
    for row in rows:
        insertion=bisect.bisect_left(pose_times,row["timestamp_ns"])
        candidates=range(max(0,insertion-1),min(len(mobile_trace),insertion+1))
        nearest=min(candidates,key=lambda index:abs(pose_times[index]-row["timestamp_ns"])); message=mobile_trace[nearest]
        maximum_pose_offset=max(maximum_pose_offset,abs(pose_times[nearest]-row["timestamp_ns"]))
        base=compose(message["poses"]["mobile_manipulator"],message["poses"]["mobile_base"]); obj=message["poses"]["push_object"]
        normal=row["normals"][0]; norm=math.sqrt(sum(value*value for value in normal)); normal=[value/norm for value in normal]
        center_gap=sum(normal[i]*(obj["position"][i]-base["position"][i]) for i in range(3))
        gap=center_gap-obb_support(base["orientation"],[value/2 for value in mobile["base_collision_size_m"]],normal)-obb_support(obj["orientation"],[value/2 for value in mobile["object_collision_size_m"]],normal)
        reconstructed_gaps.append(gap)
    reconstructed_penetration=max(0.0,-min(reconstructed_gaps))
    require(reconstructed_penetration<=mobile["maximum_contact_depth_m"],"oriented collision nonpenetration bound")
    levels={stride:integrate_force(rows,stride,trajectory) for stride in (4,2,1)}
    fine_impulse,fine_work=levels[1]
    require(fine_impulse>0 and fine_work>0,"contact impulse/work sign")
    require(abs(levels[2][0]-fine_impulse)<abs(levels[4][0]-fine_impulse),"impulse refinement trend")
    require(abs(levels[2][1]-fine_work)<abs(levels[4][1]-fine_work),"work refinement trend")
    contact_dx=interpolate(trajectory,rows[-1]["timestamp_ns"]/1e9)-interpolate(trajectory,rows[0]["timestamp_ns"]/1e9)
    friction_work=mobile["object_ground_friction_mu"]*mobile["object_mass_kg"]*mobile["gravity_m_s2"]*contact_dx
    endpoint_residual=abs(fine_work-friction_work)
    require(endpoint_residual<=mobile["maximum_endpoint_work_balance_residual_j"],"work-energy balance")
    first_contact=rows[0]["timestamp_ns"]/1e9
    steady_time,steady_velocity=next((time,value) for time,value in velocities if time>=first_contact and value>=0.17)
    prefix=[row for row in rows if row["timestamp_ns"]/1e9<=steady_time]
    prefix_impulse=integrate_force(prefix,1,trajectory)[0]
    friction_impulse=mobile["object_ground_friction_mu"]*mobile["object_mass_kg"]*mobile["gravity_m_s2"]*(steady_time-first_contact)
    momentum_residual=abs(prefix_impulse-friction_impulse-mobile["object_mass_kg"]*steady_velocity)
    require(momentum_residual<=mobile["maximum_prefix_momentum_residual_n_s"],"momentum balance")

    world_path=ROOT/"integrations/round630_gazebo/worlds/mobile_push.sdf"; model_path=ROOT/"integrations/round630_gazebo/models/mobile_manipulator/model.sdf"
    world_root=ET.parse(world_path).getroot().find("world"); require(world_root is not None,"mobile world absent")
    object_model=world_root.find("model[@name='push_object']"); require(object_model is not None,"push object absent")
    mobile_model=ET.parse(model_path).getroot().find("model"); require(mobile_model is not None,"mobile model absent")
    require(abs(float(object_model.findtext("link/inertial/mass") or "nan")-mobile["object_mass_kg"])<=1e-12,"object mass oracle/source mismatch")
    require(abs(float(object_model.findtext("link/collision/surface/friction/ode/mu") or "nan")-mobile["object_ground_friction_mu"])<=1e-12,"object friction oracle/source mismatch")
    require([float(value) for value in (object_model.findtext("link/collision/geometry/box/size") or "").split()]==mobile["object_collision_size_m"],"object geometry oracle/source mismatch")
    require([float(value) for value in (mobile_model.findtext("link[@name='mobile_base']/collision[@name='base_collision']/geometry/box/size") or "").split()]==mobile["base_collision_size_m"],"base geometry oracle/source mismatch")
    gravity=[float(value) for value in (world_root.findtext("gravity") or "").split()]; require(gravity==[0.0,0.0,-mobile["gravity_m_s2"]],"gravity oracle/source mismatch")
    for path in (world_path,model_path):
        text=path.read_text(encoding="utf-8"); require("set_pose" not in text and "state_playback" not in text,"physics bypass")
    image=json.loads(subprocess.run(["docker","image","inspect",args.image],check=True,capture_output=True,text=True).stdout)[0]
    raw_files=sorted(path for path in args.raw.iterdir() if path.is_file())
    result={"schema":"worldmodel.round630.gazebo-independent-physical-audit-evidence.v1","status":"pass","seal_gate":6,"seal_gate_closed":True,"image_id":image["Id"],
      "arm6_gripper":{"pose_samples":len(arm_trace),"state_pose_time_offset_ns":abs(state["simulator_time_ns"]-candidate["timestamp_ns"]),"fk_position_discrepancy_m":fk_position_error,"fk_orientation_discrepancy_rad":fk_orientation_error,"oracle_world_position_m":oracle_world["position"],"raw_world_position_m":raw_world["position"]},
      "mobile_manipulator":{"pose_samples":len(trajectory),"contact_samples":len(rows),"object_displacement_x_m":displacement,"terminal_object_speed_m_s":terminal_speed,"maximum_action_reaction_force_residual_n":action_reaction,"maximum_contact_depth_m":max_depth,"reconstructed_oriented_box_penetration_m":reconstructed_penetration,"maximum_contact_to_pose_time_offset_ns":maximum_pose_offset,"minimum_contact_normal_alignment_x":min_alignment,"fine_contact_impulse_x_n_s":fine_impulse,"fine_contact_work_x_j":fine_work,"coulomb_friction_work_j":friction_work,"endpoint_work_balance_residual_j":endpoint_residual,"prefix_momentum_residual_n_s":momentum_residual},
      "refinement":{"stride_4":{"impulse_n_s":levels[4][0],"work_j":levels[4][1]},"stride_2":{"impulse_n_s":levels[2][0],"work_j":levels[2][1]},"stride_1":{"impulse_n_s":fine_impulse,"work_j":fine_work},"impulse_converges_toward_fine":True,"work_converges_toward_fine":True},
      "repository_owned_integrators":0,"direct_state_mutations":0,"physical_execution_authorized":False,"raw_files":len(raw_files),"raw_evidence_sha256":hashlib.sha256(b"".join(path.name.encode()+b"\0"+path.read_bytes() for path in raw_files)).hexdigest()}
    result["evidence_identity"]=hashlib.sha256(canonical(result)).hexdigest(); rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output: args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else: print(rendered,end="")
    return 0


if __name__=="__main__": raise SystemExit(main())
