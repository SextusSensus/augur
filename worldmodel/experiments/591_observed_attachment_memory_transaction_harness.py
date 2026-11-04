"""Round 591 observed attachment memory transaction gauntlet."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.force_aware_attachment_gate import propose_force_aware_attachment, reconcile_attachment_observation
from src.observed_attachment_memory import ObservedAttachmentMemory


def hid(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def inputs(*, friction: float = 0.8):
    robot, obj = "robot-alpha", "object-cup"
    observation = {"schema_version":"worldmodel-observed-grasp-state/1.0","observation_id":hid("obs-10"),"tick":10,"robot_id":robot,"object_id":obj,"relation":"source_support","relative_distance_m":0.02,"grasp_distance_m":0.04}
    action = {"schema_version":"worldmodel-close-action/1.0","action_id":hid("close-10"),"tick":10,"robot_id":robot,"object_id":obj,"command":"close","maximum_normal_force_per_contact_n":25.0}
    points = [[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]]
    normals = [[-x/(3**0.5) for x in p] for p in points]
    tangents = []
    for n in normals:
        ref = [0,0,1] if abs(n[2]) < .9 else [0,1,0]
        cross = [n[1]*ref[2]-n[2]*ref[1], n[2]*ref[0]-n[0]*ref[2], n[0]*ref[1]-n[1]*ref[0]]
        length = sum(x*x for x in cross) ** .5
        tangents.append([x/length for x in cross])
    evidence = {"schema_version":"worldmodel-grasp-contact-evidence/1.0","evidence_id":hid("contacts-10"),"observed_tick":10,"robot_id":robot,"object_id":obj,"object_com_world":[0,0,0],"contact_points_world":points,"inward_normals_world":normals,"tangent_directions_world":tangents,"friction_coefficients":[friction]*4,"normal_force_caps_n":[20.0]*4,"characteristic_length_m":3**0.5,"external_wrenches_world":[[0,0,-9.81,0,0,0]],"cone_sides":8}
    return observation, action, evidence


def seed():
    return {"schema_version":"worldmodel-observed-relation-memory-seed/1.0","observation_id":hid("seed-9"),"tick":9,"robot_id":"robot-alpha","object_id":"object-cup","relation":"source_support"}


def next_obs(relation: str, label: str = "obs-11"):
    return {"schema_version":"worldmodel-observed-grasp-relation/1.0","observation_id":hid(label),"tick":11,"robot_id":"robot-alpha","object_id":"object-cup","relation":relation,"causal_action_id":hid("close-10")}


def derived(*, friction=.8, relation="attachment", label="obs-11"):
    proposal = propose_force_aware_attachment(*inputs(friction=friction))
    observation = next_obs(relation, label)
    reconciliation = reconcile_attachment_observation(proposal, observation)
    return proposal, observation, reconciliation


def refused_without_mutation(memory, call):
    before = memory.snapshot()
    try:
        call()
    except ContractValidationError:
        return memory.snapshot() == before
    return False


def main() -> int:
    proposal, observed, reconciliation = derived()
    memory = ObservedAttachmentMemory(seed())
    receipt = memory.apply_reconciliation(proposal=proposal,next_observation=observed,reconciliation=reconciliation,base_revision=0)
    accepted = receipt["memory_committed"] and memory.state["relation"] == "attachment" and memory.revision == 1 and memory.verify()
    alias = receipt["state"]; alias["relation"] = "source_support"
    no_alias = memory.state["relation"] == "attachment"

    retry_proposal, retry_observation, retry_reconciliation = derived(relation="source_support", label="missed-11")
    retry_memory = ObservedAttachmentMemory(seed())
    retry_receipt = retry_memory.apply_reconciliation(proposal=retry_proposal,next_observation=retry_observation,reconciliation=retry_reconciliation,base_revision=0)
    retry = retry_receipt["memory_committed"] and retry_memory.state["relation"] == "source_support" and retry_memory.state["retry_close"] is True

    rejected_proposal, rejected_observation, rejected_reconciliation = derived(friction=0.0, relation="source_support", label="rejected-11")
    rejected_memory = ObservedAttachmentMemory(seed())
    rejected_memory.apply_reconciliation(proposal=rejected_proposal,next_observation=rejected_observation,reconciliation=rejected_reconciliation,base_revision=0)
    rejected_support = rejected_memory.state["relation"] == "source_support" and rejected_memory.state["retry_close"] is False

    quarantine_proposal, quarantine_observation, quarantine_reconciliation = derived(friction=0.0, relation="attachment", label="forged-11")
    quarantine_memory = ObservedAttachmentMemory(seed()); before = quarantine_memory.snapshot()
    quarantine_receipt = quarantine_memory.apply_reconciliation(proposal=quarantine_proposal,next_observation=quarantine_observation,reconciliation=quarantine_reconciliation,base_revision=0)
    quarantine = quarantine_receipt["status"] == "quarantined_without_memory_mutation" and quarantine_memory.snapshot() == before

    controls = {}
    controls["stale_revision"] = refused_without_mutation(retry_memory, lambda: retry_memory.apply_reconciliation(proposal=retry_proposal,next_observation=retry_observation,reconciliation=retry_reconciliation,base_revision=0))
    controls["duplicate_reconciliation"] = refused_without_mutation(memory, lambda: memory.apply_reconciliation(proposal=proposal,next_observation=observed,reconciliation=reconciliation,base_revision=1))
    tampered = dict(reconciliation); tampered["accepted_relation"] = "source_support"
    fresh_memory = ObservedAttachmentMemory(seed())
    controls["reconciliation_tamper"] = refused_without_mutation(fresh_memory, lambda: fresh_memory.apply_reconciliation(proposal=proposal,next_observation=observed,reconciliation=tampered,base_revision=0))
    bad_proposal = deepcopy(proposal); bad_proposal["robot_id"] = "other"
    controls["proposal_tamper"] = refused_without_mutation(fresh_memory, lambda: fresh_memory.apply_reconciliation(proposal=bad_proposal,next_observation=observed,reconciliation=reconciliation,base_revision=0))
    bad_observation = dict(observed); bad_observation["tick"] = 10
    controls["observation_tick_tamper"] = refused_without_mutation(fresh_memory, lambda: fresh_memory.apply_reconciliation(proposal=proposal,next_observation=bad_observation,reconciliation=reconciliation,base_revision=0))
    wrong_seed = seed(); wrong_seed["object_id"] = "other-object"; wrong_memory = ObservedAttachmentMemory(wrong_seed)
    controls["memory_entity_mismatch"] = refused_without_mutation(wrong_memory, lambda: wrong_memory.apply_reconciliation(proposal=proposal,next_observation=observed,reconciliation=reconciliation,base_revision=0))

    repeat = ObservedAttachmentMemory(seed()); repeat_receipt = repeat.apply_reconciliation(proposal=proposal,next_observation=observed,reconciliation=reconciliation,base_revision=0)
    deterministic = repeat.snapshot() == memory.snapshot() and repeat_receipt["receipt_id"] == receipt["receipt_id"]
    corrupted = ObservedAttachmentMemory(seed()); corrupted.apply_reconciliation(proposal=proposal,next_observation=observed,reconciliation=reconciliation,base_revision=0); corrupted.events[0]["changes"]["relation"] = "source_support"
    hash_tamper_detected = not corrupted.verify()
    no_authority = all(x is False for x in (receipt["prediction_committed"],receipt["authority"]["hardware_approved"],receipt["authority"]["execution_authorized"]))
    passed = all([accepted,no_alias,retry,rejected_support,quarantine,deterministic,hash_tamper_detected,no_authority,*controls.values()])
    result = {"round":591,"passed":passed,"transaction_receipt_id":receipt["receipt_id"],"event_hash":receipt["event_hash"][:16],"accepted_attachment_committed":accepted,"missed_close_retry_committed":retry,"rejected_close_support_committed":rejected_support,"unjustified_attachment_quarantined_atomically":quarantine,"deterministic":deterministic,"output_not_aliased":no_alias,"hash_tamper_detected":hash_tamper_detected,"controls":controls,"prediction_committed":False,"execution_authorized":False}
    print(json.dumps(result,sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
