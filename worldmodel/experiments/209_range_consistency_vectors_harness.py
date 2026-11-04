"""Round 209 multi-entry MMR consistency and independent-vector Gauntlet."""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.compact_merkle import build_range_append_proof, mmr_root, verify_range_append
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical


def reject(call):
    try: call(); return False
    except (ContractValidationError, ValueError, TypeError, KeyError): return True


def ref_leaf(value): return hashlib.sha256(b"\x00" + bytes.fromhex(value)).digest()
def ref_node(left, right): return hashlib.sha256(b"\x01" + left + right).digest()
def ref_perfect(values):
    if len(values) == 1: return ref_leaf(values[0])
    middle = len(values) // 2
    return ref_node(ref_perfect(values[:middle]), ref_perfect(values[middle:]))
def reference_root(values):
    remaining, offset, peaks = len(values), 0, []
    while remaining:
        size = 1 << (remaining.bit_length() - 1)
        peaks.append(ref_perfect(values[offset:offset + size])); offset += size; remaining -= size
    root = peaks[0]
    for peak in peaks[1:]: root = ref_node(root, peak)
    return root.hex()


def main():
    expected_roots = {1: "6341245e03adc6a2219fdcd2d9e444ec4aa9ad8d643259450fd097a3af52e30f", 2: "118e2cc41b0297af8d67baac8a389a6fc456336fd19badcac272ac61f67bbbe3", 3: "39a4a04816ac39442fcba95740fb934e7580e2dee80cb051f23520590a6e98d6", 4: "b6895f2bb8e4b9426f6450226f844b3aec2e4151a83a27c9c3d4c3ca53245303", 7: "c51715bf63d283620b1f1b93606b9baf437c4472d2d64bf25b2891c094f91f61", 8: "f11a7b9d86a61771e9124ff55a008dc006b8f64a5f23a62f88410d820c91de4f", 13: "b5c77a9d420c053e580b146247c8617586fef58330dcef15f631723a6b4cc7db", 16: "bd34f154ccf9b67734af4c6205c511fa214ef7fbd2a7237570726f8d0b274665"}
    vectors = []
    for size, expected in expected_roots.items():
        entries = [hashlib.sha256(f"wm-mmr-v1-vector-{i}".encode()).hexdigest() for i in range(size)]
        vectors.append({"schema_version": "worldmodel-mmr-test-vector/1.0", "derivation": "sha256(utf8('wm-mmr-v1-vector-{index}'))", "tree_size": size, "entry_hashes": entries, "expected_root": expected})
    fixed_vectors_ok = all(mmr_root(item["entry_hashes"]) == item["expected_root"] == reference_root(item["entry_hashes"]) for item in vectors)
    matrix_checks, bound_checks = 0, 0
    representative = {}
    for old_size in range(1, 65):
        for range_size in range(1, 17):
            values = [hashlib.sha256(f"matrix-{i}".encode()).hexdigest() for i in range(old_size + range_size)]
            old, appended = values[:old_size], values[old_size:]
            proof = build_range_append_proof(old, appended)
            old_root, new_root = mmr_root(old), mmr_root(values)
            if not verify_range_append(old_root, new_root, proof) or old_root != reference_root(old) or new_root != reference_root(values): raise AssertionError("range/reference property failed")
            matrix_checks += 1
            if len(proof["old_peak_roots"]) + len(proof["appended_entry_hashes"]) <= math.floor(math.log2(old_size)) + 1 + range_size: bound_checks += 1
            if (old_size, range_size) in ((8, 3), (7, 9), (63, 16)): representative[f"{old_size}+{range_size}"] = proof
    base = [hashlib.sha256(f"attack-{i}".encode()).hexdigest() for i in range(20)]
    old, appended = base[:7], base[7:16]
    proof = build_range_append_proof(old, appended)
    old_root, new_root = mmr_root(old), mmr_root(old + appended)
    gates = []
    gates.append(("fixed_versioned_vectors_match_independent_reference", fixed_vectors_ok and len(vectors) == 8))
    gates.append(("exhaustive_size_range_matrix_matches_reference", matrix_checks == 1024))
    gates.append(("all_proofs_obey_log_plus_range_bound", bound_checks == matrix_checks))
    gates.append(("no_single_and_multi_carry_ranges_verify", all(verify_range_append(mmr_root([hashlib.sha256(f"matrix-{i}".encode()).hexdigest() for i in range(int(key.split('+')[0]))]), mmr_root([hashlib.sha256(f"matrix-{i}".encode()).hexdigest() for i in range(sum(map(int, key.split('+'))))]), value) for key, value in representative.items())))
    reordered = copy.deepcopy(proof); reordered["appended_entry_hashes"][0], reordered["appended_entry_hashes"][1] = reordered["appended_entry_hashes"][1], reordered["appended_entry_hashes"][0]
    missing = copy.deepcopy(proof); missing["appended_entry_hashes"].pop(); missing["new_size"] -= 1
    extra = copy.deepcopy(proof); extra["appended_entry_hashes"].append(base[16]); extra["new_size"] += 1
    gates.append(("reordered_missing_and_extra_ranges_refused", reject(lambda: verify_range_append(old_root, new_root, reordered)) and reject(lambda: verify_range_append(old_root, new_root, missing)) and reject(lambda: verify_range_append(old_root, new_root, extra))))
    altered = copy.deepcopy(proof); altered["appended_entry_hashes"][3] = hashlib.sha256(b"altered").hexdigest()
    empty = copy.deepcopy(proof); empty["appended_entry_hashes"] = []; empty["new_size"] = empty["old_size"]
    gates.append(("altered_and_empty_ranges_refused", reject(lambda: verify_range_append(old_root, new_root, altered)) and reject(lambda: verify_range_append(old_root, new_root, empty)) and reject(lambda: build_range_append_proof(old, []))))
    wrong_size = copy.deepcopy(proof); wrong_size["new_size"] += 1
    wrong_frontier = copy.deepcopy(proof); wrong_frontier["old_peak_roots"][0] = "0" * 64
    gates.append(("wrong_size_and_frontier_refused", reject(lambda: verify_range_append(old_root, new_root, wrong_size)) and reject(lambda: verify_range_append(old_root, new_root, wrong_frontier))))
    gates.append(("wrong_old_and_new_roots_refused", reject(lambda: verify_range_append("0" * 64, new_root, proof)) and reject(lambda: verify_range_append(old_root, "0" * 64, proof))))
    one = build_range_append_proof(old, [appended[0]])
    gates.append(("range_one_append_matches_round208_semantics", verify_range_append(old_root, mmr_root(old + [appended[0]]), one) and one["new_size"] == one["old_size"] + 1))
    gates.append(("range_proof_grants_no_authority", "authority" not in proof and "command" not in proof))
    evidence = {"round": 209, "title": "Multi-entry range consistency and versioned vectors", "result": "PASS" if all(v for _, v in gates) else "FAIL", "gates": [{"name": n, "pass": v} for n, v in gates], "summary": {"gates_passed": sum(v for _, v in gates), "gates_total": len(gates), "fixed_vectors": len(vectors), "matrix_old_sizes": 64, "matrix_range_sizes": 16, "matrix_checks": matrix_checks, "complexity_bound_checks": bound_checks, "largest_checked_new_size": 80, "runtime_active": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Arbitrary ordered range append verification, O(log n + k) proof-hash bound, agreement with a separate slow recursive oracle across 1,024 size/range pairs, fixed versioned roots, and range tamper refusal.", "not_demonstrated": "External standardization, third-party interoperability, sublinear transmission of unseen appended data, deployed service availability, physical truth, runtime activation, or deployment authority."}}
    (ROOT / "data" / "round-209-mmr-test-vectors-v1.json").write_bytes(canonical({"schema_version": "worldmodel-mmr-test-vector-set/1.0", "vectors": vectors}))
    (ROOT / "data" / "round-209-representative-range-proofs.json").write_bytes(canonical(representative))
    (ROOT / "data" / "round-209-range-consistency-vectors.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
