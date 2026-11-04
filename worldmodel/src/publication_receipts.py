"""Signed bounded-delay publication and exact-prefix consistency receipts."""
from __future__ import annotations

import hashlib
from typing import Mapping, Sequence

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .trust_journal import verify_journal

RECEIPT_FIELDS = {"schema_version", "publisher_id", "journal_id", "tree_size", "epoch", "head_entry_hash", "snapshot_hash", "previous_receipt_hash", "published_at", "valid_until"}


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def receipt_hash(receipt: Mapping) -> str:
    return hashlib.sha256(canonical(receipt)).hexdigest()


def verify_publication_receipt(entries: Sequence[Mapping], receipt: Mapping, signature_hex: str, publisher_public_key_hex: str, journal_id: str, pinned_genesis_state_hash: str, request_time: int, received_time: int, maximum_delay: int, requested_entry_hash: str, requested_index: int) -> dict:
    if not isinstance(receipt, Mapping) or set(receipt) != RECEIPT_FIELDS or receipt.get("schema_version") != "worldmodel-publication-receipt/1.0" or receipt.get("journal_id") != journal_id or not isinstance(receipt.get("publisher_id"), str) or not receipt["publisher_id"]:
        raise ContractValidationError("publication receipt fields differ")
    integers = (request_time, received_time, maximum_delay, requested_index, receipt.get("tree_size"), receipt.get("epoch"), receipt.get("published_at"), receipt.get("valid_until"))
    if any(isinstance(value, bool) or not isinstance(value, int) for value in integers) or maximum_delay < 0 or requested_index < 0:
        raise ContractValidationError("publication timing or index differs")
    if not request_time <= receipt["published_at"] <= received_time <= request_time + maximum_delay or received_time >= receipt["valid_until"]:
        raise ContractValidationError("publication missed request, delay, or validity contract")
    verified = verify_journal(entries, journal_id, pinned_genesis_state_hash)
    head = verified["head"]
    if receipt["tree_size"] != len(entries) or receipt["epoch"] != head["epoch"] or receipt["head_entry_hash"] != head["entry_hash"] or receipt["snapshot_hash"] != hashlib.sha256(canonical(entries)).hexdigest():
        raise ContractValidationError("publication receipt does not bind snapshot")
    if not _hex(requested_entry_hash, 64) or requested_index >= len(entries) or entries[requested_index]["entry_hash"] != requested_entry_hash:
        raise ContractValidationError("requested journal entry is absent or misindexed")
    if not (_hex(receipt["previous_receipt_hash"], 64) or receipt["previous_receipt_hash"] is None):
        raise ContractValidationError("previous publication receipt hash differs")
    if not _hex(publisher_public_key_hex, 64) or not _hex(signature_hex, 128):
        raise ContractValidationError("publisher key or signature encoding differs")
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(publisher_public_key_hex)).verify(bytes.fromhex(signature_hex), canonical(receipt))
    except (InvalidSignature, ValueError) as exc:
        raise ContractValidationError("publisher signature verification failed") from exc
    return {"schema_version": "worldmodel-verified-publication/1.0", "publisher_id": receipt["publisher_id"], "journal_id": journal_id, "tree_size": len(entries), "epoch": head["epoch"], "head_entry_hash": head["entry_hash"], "receipt_hash": receipt_hash(receipt), "requested_entry_included": True, "entries": list(entries), "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False}}


def verify_successor_publication(previous_verified: Mapping, successor_verified: Mapping, successor_receipt: Mapping) -> dict:
    if not isinstance(previous_verified, Mapping) or not isinstance(successor_verified, Mapping) or previous_verified.get("schema_version") != "worldmodel-verified-publication/1.0" or successor_verified.get("schema_version") != "worldmodel-verified-publication/1.0":
        raise ContractValidationError("verified publication inputs differ")
    if previous_verified["journal_id"] != successor_verified["journal_id"] or previous_verified["publisher_id"] != successor_verified["publisher_id"]:
        raise ContractValidationError("publication identity continuity differs")
    old_hashes = [entry["entry_hash"] for entry in previous_verified["entries"]]
    new_hashes = [entry["entry_hash"] for entry in successor_verified["entries"]]
    if successor_verified["tree_size"] != previous_verified["tree_size"] + 1 or new_hashes[:len(old_hashes)] != old_hashes or successor_receipt.get("previous_receipt_hash") != previous_verified["receipt_hash"]:
        raise ContractValidationError("publication successor is skipped, forked, or unlinked")
    return {"schema_version": "worldmodel-publication-consistency/1.0", "status": "verified_single_entry_extension", "from_epoch": previous_verified["epoch"], "to_epoch": successor_verified["epoch"], "from_tree_size": previous_verified["tree_size"], "to_tree_size": successor_verified["tree_size"], "latest_entries": successor_verified["entries"], "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False}}


__all__ = ["receipt_hash", "verify_publication_receipt", "verify_successor_publication"]
