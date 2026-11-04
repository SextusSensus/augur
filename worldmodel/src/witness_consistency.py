"""Cross-client prefix consistency and witness-equivocation audit."""
from __future__ import annotations

import hashlib
from typing import Mapping, Sequence

from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .trust_journal import recover_witnessed_state


def audit_witness_consistency(observations: Sequence[Mapping], journal_id: str, pinned_genesis_state_hash: str, witness_registry: Mapping, minimum_witnesses: int = 2) -> dict:
    fields = {"client_id", "entries", "checkpoint", "signatures"}
    if not isinstance(observations, Sequence) or isinstance(observations, (str, bytes)) or len(observations) < 2:
        raise ContractValidationError("at least two client observations are required")
    verified = []
    client_ids = set()
    for observation in observations:
        if not isinstance(observation, Mapping) or set(observation) != fields or not isinstance(observation.get("client_id"), str) or not observation["client_id"] or observation["client_id"] in client_ids:
            raise ContractValidationError("client observation identity or fields differ")
        client_ids.add(observation["client_id"])
        recovered = recover_witnessed_state(observation["entries"], journal_id, pinned_genesis_state_hash, observation["checkpoint"], observation["signatures"], witness_registry, minimum_witnesses)
        verified.append({"client_id": observation["client_id"], "epoch": recovered["epoch"], "head_entry_hash": recovered["head_entry_hash"], "entry_hashes": [entry["entry_hash"] for entry in observation["entries"]], "signers": sorted(observation["signatures"]), "state": recovered["state"]})
    verified.sort(key=lambda item: item["client_id"])
    conflicts = []
    equivocation = set()
    for left_index, left in enumerate(verified):
        for right in verified[left_index + 1:]:
            length = min(len(left["entry_hashes"]), len(right["entry_hashes"]))
            if left["entry_hashes"][:length] != right["entry_hashes"][:length]:
                shared = sorted(set(left["signers"]) & set(right["signers"]))
                equivocation.update(shared)
                conflicts.append({"left_client": left["client_id"], "right_client": right["client_id"], "left_epoch": left["epoch"], "right_epoch": right["epoch"], "shared_signers": shared})
    if conflicts:
        result = {"schema_version": "worldmodel-cross-client-witness-consistency/1.0", "status": "consistency_suspended", "observations_verified": len(verified), "selected_epoch": None, "selected_head_entry_hash": None, "conflicts": conflicts, "equivocating_witnesses": sorted(equivocation), "state": None, "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False}}
    else:
        latest = max(verified, key=lambda item: (item["epoch"], item["head_entry_hash"]))
        same_epoch_heads = {item["head_entry_hash"] for item in verified if item["epoch"] == latest["epoch"]}
        if len(same_epoch_heads) != 1:
            raise ContractValidationError("compatible histories have ambiguous latest head")
        result = {"schema_version": "worldmodel-cross-client-witness-consistency/1.0", "status": "consistent_latest_head", "observations_verified": len(verified), "selected_epoch": latest["epoch"], "selected_head_entry_hash": latest["head_entry_hash"], "conflicts": [], "equivocating_witnesses": [], "state": latest["state"], "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False}}
    result["audit_id"] = hashlib.sha256(canonical(result)).hexdigest()[:16]
    return result


__all__ = ["audit_witness_consistency"]
