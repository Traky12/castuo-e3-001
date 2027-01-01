"""Synthetic backup/recovery acceptance, not a hardware-backed monotonic store."""
from __future__ import annotations

import hashlib
import secrets

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

import transport as t

CHECKPOINT = "e3.experimental.checkpoint.v1"
APPROVAL = "e3.experimental.restore.v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _token(value):
    if type(value) is not str or not t._TOKEN.fullmatch(value):
        raise t.Rejected("invalid reference")
    return value


def _generation(value):
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise t.Rejected("invalid generation")
    return value


def _hex(value):
    if type(value) is not str or not t._DIGEST.fullmatch(value):
        raise t.Rejected("invalid digest")
    return value


def _verify(public, signature, value):
    if not isinstance(public, Ed25519PublicKey):
        raise t.Rejected("missing pinned verifier")
    try:
        public.verify(t._decode(signature), t.canonical(value))
    except (InvalidSignature, ValueError) as exc:
        raise t.Rejected("signature invalid") from exc


def checkpoint(payload, *, key, scope, key_id, generation, witness):
    """Produce encrypted backup + signed checkpoint candidate in a test harness.

    Witness is separate from the backup key. Caller must publish latest anchor
    to separately controlled, monotonic storage; this function does not do so.
    """
    generation = _generation(generation)
    context = dict(scope=_token(scope), purpose="backup", recipient="recovery", key_id=_token(key_id))
    wire = t.seal(payload, key=key, context=context)
    body = {"format": CHECKPOINT, "scope": scope, "key_id": key_id,
            "generation": generation, "wire_sha256": digest(wire), "payload_sha256": digest(payload)}
    signed = {"body": body, "signature": t._b64(witness.sign(t.canonical(body)))}
    return wire, signed


def restore_request(anchor, proposer_id, reviewer_id):
    """Bind the reviewer decision to one exact anchor and separate subject IDs."""
    proposer_id, reviewer_id = _token(proposer_id), _token(reviewer_id)
    if proposer_id == reviewer_id:
        raise t.Rejected("maker checker overlap")
    return {"format": APPROVAL, "anchor_sha256": digest(t.canonical(anchor)),
            "proposer_id": proposer_id, "reviewer_id": reviewer_id, "decision": "RESTORE_TEST_ONLY"}


def restore(wire, anchor, *, latest_sha256, latest_generation, scope, key_id,
            key_state, key, witness_public, proposer_id, proposer_public,
            reviewer_id, reviewer_public, approval_signature):
    """Verify before returning bytes. No filesystem write, authority or real recovery.

    latest_* MUST be obtained from an independently trusted, fresh monotonic
    witness, not the backup or a restorable local database. Missing/stale witness
    is a hard stop, not an invitation to select the newest local file.
    """
    if key_state != "active":
        raise t.Rejected("key not active")
    if type(wire) is not bytes or not 1 <= len(wire) <= t.MAX_WIRE:
        raise t.Rejected("wire bounds")
    if not isinstance(anchor, dict) or set(anchor) != {"body", "signature"}:
        raise t.Rejected("anchor format")
    body = anchor["body"]
    fields = {"format", "scope", "key_id", "generation", "wire_sha256", "payload_sha256"}
    if not isinstance(body, dict) or set(body) != fields or body["format"] != CHECKPOINT:
        raise t.Rejected("checkpoint format")
    if _token(body["scope"]) != _token(scope) or _token(body["key_id"]) != _token(key_id):
        raise t.Rejected("checkpoint context")
    if _generation(body["generation"]) != _generation(latest_generation):
        raise t.Rejected("rollback or unconfirmed generation")
    if digest(t.canonical(anchor)) != _hex(latest_sha256):
        raise t.Rejected("not current independently pinned anchor")
    if digest(wire) != _hex(body["wire_sha256"]):
        raise t.Rejected("backup digest mismatch")
    _verify(witness_public, anchor["signature"], body)
    if not all(isinstance(p, Ed25519PublicKey) for p in (witness_public, proposer_public, reviewer_public)):
        raise t.Rejected("missing independently pinned identities")
    if len({p.public_bytes_raw() for p in (witness_public, proposer_public, reviewer_public)}) != 3:
        raise t.Rejected("non-distinct signing keys")
    request = restore_request(anchor, proposer_id, reviewer_id)
    _verify(reviewer_public, approval_signature, request)
    payload, _ = t.open_envelope(wire, key=key,
                                  expected_context=dict(scope=scope, purpose="backup", recipient="recovery", key_id=key_id))
    if digest(payload) != _hex(body["payload_sha256"]):
        raise t.Rejected("decrypted digest mismatch")
    return payload


def test_key():
    """Ephemeral synthetic key; never import a production key into this harness."""
    return secrets.token_bytes(32)
