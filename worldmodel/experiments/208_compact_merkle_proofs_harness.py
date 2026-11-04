"""Round 208 compact Merkle Mountain Range proof Gauntlet."""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.compact_merkle import build_append_proof, build_inclusion_proof, mmr_root, verify_append, verify_inclusion, verify_signed_tree_head
from src.contracts import ContractValidationError
from src.publication_receipts import receipt_hash
from src.sealed_evaluation import canonical


def private(label): return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
def public(key): return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
def reject(call):
    try: call(); return False
    except (ContractValidationError, ValueError, TypeError, KeyError): return True


def main():
    publications = json.loads((ROOT / "data" / "round-207-publication-receipts.json").read_text())
    old_bundle, new_bundle = publications["old"], publications["new"]
    old_hashes = [entry["entry_hash"] for entry in old_bundle["entries"]]
    new_hashes = [entry["entry_hash"] for entry in new_bundle["entries"]]
    old_root, new_root = mmr_root(old_hashes), mmr_root(new_hashes)
    publisher = private("r207-publication-service")
    head2 = {"schema_version": "worldmodel-signed-mmr-head/1.0", "publisher_id": "fixture-publication-service-207", "journal_id": old_bundle["receipt"]["journal_id"], "tree_size": 2, "epoch": old_bundle["entries"][-1]["epoch"], "mmr_root": old_root, "publication_receipt_hash": receipt_hash(old_bundle["receipt"])}
    head3 = {**head2, "tree_size": 3, "epoch": new_bundle["entries"][-1]["epoch"], "mmr_root": new_root, "publication_receipt_hash": receipt_hash(new_bundle["receipt"])}
    signature2, signature3 = publisher.sign(canonical(head2)).hex(), publisher.sign(canonical(head3)).hex()
    verified_head2 = verify_signed_tree_head(head2, signature2, public(publisher), receipt_hash(old_bundle["receipt"]))
    verified_head3 = verify_signed_tree_head(head3, signature3, public(publisher), receipt_hash(new_bundle["receipt"]))
    proofs = [build_inclusion_proof(new_hashes, index) for index in range(len(new_hashes))]
    inclusion_ok = all(verify_inclusion(value, proof, new_root) for value, proof in zip(new_hashes, proofs))
    append_proof = build_append_proof(old_hashes, new_hashes[-1])
    append_ok = verify_append(old_root, new_root, append_proof)
    gates = []
    gates.append(("signed_heads_bind_round207_receipts", verified_head2["publication_receipt_hash"] == receipt_hash(old_bundle["receipt"]) and verified_head3["publication_receipt_hash"] == receipt_hash(new_bundle["receipt"])))
    gates.append(("every_current_entry_has_valid_compact_inclusion", inclusion_ok and all(len(proof["siblings"]) + len(proof["other_peak_roots"]) - 1 <= 2 * math.ceil(math.log2(len(new_hashes))) for proof in proofs)))
    gates.append(("compact_one_entry_consistency_verified", append_ok and append_proof["new_size"] == 3))
    wrong_leaf = hashlib.sha256(b"wrong-leaf").hexdigest()
    gates.append(("wrong_leaf_and_index_refused", reject(lambda: verify_inclusion(wrong_leaf, proofs[0], new_root)) and reject(lambda: verify_inclusion(new_hashes[0], {**proofs[0], "target_index": 1}, new_root))))
    bad_path = copy.deepcopy(proofs[0]); bad_path["siblings"][0]["hash"] = "0" * 64
    bad_side = copy.deepcopy(proofs[0]); bad_side["siblings"][0]["side"] = "left" if bad_side["siblings"][0]["side"] == "right" else "right"
    gates.append(("path_hash_and_side_tampering_refused", reject(lambda: verify_inclusion(new_hashes[0], bad_path, new_root)) and reject(lambda: verify_inclusion(new_hashes[0], bad_side, new_root))))
    gates.append(("wrong_size_and_root_refused", reject(lambda: verify_inclusion(new_hashes[0], {**proofs[0], "tree_size": 4}, new_root)) and reject(lambda: verify_inclusion(new_hashes[0], proofs[0], old_root))))
    bad_frontier = copy.deepcopy(append_proof); bad_frontier["old_peak_roots"][0] = "0" * 64
    bad_append = copy.deepcopy(append_proof); bad_append["appended_entry_hash"] = wrong_leaf
    gates.append(("frontier_and_append_tampering_refused", reject(lambda: verify_append(old_root, new_root, bad_frontier)) and reject(lambda: verify_append(old_root, new_root, bad_append))))
    gates.append(("append_size_and_new_root_refused", reject(lambda: verify_append(old_root, new_root, {**append_proof, "new_size": 4})) and reject(lambda: verify_append(old_root, old_root, append_proof))))
    wrong_binding = {**head3, "publication_receipt_hash": "0" * 64}
    wrong_binding_signature = publisher.sign(canonical(wrong_binding)).hex()
    forged_signature = private("r208-intruder").sign(canonical(head3)).hex()
    gates.append(("receipt_binding_and_signature_forgery_refused", reject(lambda: verify_signed_tree_head(wrong_binding, wrong_binding_signature, public(publisher), receipt_hash(new_bundle["receipt"]))) and reject(lambda: verify_signed_tree_head(head3, forged_signature, public(publisher), receipt_hash(new_bundle["receipt"])))))
    synthetic_1023 = [hashlib.sha256(f"synthetic-{i}".encode()).hexdigest() for i in range(1023)]
    proof_1023 = build_inclusion_proof(synthetic_1023, 777)
    hashes_1023 = len(proof_1023["siblings"]) + len(proof_1023["other_peak_roots"]) - 1
    synthetic_1024 = synthetic_1023 + [hashlib.sha256(b"synthetic-1023").hexdigest()]
    proof_1024 = build_inclusion_proof(synthetic_1024, 777)
    hashes_1024 = len(proof_1024["siblings"]) + len(proof_1024["other_peak_roots"]) - 1
    large_append = build_append_proof(synthetic_1023, synthetic_1024[-1])
    gates.append(("proof_hash_counts_obey_logarithmic_bound", verify_inclusion(synthetic_1023[777], proof_1023, mmr_root(synthetic_1023)) and verify_inclusion(synthetic_1024[777], proof_1024, mmr_root(synthetic_1024)) and verify_append(mmr_root(synthetic_1023), mmr_root(synthetic_1024), large_append) and hashes_1023 <= 2 * math.ceil(math.log2(1023)) and hashes_1024 <= 2 * math.ceil(math.log2(1024)) and len(large_append["old_peak_roots"]) <= math.ceil(math.log2(1023))))
    property_checks = 0
    for size in range(1, 129):
        property_leaves = [hashlib.sha256(f"property-{i}".encode()).hexdigest() for i in range(size + 1)]
        property_root = mmr_root(property_leaves[:size])
        for index in range(size):
            if not verify_inclusion(property_leaves[index], build_inclusion_proof(property_leaves[:size], index), property_root): raise AssertionError("inclusion property failed")
            property_checks += 1
        if not verify_append(property_root, mmr_root(property_leaves), build_append_proof(property_leaves[:size], property_leaves[size])): raise AssertionError("append property failed")
        property_checks += 1
    gates.append(("all_indices_and_appends_hold_for_sizes_1_through_128", property_checks == 8384))
    gates.append(("compact_verification_is_nongranting", not verified_head3["authority"]["runtime_active"] and not verified_head3["authority"]["hardware_approved"]))
    evidence = {"round": 208, "title": "Compact Merkle inclusion and consistency proofs", "result": "PASS" if all(v for _, v in gates) else "FAIL", "gates": [{"name": n, "pass": v} for n, v in gates], "summary": {"gates_passed": sum(v for _, v in gates), "gates_total": len(gates), "current_tree_sizes": [2, 3], "large_tree_sizes": [1023, 1024], "inclusion_hashes_1023": hashes_1023, "inclusion_hashes_1024": hashes_1024, "append_frontier_hashes_1023": len(large_append["old_peak_roots"]), "property_sizes_checked": 128, "property_checks": property_checks, "selected_epoch": verified_head3["epoch"], "runtime_active": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Domain-separated MMR roots, compact entry inclusion, compact one-entry append consistency, signed Round 207 receipt binding, tamper refusal, exhaustive indices and appends through size 128, and logarithmic proof-hash bounds through 1,024 leaves.", "not_demonstrated": "RFC 6962 interoperability, deployed transparency service, general multi-entry consistency proofs, collision resistance beyond SHA-256 assumptions, physical truth, runtime activation, or deployment authority."}}
    (ROOT / "data" / "round-208-signed-mmr-heads.json").write_bytes(canonical({"old": {"head": head2, "signature_hex": signature2}, "new": {"head": head3, "signature_hex": signature3}, "publisher_public_key_hex": public(publisher)}))
    (ROOT / "data" / "round-208-inclusion-proofs.json").write_bytes(canonical({"entry_hashes": new_hashes, "proofs": proofs}))
    (ROOT / "data" / "round-208-append-proof.json").write_bytes(canonical(append_proof))
    (ROOT / "data" / "round-208-compact-merkle-proofs.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
