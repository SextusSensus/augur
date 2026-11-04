"""Round 206 cross-client witness-consistency Gauntlet."""
import copy
import hashlib
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.root_rotation import rotate_root
from src.sealed_evaluation import canonical
from src.trust_journal import make_entry
from src.witness_consistency import audit_witness_consistency


def private(label): return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
def public(key): return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
def reject(call):
    try: call(); return False
    except (ContractValidationError, ValueError, TypeError, KeyError): return True


def signed_checkpoint(journal_id, entries, names, witnesses, witnessed_at):
    head = entries[-1]
    checkpoint = {"schema_version": "worldmodel-trust-journal-checkpoint/1.0", "journal_id": journal_id, "epoch": head["epoch"], "head_entry_hash": head["entry_hash"], "head_state_hash": head["state_hash"], "witnessed_at": witnessed_at}
    payload = canonical(checkpoint)
    return checkpoint, {name: witnesses[name].sign(payload).hex() for name in names}


def main():
    stored = json.loads((ROOT / "data" / "round-205-trust-journal.json").read_text())
    journal_id, genesis_pin, epoch2_entries = stored["journal_id"], stored["pinned_genesis_state_hash"], stored["entries"]
    witnesses = {f"witness-{i}": private(f"r205-witness-{i}") for i in range(3)}
    registry = {name: public(key) for name, key in witnesses.items()}
    checkpoint2, signatures2 = signed_checkpoint(journal_id, epoch2_entries, ("witness-0", "witness-1"), witnesses, 1786496400)
    current = epoch2_entries[-1]["state"]
    next_private = private("r206-root-e3")
    next_root = {"schema_version": "worldmodel-ed25519-trust-root/1.0", "root_id": "fixture-root-206-e3", "key_id": "fixture-root-key-206-e3", "public_key_hex": public(next_private)}
    transition = {"schema_version": "worldmodel-root-transition/1.0", "previous_epoch": 2, "next_epoch": 3, "previous_state_hash": hashlib.sha256(canonical(current)).hexdigest(), "new_root": next_root, "activates_at": 1786500000, "mode": "normal", "compromised_root_id": None}
    transition_payload = canonical(transition)
    root_private = private("r204-new-root")
    controllers = {f"recovery-{i}": private(f"r204-recovery-{i}") for i in range(3)}
    transition_signatures = {"old_root_signature_hex": root_private.sign(transition_payload).hex(), "recovery_signatures": {name: controllers[name].sign(transition_payload).hex() for name in ("recovery-0", "recovery-1")}}
    epoch3_state = rotate_root(current, transition, transition_signatures, 1786500000, 2)
    epoch3_entry = make_entry(journal_id, epoch3_state, epoch2_entries[-1])
    epoch3_entries = epoch2_entries + [epoch3_entry]
    checkpoint3, signatures3 = signed_checkpoint(journal_id, epoch3_entries, ("witness-1", "witness-2"), witnesses, 1786500100)
    stale = {"client_id": "client-a", "entries": epoch2_entries, "checkpoint": checkpoint2, "signatures": signatures2}
    latest = {"client_id": "client-b", "entries": epoch3_entries, "checkpoint": checkpoint3, "signatures": signatures3}
    consistent = audit_witness_consistency([stale, latest], journal_id, genesis_pin, registry)
    equal = audit_witness_consistency([stale, {**copy.deepcopy(stale), "client_id": "client-c"}], journal_id, genesis_pin, registry)

    fork_state = copy.deepcopy(current); fork_state["root"] = {**fork_state["root"], "root_id": "fixture-forked-root-206"}
    fork_entry = make_entry(journal_id, fork_state, epoch2_entries[0])
    fork_entries = [epoch2_entries[0], fork_entry]
    fork_checkpoint, fork_signatures = signed_checkpoint(journal_id, fork_entries, ("witness-1", "witness-2"), witnesses, 1786500200)
    fork_observation = {"client_id": "client-d", "entries": fork_entries, "checkpoint": fork_checkpoint, "signatures": fork_signatures}
    conflict = audit_witness_consistency([stale, fork_observation], journal_id, genesis_pin, registry)
    reversed_conflict = audit_witness_consistency([fork_observation, stale], journal_id, genesis_pin, registry)
    fork3_state = copy.deepcopy(fork_state); fork3_state["epoch"] = 3; fork3_state["root"] = {**fork3_state["root"], "root_id": "fixture-forked-root-206-e3"}; fork3_state["transition_id"] = "fixture-fork-transition-206"
    fork3_entry = make_entry(journal_id, fork3_state, fork_entry)
    fork3_entries = fork_entries + [fork3_entry]
    fork3_checkpoint, fork3_signatures = signed_checkpoint(journal_id, fork3_entries, ("witness-0", "witness-1"), witnesses, 1786500300)
    later_fork = audit_witness_consistency([latest, {"client_id": "client-e", "entries": fork3_entries, "checkpoint": fork3_checkpoint, "signatures": fork3_signatures}], journal_id, genesis_pin, registry)
    gates = []
    gates.append(("equal_heads_are_consistent", equal["status"] == "consistent_latest_head" and equal["selected_epoch"] == 2))
    gates.append(("valid_prefix_advancement_selects_latest", consistent["status"] == "consistent_latest_head" and consistent["selected_epoch"] == 3 and consistent["state"] == epoch3_state))
    gates.append(("stale_prefix_is_not_mislabeled_equivocation", consistent["equivocating_witnesses"] == [] and consistent["conflicts"] == []))
    duplicate = [stale, {**copy.deepcopy(stale), "entries": epoch3_entries, "checkpoint": checkpoint3, "signatures": signatures3}]
    malformed = copy.deepcopy(latest); malformed["signatures"]["witness-1"] = witnesses["witness-0"].sign(canonical(checkpoint3)).hex()
    gates.append(("duplicate_client_and_invalid_local_observation_refused", reject(lambda: audit_witness_consistency(duplicate, journal_id, genesis_pin, registry)) and reject(lambda: audit_witness_consistency([stale, malformed], journal_id, genesis_pin, registry))))
    gates.append(("same_epoch_fork_suspends_consistency", conflict["status"] == "consistency_suspended" and conflict["selected_epoch"] is None and conflict["state"] is None))
    gates.append(("later_epoch_fork_cannot_win_by_length", later_fork["status"] == "consistency_suspended" and later_fork["selected_epoch"] is None))
    gates.append(("quorum_intersection_exposes_equivocating_witness", conflict["equivocating_witnesses"] == ["witness-1"] and conflict["conflicts"][0]["shared_signers"] == ["witness-1"]))
    gates.append(("audit_is_observation_order_invariant", conflict["audit_id"] == reversed_conflict["audit_id"] and conflict == reversed_conflict))
    isolated = [stale]
    gates.append(("isolated_client_cannot_claim_cross_client_consistency", reject(lambda: audit_witness_consistency(isolated, journal_id, genesis_pin, registry))))
    gates.append(("consistent_selection_is_nongranting", not consistent["authority"]["runtime_active"] and not consistent["authority"]["hardware_approved"]))
    gates.append(("conflict_suspension_is_nongranting", not conflict["authority"]["runtime_active"] and not conflict["authority"]["command_executed"]))
    evidence = {"round": 206, "title": "Cross-client witness consistency", "result": "PASS" if all(v for _, v in gates) else "FAIL", "gates": [{"name": n, "pass": v} for n, v in gates], "summary": {"gates_passed": sum(v for _, v in gates), "gates_total": len(gates), "clients_compared": 2, "selected_consistent_epoch": consistent["selected_epoch"], "fork_status": conflict["status"], "equivocating_witnesses": conflict["equivocating_witnesses"], "quorum_size": 2, "witness_population": 3, "runtime_active": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Cross-client prefix consistency, latest compatible head selection, same-epoch fork suspension, quorum-intersection equivocation evidence, and order-invariant audit output.", "not_demonstrated": "Network gossip delivery, detection by an isolated client, Byzantine witness availability, production key independence, physical truth, runtime activation, or deployment authority."}}
    (ROOT / "data" / "round-206-client-observations.json").write_bytes(canonical({"consistent": [stale, latest], "conflicting": [stale, fork_observation]}))
    (ROOT / "data" / "round-206-consistency-report.json").write_bytes(canonical(consistent))
    (ROOT / "data" / "round-206-equivocation-report.json").write_bytes(canonical(conflict))
    (ROOT / "data" / "round-206-cross-client-witness-consistency.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
