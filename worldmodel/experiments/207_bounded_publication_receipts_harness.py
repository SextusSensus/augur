"""Round 207 bounded publication-receipt Gauntlet."""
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
from src.publication_receipts import receipt_hash, verify_publication_receipt, verify_successor_publication
from src.sealed_evaluation import canonical
from src.witness_consistency import audit_witness_consistency


def private(label): return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
def public(key): return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
def reject(call):
    try: call(); return False
    except (ContractValidationError, ValueError, TypeError, KeyError): return True


def make_receipt(publisher_id, journal_id, entries, previous_hash, published_at, valid_until):
    head = entries[-1]
    return {"schema_version": "worldmodel-publication-receipt/1.0", "publisher_id": publisher_id, "journal_id": journal_id, "tree_size": len(entries), "epoch": head["epoch"], "head_entry_hash": head["entry_hash"], "snapshot_hash": hashlib.sha256(canonical(entries)).hexdigest(), "previous_receipt_hash": previous_hash, "published_at": published_at, "valid_until": valid_until}


def main():
    observations = json.loads((ROOT / "data" / "round-206-client-observations.json").read_text())
    stored = json.loads((ROOT / "data" / "round-205-trust-journal.json").read_text())
    journal_id, genesis_pin = stored["journal_id"], stored["pinned_genesis_state_hash"]
    old_observation, new_observation = observations["consistent"]
    old_entries, new_entries = old_observation["entries"], new_observation["entries"]
    publisher = private("r207-publication-service")
    publisher_id, publisher_public = "fixture-publication-service-207", public(publisher)
    request2, published2, received2, delay = 1786496200, 1786496250, 1786496280, 120
    receipt2 = make_receipt(publisher_id, journal_id, old_entries, None, published2, 1786500000)
    signature2 = publisher.sign(canonical(receipt2)).hex()
    verified2 = verify_publication_receipt(old_entries, receipt2, signature2, publisher_public, journal_id, genesis_pin, request2, received2, delay, old_entries[-1]["entry_hash"], 1)
    request3, published3, received3 = 1786500000, 1786500040, 1786500070
    receipt3 = make_receipt(publisher_id, journal_id, new_entries, receipt_hash(receipt2), published3, 1786503600)
    signature3 = publisher.sign(canonical(receipt3)).hex()
    verified3 = verify_publication_receipt(new_entries, receipt3, signature3, publisher_public, journal_id, genesis_pin, request3, received3, delay, new_entries[-1]["entry_hash"], 2)
    consistency = verify_successor_publication(verified2, verified3, receipt3)
    witness_data = json.loads((ROOT / "data" / "round-205-witness-checkpoint.json").read_text())
    cross_client = audit_witness_consistency(observations["consistent"], journal_id, genesis_pin, witness_data["witness_registry"])
    gates = []
    gates.append(("on_time_requested_entries_included", verified2["requested_entry_included"] and verified3["requested_entry_included"]))
    gates.append(("signed_single_entry_successor_is_consistent", consistency["status"] == "verified_single_entry_extension" and consistency["from_tree_size"] == 2 and consistency["to_tree_size"] == 3))
    gates.append(("publication_composes_with_cross_client_latest_head", verified3["head_entry_hash"] == cross_client["selected_head_entry_hash"] and cross_client["selected_epoch"] == 3))
    gates.append(("late_and_pre_request_delivery_refused", reject(lambda: verify_publication_receipt(old_entries, receipt2, signature2, publisher_public, journal_id, genesis_pin, request2, request2 + delay + 1, delay, old_entries[-1]["entry_hash"], 1)) and reject(lambda: verify_publication_receipt(old_entries, receipt2, signature2, publisher_public, journal_id, genesis_pin, published2 + 1, received2, delay, old_entries[-1]["entry_hash"], 1))))
    expired = copy.deepcopy(receipt2); expired["valid_until"] = received2
    expired_signature = publisher.sign(canonical(expired)).hex()
    gates.append(("expired_publication_refused", reject(lambda: verify_publication_receipt(old_entries, expired, expired_signature, publisher_public, journal_id, genesis_pin, request2, received2, delay, old_entries[-1]["entry_hash"], 1))))
    gates.append(("omitted_or_misindexed_request_refused", reject(lambda: verify_publication_receipt(old_entries, receipt2, signature2, publisher_public, journal_id, genesis_pin, request2, received2, delay, new_entries[-1]["entry_hash"], 1)) and reject(lambda: verify_publication_receipt(old_entries, receipt2, signature2, publisher_public, journal_id, genesis_pin, request2, received2, delay, old_entries[-1]["entry_hash"], 0))))
    gates.append(("truncated_snapshot_against_receipt_refused", reject(lambda: verify_publication_receipt(old_entries, receipt3, signature3, publisher_public, journal_id, genesis_pin, request3, received3, delay, old_entries[-1]["entry_hash"], 1))))
    fork_entries = observations["conflicting"][1]["entries"]
    fork_receipt = make_receipt(publisher_id, journal_id, fork_entries, receipt_hash(receipt2), published3, 1786503600)
    fork_signature = publisher.sign(canonical(fork_receipt)).hex()
    fork_verified = verify_publication_receipt(fork_entries, fork_receipt, fork_signature, publisher_public, journal_id, genesis_pin, request3, received3, delay, fork_entries[-1]["entry_hash"], 1)
    gates.append(("forked_or_skipped_successor_refused", reject(lambda: verify_successor_publication(verified2, fork_verified, fork_receipt)) and reject(lambda: verify_successor_publication(verified2, {**verified3, "tree_size": 4}, receipt3))))
    wrong_link = copy.deepcopy(receipt3); wrong_link["previous_receipt_hash"] = "0" * 64
    wrong_link_signature = publisher.sign(canonical(wrong_link)).hex()
    wrong_link_verified = verify_publication_receipt(new_entries, wrong_link, wrong_link_signature, publisher_public, journal_id, genesis_pin, request3, received3, delay, new_entries[-1]["entry_hash"], 2)
    gates.append(("wrong_predecessor_receipt_refused", reject(lambda: verify_successor_publication(verified2, wrong_link_verified, wrong_link))))
    forged_signature = private("r207-intruder").sign(canonical(receipt3)).hex()
    tampered = copy.deepcopy(receipt3); tampered["epoch"] = 99
    gates.append(("forged_and_tampered_receipts_refused", reject(lambda: verify_publication_receipt(new_entries, receipt3, forged_signature, publisher_public, journal_id, genesis_pin, request3, received3, delay, new_entries[-1]["entry_hash"], 2)) and reject(lambda: verify_publication_receipt(new_entries, tampered, signature3, publisher_public, journal_id, genesis_pin, request3, received3, delay, new_entries[-1]["entry_hash"], 2))))
    gates.append(("publication_and_consistency_are_nongranting", not verified3["authority"]["runtime_active"] and not consistency["authority"]["hardware_approved"] and not cross_client["authority"]["command_executed"]))
    evidence = {"round": 207, "title": "Bounded publication and consistency receipts", "result": "PASS" if all(v for _, v in gates) else "FAIL", "gates": [{"name": n, "pass": v} for n, v in gates], "summary": {"gates_passed": sum(v for _, v in gates), "gates_total": len(gates), "maximum_delay_seconds": delay, "observed_delays_seconds": [received2 - request2, received3 - request3], "from_tree_size": 2, "to_tree_size": 3, "selected_epoch": cross_client["selected_epoch"], "runtime_active": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Signed request-bounded full-snapshot publication, exact requested-entry inclusion, one-step prefix consistency, and composition with cross-client latest-head selection.", "not_demonstrated": "A running network service, trusted clocks, compact Merkle proofs, real delivery availability, production key custody, physical truth, runtime activation, or deployment authority."}}
    (ROOT / "data" / "round-207-publication-receipts.json").write_bytes(canonical({"publisher_public_key_hex": publisher_public, "old": {"entries": old_entries, "receipt": receipt2, "signature_hex": signature2}, "new": {"entries": new_entries, "receipt": receipt3, "signature_hex": signature3}}))
    (ROOT / "data" / "round-207-publication-consistency.json").write_bytes(canonical(consistency))
    (ROOT / "data" / "round-207-bounded-publication-receipts.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
