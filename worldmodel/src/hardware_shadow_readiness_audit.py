"""Content-addressed Round 670 audit of the real/HIL shadow frontier."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical

class HardwareShadowReadinessAuditError(ValueError): pass

def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def execute(root:Path,policy_path:Path,output_path:Path)->dict[str,Any]:
    policy=json.loads(policy_path.read_text())
    seal_path=root/"data/round-669-completion-seal-evidence.json";seal=json.loads(seal_path.read_text())
    body=dict(seal);identity=body.pop("evidence_identity",None)
    if identity!=policy["predecessor_seal_identity"] or identity!=hashlib.sha256(canonical(body)).hexdigest() or seal["status"]!="pass":raise HardwareShadowReadinessAuditError("Round 669 seal differs")
    paths={
      "accepted_decision_evaluation":"data/round-669-protected-decision-evaluation.json",
      "real_xarm_seal":"data/round-663-packaging-regression-seal-evidence.json",
      "real_franka_progress":"docs/rounds/661_real_franka_cross_embodiment_dynamics_plan.md",
      "independent_safety_gateway":"runtime/round624_independent_safety_gateway.py",
      "runtime_frame_schema":"schemas/round624_runtime_frame.schema.json",
      "external_evidence_policy":"specs/round636_external_training_hardware_evidence_qualification.json",
    }
    artifacts={name:{"path":relative,"bytes":(root/relative).stat().st_size,"sha256":_sha(root/relative)} for name,relative in paths.items()}
    inventory={
      "accepted_learned_decision":{"available":True,"scope":"pinned simulated Panda push","dispatch_authority":False},
      "real_robot_offline_traces":{"available":True,"sources":["semantically qualified xArm absolute-pose trajectories","semantically qualified but controller-scale-limited Franka trajectories"],"live_telemetry":False},
      "independent_runtime_safety_gateway":{"available":True,"scope":"software process and virtual plant","safety_certified":False},
      "external_hardware_evidence_qualification_boundary":{"available":True,"qualified_submission_present":False},
      "live_or_hardware_in_the_loop_telemetry":{"available":False,"named_robot":None,"controller_clock_bound":False,"stream_receipt_present":False},
      "actuator_dispatch_authority":{"available":False,"physical_execution_authorized":False},
    }
    result={"schema":"worldmodel.round670.hardware-shadow-readiness-audit.v1","round":670,"gate":1,"status":"audited_fail_closed_at_external_evidence_boundary","predecessor_seal_identity":identity,"policy_sha256":_sha(policy_path),"artifacts":artifacts,"inventory":inventory,"repository_component_available":True,"shadow_interface_implementation_ready":True,"protected_real_or_hil_evaluation_ready":False,"protected_evaluation_blockers":["no named live or HIL telemetry stream","no controller clock/sequence receipt","no task-compatible protected outcomes","no qualified external evidence submission"],"training_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["hardware_shadow_readiness_audit_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result

__all__=["HardwareShadowReadinessAuditError","execute"]
