"""Domain-separated Merkle Mountain Range inclusion and append proofs."""
from __future__ import annotations

import hashlib
import math
from typing import Mapping, Sequence

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .contracts import ContractValidationError
from .sealed_evaluation import canonical


def _hex(value: object, length: int = 64) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _leaf(entry_hash: str) -> bytes:
    if not _hex(entry_hash): raise ContractValidationError("entry hash differs")
    return hashlib.sha256(b"\x00" + bytes.fromhex(entry_hash)).digest()


def _node(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + left + right).digest()


def _sizes(count: int) -> list[int]:
    if isinstance(count, bool) or not isinstance(count, int) or count <= 0: raise ContractValidationError("tree size differs")
    sizes, remaining = [], count
    while remaining:
        size = 1 << (remaining.bit_length() - 1); sizes.append(size); remaining -= size
    return sizes


def _perfect_root(nodes: list[bytes]) -> bytes:
    if not nodes or len(nodes) & (len(nodes) - 1): raise ContractValidationError("peak is not perfect")
    while len(nodes) > 1: nodes = [_node(nodes[i], nodes[i + 1]) for i in range(0, len(nodes), 2)]
    return nodes[0]


def _peak_data(entry_hashes: Sequence[str]) -> list[tuple[int, bytes]]:
    if not isinstance(entry_hashes, Sequence) or isinstance(entry_hashes, (str, bytes)) or not entry_hashes: raise ContractValidationError("entry hash sequence differs")
    leaves, result, offset = [_leaf(value) for value in entry_hashes], [], 0
    for size in _sizes(len(leaves)):
        result.append((size, _perfect_root(leaves[offset:offset + size]))); offset += size
    return result


def _bag(roots: Sequence[bytes]) -> bytes:
    if not roots: raise ContractValidationError("peak roots differ")
    root = roots[0]
    for item in roots[1:]: root = _node(root, item)
    return root


def mmr_root(entry_hashes: Sequence[str]) -> str:
    return _bag([root for _, root in _peak_data(entry_hashes)]).hex()


def build_inclusion_proof(entry_hashes: Sequence[str], target_index: int) -> dict:
    if isinstance(target_index, bool) or not isinstance(target_index, int) or target_index < 0 or target_index >= len(entry_hashes): raise ContractValidationError("target index differs")
    peaks, sizes, offset, peak_index = _peak_data(entry_hashes), _sizes(len(entry_hashes)), 0, None
    for i, size in enumerate(sizes):
        if offset <= target_index < offset + size: peak_index = i; break
        offset += size
    local = target_index - offset
    nodes = [_leaf(value) for value in entry_hashes[offset:offset + sizes[peak_index]]]
    siblings, position = [], local
    while len(nodes) > 1:
        sibling_index = position ^ 1
        siblings.append({"side": "left" if sibling_index < position else "right", "hash": nodes[sibling_index].hex()})
        nodes = [_node(nodes[i], nodes[i + 1]) for i in range(0, len(nodes), 2)]; position //= 2
    roots = [root.hex() for _, root in peaks]; roots[peak_index] = None
    return {"schema_version": "worldmodel-mmr-inclusion-proof/1.0", "tree_size": len(entry_hashes), "target_index": target_index, "peak_index": peak_index, "peak_size": sizes[peak_index], "siblings": siblings, "other_peak_roots": roots}


def verify_inclusion(entry_hash: str, proof: Mapping, expected_root: str) -> bool:
    fields = {"schema_version", "tree_size", "target_index", "peak_index", "peak_size", "siblings", "other_peak_roots"}
    if not isinstance(proof, Mapping) or set(proof) != fields or proof.get("schema_version") != "worldmodel-mmr-inclusion-proof/1.0" or not _hex(expected_root): raise ContractValidationError("inclusion proof fields differ")
    sizes = _sizes(proof["tree_size"])
    if isinstance(proof["target_index"], bool) or not isinstance(proof["target_index"], int) or isinstance(proof["peak_index"], bool) or not isinstance(proof["peak_index"], int) or not 0 <= proof["peak_index"] < len(sizes) or proof["peak_size"] != sizes[proof["peak_index"]]: raise ContractValidationError("inclusion proof index or peak differs")
    offset = sum(sizes[:proof["peak_index"]]); local = proof["target_index"] - offset
    if not 0 <= local < proof["peak_size"] or len(proof["siblings"]) != int(math.log2(proof["peak_size"])) or not isinstance(proof["other_peak_roots"], list) or len(proof["other_peak_roots"]) != len(sizes) or proof["other_peak_roots"][proof["peak_index"]] is not None: raise ContractValidationError("inclusion proof shape differs")
    current, position = _leaf(entry_hash), local
    for sibling in proof["siblings"]:
        expected_side = "left" if position % 2 else "right"
        if not isinstance(sibling, Mapping) or set(sibling) != {"side", "hash"} or sibling["side"] != expected_side or not _hex(sibling["hash"]): raise ContractValidationError("inclusion authentication path differs")
        value = bytes.fromhex(sibling["hash"]); current = _node(value, current) if sibling["side"] == "left" else _node(current, value); position //= 2
    roots = []
    for i, value in enumerate(proof["other_peak_roots"]):
        if i == proof["peak_index"]: roots.append(current)
        elif not _hex(value): raise ContractValidationError("other peak root differs")
        else: roots.append(bytes.fromhex(value))
    if _bag(roots).hex() != expected_root: raise ContractValidationError("inclusion root differs")
    return True


def build_append_proof(old_entry_hashes: Sequence[str], appended_entry_hash: str) -> dict:
    peaks = _peak_data(old_entry_hashes); _leaf(appended_entry_hash)
    return {"schema_version": "worldmodel-mmr-one-append-proof/1.0", "old_size": len(old_entry_hashes), "new_size": len(old_entry_hashes) + 1, "old_peak_roots": [root.hex() for _, root in peaks], "appended_entry_hash": appended_entry_hash}


def verify_append(old_root: str, new_root: str, proof: Mapping) -> bool:
    fields = {"schema_version", "old_size", "new_size", "old_peak_roots", "appended_entry_hash"}
    if not isinstance(proof, Mapping) or set(proof) != fields or proof.get("schema_version") != "worldmodel-mmr-one-append-proof/1.0" or not _hex(old_root) or not _hex(new_root) or proof.get("new_size") != proof.get("old_size") + 1: raise ContractValidationError("append proof fields differ")
    sizes = _sizes(proof["old_size"])
    if not isinstance(proof["old_peak_roots"], list) or len(proof["old_peak_roots"]) != len(sizes) or any(not _hex(value) for value in proof["old_peak_roots"]): raise ContractValidationError("append frontier differs")
    peaks = [(size, bytes.fromhex(value)) for size, value in zip(sizes, proof["old_peak_roots"])]
    if _bag([root for _, root in peaks]).hex() != old_root: raise ContractValidationError("old frontier root differs")
    peaks.append((1, _leaf(proof["appended_entry_hash"])))
    while len(peaks) >= 2 and peaks[-2][0] == peaks[-1][0]:
        right = peaks.pop(); left = peaks.pop(); peaks.append((left[0] * 2, _node(left[1], right[1])))
    if _bag([root for _, root in peaks]).hex() != new_root: raise ContractValidationError("new append root differs")
    return True


def build_range_append_proof(old_entry_hashes: Sequence[str], appended_entry_hashes: Sequence[str]) -> dict:
    peaks = _peak_data(old_entry_hashes)
    if not isinstance(appended_entry_hashes, Sequence) or isinstance(appended_entry_hashes, (str, bytes)) or not appended_entry_hashes:
        raise ContractValidationError("appended range differs")
    for value in appended_entry_hashes: _leaf(value)
    return {"schema_version": "worldmodel-mmr-range-append-proof/1.0", "old_size": len(old_entry_hashes), "new_size": len(old_entry_hashes) + len(appended_entry_hashes), "old_peak_roots": [root.hex() for _, root in peaks], "appended_entry_hashes": list(appended_entry_hashes)}


def verify_range_append(old_root: str, new_root: str, proof: Mapping) -> bool:
    fields = {"schema_version", "old_size", "new_size", "old_peak_roots", "appended_entry_hashes"}
    if not isinstance(proof, Mapping) or set(proof) != fields or proof.get("schema_version") != "worldmodel-mmr-range-append-proof/1.0" or not _hex(old_root) or not _hex(new_root):
        raise ContractValidationError("range append proof fields differ")
    appended = proof["appended_entry_hashes"]
    if not isinstance(appended, list) or not appended or isinstance(proof.get("old_size"), bool) or not isinstance(proof.get("old_size"), int) or proof["old_size"] <= 0 or proof.get("new_size") != proof["old_size"] + len(appended):
        raise ContractValidationError("range append sizes differ")
    sizes = _sizes(proof["old_size"])
    if not isinstance(proof["old_peak_roots"], list) or len(proof["old_peak_roots"]) != len(sizes) or any(not _hex(value) for value in proof["old_peak_roots"]):
        raise ContractValidationError("range append frontier differs")
    peaks = [(size, bytes.fromhex(value)) for size, value in zip(sizes, proof["old_peak_roots"])]
    if _bag([root for _, root in peaks]).hex() != old_root: raise ContractValidationError("range old root differs")
    for entry_hash in appended:
        peaks.append((1, _leaf(entry_hash)))
        while len(peaks) >= 2 and peaks[-2][0] == peaks[-1][0]:
            right = peaks.pop(); left = peaks.pop(); peaks.append((left[0] * 2, _node(left[1], right[1])))
    if _bag([root for _, root in peaks]).hex() != new_root: raise ContractValidationError("range new root differs")
    return True


def verify_signed_tree_head(head: Mapping, signature_hex: str, publisher_public_key_hex: str, expected_publication_receipt_hash: str) -> dict:
    fields = {"schema_version", "publisher_id", "journal_id", "tree_size", "epoch", "mmr_root", "publication_receipt_hash"}
    if not isinstance(head, Mapping) or set(head) != fields or head.get("schema_version") != "worldmodel-signed-mmr-head/1.0" or isinstance(head.get("tree_size"), bool) or not isinstance(head.get("tree_size"), int) or head["tree_size"] <= 0 or isinstance(head.get("epoch"), bool) or not isinstance(head.get("epoch"), int) or not _hex(head.get("mmr_root")) or head.get("publication_receipt_hash") != expected_publication_receipt_hash or not _hex(expected_publication_receipt_hash) or not _hex(signature_hex, 128) or not _hex(publisher_public_key_hex): raise ContractValidationError("signed tree head fields differ")
    try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(publisher_public_key_hex)).verify(bytes.fromhex(signature_hex), canonical(head))
    except (InvalidSignature, ValueError) as exc: raise ContractValidationError("tree head signature verification failed") from exc
    return {"schema_version": "worldmodel-verified-mmr-head/1.0", **dict(head), "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False}}


__all__ = ["mmr_root", "build_inclusion_proof", "verify_inclusion", "build_append_proof", "verify_append", "build_range_append_proof", "verify_range_append", "verify_signed_tree_head"]
