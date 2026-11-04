"""Round 205 witnessed append-only trust-journal Gauntlet."""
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
from src.sealed_evaluation import canonical
from src.trust_journal import make_entry, recover_witnessed_state, verify_journal
from src.root_rotation import rotate_root


def private(label): return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
def public(key): return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
def reject(call):
    try: call(); return False
    except (ContractValidationError, ValueError, TypeError, KeyError): return True


def main():
    transition_bundle = json.loads((ROOT / "data" / "round-204-root-transition.json").read_text())
    rotated = json.loads((ROOT / "data" / "round-204-rotated-trust-state.json").read_text())
    journal_id = "fixture-trust-journal-205"
    genesis_state = transition_bundle["current_state"]
    genesis_pin = hashlib.sha256(canonical(genesis_state)).hexdigest()
    genesis = make_entry(journal_id, genesis_state)
    head = make_entry(journal_id, rotated, genesis)
    journal = [genesis, head]
    witnesses = {f"witness-{i}": private(f"r205-witness-{i}") for i in range(3)}
    registry = {name: public(key) for name, key in witnesses.items()}
    checkpoint = {"schema_version": "worldmodel-trust-journal-checkpoint/1.0", "journal_id": journal_id, "epoch": head["epoch"], "head_entry_hash": head["entry_hash"], "head_state_hash": head["state_hash"], "witnessed_at": 1786496400}
    payload = canonical(checkpoint)
    signatures = {name: witnesses[name].sign(payload).hex() for name in ("witness-0", "witness-1")}
    recovered = recover_witnessed_state(journal, journal_id, genesis_pin, checkpoint, signatures, registry)
    next_private = private("r205-next-root")
    next_root = {"schema_version": "worldmodel-ed25519-trust-root/1.0", "root_id": "fixture-root-205-e3", "key_id": "fixture-root-key-205-e3", "public_key_hex": public(next_private)}
    next_transition = {"schema_version": "worldmodel-root-transition/1.0", "previous_epoch": 2, "next_epoch": 3, "previous_state_hash": hashlib.sha256(canonical(recovered["state"])).hexdigest(), "new_root": next_root, "activates_at": 1786500000, "mode": "normal", "compromised_root_id": None}
    next_payload = canonical(next_transition)
    recovered_root_private = private("r204-new-root")
    recovered_controllers = {f"recovery-{i}": private(f"r204-recovery-{i}") for i in range(3)}
    next_signatures = {"old_root_signature_hex": recovered_root_private.sign(next_payload).hex(), "recovery_signatures": {name: recovered_controllers[name].sign(next_payload).hex() for name in ("recovery-0", "recovery-1")}}
    next_state = rotate_root(recovered["state"], next_transition, next_signatures, 1786500000, 2)
    gates = []
    gates.append(("two_entry_hash_chain_and_genesis_pin", verify_journal(journal, journal_id, genesis_pin)["entries_verified"] == 2))
    gates.append(("restart_recovers_exact_latest_state", recovered["epoch"] == 2 and recovered["state"] == rotated and recovered["head_entry_hash"] == head["entry_hash"]))
    gates.append(("recovered_state_composes_with_next_rotation", next_state["epoch"] == 3 and next_state["root"] == next_root))
    gates.append(("truncation_and_stale_checkpoint_refused", reject(lambda: recover_witnessed_state([genesis], journal_id, genesis_pin, checkpoint, signatures, registry))))
    corrupt = copy.deepcopy(journal); corrupt[1]["state"]["epoch"] = 99
    gates.append(("state_corruption_refused", reject(lambda: recover_witnessed_state(corrupt, journal_id, genesis_pin, checkpoint, signatures, registry))))
    bad_link = copy.deepcopy(journal); bad_link[1]["previous_entry_hash"] = "1" * 64
    gates.append(("predecessor_corruption_refused", reject(lambda: verify_journal(bad_link, journal_id, genesis_pin))))
    fork_state = copy.deepcopy(rotated); fork_state["root"]["root_id"] = "forked-root"
    fork = make_entry(journal_id, fork_state, genesis)
    gates.append(("forked_head_refused_by_witness", reject(lambda: recover_witnessed_state([genesis, fork], journal_id, genesis_pin, checkpoint, signatures, registry))))
    extension_state = copy.deepcopy(rotated); extension_state["epoch"] = 3; extension_state["transition_id"] = "fixture-extension"
    extension = make_entry(journal_id, extension_state, head)
    gates.append(("uncheckpointed_extension_refused", reject(lambda: recover_witnessed_state([genesis, head, extension], journal_id, genesis_pin, checkpoint, signatures, registry))))
    one_signature = {"witness-0": signatures["witness-0"]}
    unknown_signatures = {**signatures, "intruder": signatures["witness-0"]}
    gates.append(("one_and_unknown_witness_refused", reject(lambda: recover_witnessed_state(journal, journal_id, genesis_pin, checkpoint, one_signature, registry)) and reject(lambda: recover_witnessed_state(journal, journal_id, genesis_pin, checkpoint, unknown_signatures, registry))))
    forged = dict(signatures); forged["witness-0"] = witnesses["witness-2"].sign(payload).hex()
    gates.append(("forged_witness_refused", reject(lambda: recover_witnessed_state(journal, journal_id, genesis_pin, checkpoint, forged, registry))))
    wrong_pin = hashlib.sha256(b"wrong-genesis").hexdigest()
    gates.append(("wrong_genesis_pin_and_nongranting_recovery", reject(lambda: recover_witnessed_state(journal, journal_id, wrong_pin, checkpoint, signatures, registry)) and not recovered["authority"]["runtime_active"] and not recovered["authority"]["hardware_approved"]))
    evidence = {"round": 205, "title": "Witnessed append-only trust journal", "result": "PASS" if all(v for _, v in gates) else "FAIL", "gates": [{"name": n, "pass": v} for n, v in gates], "summary": {"gates_passed": sum(v for _, v in gates), "gates_total": len(gates), "journal_entries": len(journal), "genesis_epoch": genesis["epoch"], "recovered_epoch": recovered["epoch"], "witnesses_available": 3, "witnesses_required": 2, "witnesses_verified": recovered["witnesses_verified"], "runtime_active": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Pinned genesis, canonical append-only hash chain, exact witnessed-head recovery, and refusal of tested restart rollback, fork, extension, corruption, and signature attacks.", "not_demonstrated": "Physical write-once durability, remote witness availability, production custody, trusted time, physical truth, runtime activation, or deployment authority."}}
    (ROOT / "data" / "round-205-trust-journal.json").write_bytes(canonical({"journal_id": journal_id, "pinned_genesis_state_hash": genesis_pin, "entries": journal}))
    (ROOT / "data" / "round-205-witness-checkpoint.json").write_bytes(canonical({"checkpoint": checkpoint, "signatures": signatures, "witness_registry": registry}))
    (ROOT / "data" / "round-205-recovered-trust-state.json").write_bytes(canonical(recovered))
    (ROOT / "data" / "round-205-witnessed-trust-journal.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
