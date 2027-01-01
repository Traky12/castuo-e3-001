"""Experimental, bounded AEAD envelope. Not an e3.bundle format or production API."""
from __future__ import annotations

import base64
import binascii
import json
import os
import re
import secrets
import sqlite3
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FORMAT = "e3.experimental.transport.v1"
MAX_PAYLOAD = 1024 * 1024
MAX_WIRE = 1_500_000
_TOKEN = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
_ID = re.compile(r"[0-9a-f]{32}")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_CONTEXT = {"scope", "purpose", "recipient", "key_id"}
_HEADER = _CONTEXT | {"format", "message_id"}


class Rejected(ValueError):
    """No plaintext or sensitive exception details should be logged."""


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Rejected("duplicate JSON field")
        result[key] = value
    return result


def strict_json(data):
    try:
        return json.loads(data, object_pairs_hook=_pairs)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise Rejected("invalid JSON") from exc


def _context(context):
    if not isinstance(context, dict) or set(context) != _CONTEXT:
        raise Rejected("invalid context")
    if any(type(v) is not str or not _TOKEN.fullmatch(v) for v in context.values()):
        raise Rejected("invalid context")
    return dict(context)


def _key(key):
    if type(key) is not bytes or len(key) != 32:
        raise Rejected("AES-256 key required")
    return key


def _b64(data):
    return base64.b64encode(data).decode("ascii")


def _decode(value):
    if type(value) is not str:
        raise Rejected("invalid encoding")
    try:
        data = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise Rejected("invalid encoding") from exc
    if _b64(data) != value:
        raise Rejected("noncanonical encoding")
    return data


def seal(payload: bytes, *, key: bytes, context: dict) -> bytes:
    """Encrypt opaque bytes; caller supplies externally managed, scope-specific key."""
    if type(payload) is not bytes or not 1 <= len(payload) <= MAX_PAYLOAD:
        raise Rejected("payload size or type")
    header = {**_context(context), "format": FORMAT, "message_id": secrets.token_hex(16)}
    nonce = secrets.token_bytes(12)
    ciphertext = AESGCM(_key(key)).encrypt(nonce, payload, canonical(header))
    return canonical({"header": header, "nonce": _b64(nonce), "ciphertext": _b64(ciphertext)})


def open_envelope(wire: bytes, *, key: bytes, expected_context: dict) -> tuple[bytes, dict]:
    """Authenticate and decrypt, never trust context supplied by the envelope itself."""
    expected = _context(expected_context)
    if type(wire) is not bytes or not 1 <= len(wire) <= MAX_WIRE:
        raise Rejected("wire size or type")
    data = strict_json(wire)
    if type(data) is not dict or set(data) != {"header", "nonce", "ciphertext"}:
        raise Rejected("invalid envelope")
    header = data["header"]
    if type(header) is not dict or set(header) != _HEADER or header["format"] != FORMAT:
        raise Rejected("invalid header")
    if _context({k: header[k] for k in _CONTEXT}) != expected:
        raise Rejected("context mismatch")
    if type(header["message_id"]) is not str or not _ID.fullmatch(header["message_id"]):
        raise Rejected("invalid message id")
    nonce, ciphertext = _decode(data["nonce"]), _decode(data["ciphertext"])
    if len(nonce) != 12 or not 17 <= len(ciphertext) <= MAX_PAYLOAD + 16:
        raise Rejected("invalid envelope length")
    try:
        payload = AESGCM(_key(key)).decrypt(nonce, ciphertext, canonical(header))
    except InvalidTag as exc:
        raise Rejected("authentication failed") from exc
    return payload, dict(header)


def initialize_receipts(path: Path) -> None:
    """Explicit local setup; never silently recreate a missing ledger on receipt."""
    if path.exists() or path.is_symlink():
        raise Rejected("ledger already exists")
    # Exclusive creation; the parent must be controlled by the local operator.
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE receipts (scope TEXT NOT NULL, purpose TEXT NOT NULL, "
                   "recipient TEXT NOT NULL, message_id TEXT NOT NULL, digest TEXT NOT NULL, "
                   "PRIMARY KEY(scope,purpose,recipient,message_id), "
                   "UNIQUE(scope,purpose,recipient,digest))")


def record_verified_receipt(path: Path, header: dict, verified_manifest_sha256: str) -> None:
    """Record only AFTER independent inner cryptographic verification by the caller.

    This is a technical receipt, never authorization. Protect the ledger externally.
    Unique constraints reject both envelope replay and re-encrypted identical manifests.
    """
    if type(verified_manifest_sha256) is not str or not _DIGEST.fullmatch(verified_manifest_sha256):
        raise Rejected("invalid digest")
    if type(header) is not dict or set(header) != _HEADER or header["format"] != FORMAT:
        raise Rejected("invalid header")
    ctx = _context({k: header[k] for k in _CONTEXT})
    mid = header["message_id"]
    if type(mid) is not str or not _ID.fullmatch(mid):
        raise Rejected("invalid message id")
    if path.is_symlink() or not path.is_file():
        raise Rejected("ledger missing or unsafe")
    try:
        # mode=rw means a missing ledger cannot become a fresh, empty replay store.
        with sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True) as db:
            db.execute("INSERT INTO receipts VALUES (?, ?, ?, ?, ?)",
                       (ctx["scope"], ctx["purpose"], ctx["recipient"], mid, verified_manifest_sha256))
    except sqlite3.IntegrityError as exc:
        raise Rejected("duplicate receipt") from exc
    except sqlite3.Error as exc:
        raise Rejected("ledger unavailable") from exc
