#!/usr/bin/env python3
"""Create, sign and verify portable evidence bundles offline (format e3.bundle.v1).

A bundle is a directory with a ``manifest.json`` that lists every file and its
SHA-256, plus an optional ``signatures.json`` with Ed25519 signatures over the
canonical manifest. Verification is read-only and needs no network.

What a VERIFIED result means: every declared file is present and unchanged,
no undeclared file was added (unless --allow-extra), and the required number
of signatures are cryptographically valid over this exact manifest. When
--trusted-keys is given, only signatures from those pinned keys count.

What it does not mean: that the content is true, that a signer is who they
claim to be (without pinned keys), that signers are independent, or any
certification, compliance or production authorization.

Exit codes: 0 verified, 1 verification failed, 2 unreadable input or usage error.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

FORMAT = "e3.bundle.v1"
SIGNATURE_FORMAT = "e3.signature.v1"
TRUST_STORE_FORMAT = "castuo.e3-001.trust-store.v1"
TRUST_ROLES = frozenset({"runner", "reviewer", "publisher"})
MANIFEST = "manifest.json"
SIGNATURES = "signatures.json"
RESERVED = {MANIFEST, SIGNATURES}
SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
LIMITATIONS = (
    "Checks integrity of declared files and validity of signatures over the manifest only. "
    "Does not prove the content is true, signer identity without pinned keys, signer independence, "
    "certification, compliance or production authorization."
)


class InputError(Exception):
    """Unreadable or malformed input; maps to exit code 2."""


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def file_digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            sha.update(chunk)
    return "sha256:" + sha.hexdigest()


def manifest_hash(manifest: dict[str, Any]) -> str:
    return "sha256:" + hashlib.sha256(canonical(manifest)).hexdigest()


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read {path.name}: {exc}") from exc


def load_manifest(bundle: Path) -> Any:
    if not bundle.is_dir():
        raise InputError("bundle directory not found; provide an existing bundle directory.")
    path = bundle / MANIFEST
    if not path.exists():
        raise InputError(
            f"{MANIFEST} is missing; "
            "run e3bundle manifest <bundle> --bundle-id <id> to create it."
        )
    return load_json(path)


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def is_safe_relpath(value: Any) -> bool:
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or ":" in value
        or "\x00" in value
    ):
        return False
    # Reject path aliases such as "./file", "a//b" and "a/./b". These can
    # otherwise name the same filesystem object under different manifest paths.
    if any(part in ("", ".", "..") for part in value.split("/")):
        return False
    posix = PurePosixPath(value)
    return (
        posix.as_posix() == value
        and bool(posix.parts)
        and not posix.is_absolute()
        and ".." not in posix.parts
    )


def has_symlink(bundle: Path, relpath: str) -> bool:
    current = bundle
    for part in PurePosixPath(relpath).parts:
        current = current / part
        if current.is_symlink():
            return True
    return False


def bundle_files(bundle: Path) -> list[str]:
    found = []
    if bundle.is_symlink():
        raise InputError("bundle directory must not be a symlink")
    if not bundle.is_dir():
        raise InputError("bundle directory not found; provide an existing bundle directory.")
    for path in sorted(bundle.rglob("*")):
        relpath = path.relative_to(bundle).as_posix()
        if path.is_symlink():
            raise InputError(f"symlinks are not allowed in a bundle: {relpath}")
        if relpath in RESERVED:
            continue
        if path.is_file():
            found.append(relpath)
    return found


def load_private_key(path: Path) -> Ed25519PrivateKey:
    try:
        raw = base64.b64decode(path.read_text(encoding="utf-8").strip(), validate=True)
        return Ed25519PrivateKey.from_private_bytes(raw)
    except OSError as exc:
        raise InputError(
            "cannot read private key file; check the --private-key path and read permissions."
        ) from exc
    except ValueError as exc:
        raise InputError(f"cannot load private key {path.name}: {exc}") from exc


def public_b64(key: Ed25519PrivateKey) -> str:
    raw = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def decode_public_key(value: Any) -> bytes | None:
    """Return a canonical raw Ed25519 public key, rejecting Base64 aliases."""
    if not isinstance(value, str):
        return None
    try:
        public_key = base64.b64decode(value, validate=True)
    except (ValueError, TypeError):
        return None
    if len(public_key) != 32 or base64.b64encode(public_key).decode("ascii") != value:
        return None
    return public_key


def reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build a JSON object while rejecting duplicate keys at every nesting level."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_trusted_key_store(path: Path) -> list[dict[str, Any]]:
    """Load and validate the versioned E3-001 trust store without network access."""
    try:
        data = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_json_keys,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise InputError(
            "cannot read --trusted-key-store; provide UTF-8 JSON without duplicate keys."
        ) from exc

    if not isinstance(data, dict) or data.get("format") != TRUST_STORE_FORMAT:
        raise InputError(f"invalid --trusted-key-store; expected format {TRUST_STORE_FORMAT}.")
    entries = data.get("keys")
    if not isinstance(entries, list):
        raise InputError("invalid --trusted-key-store; keys must be an array.")

    key_ids: set[str] = set()
    key_bytes_seen: set[bytes] = set()
    active_subjects: set[tuple[str, str]] = set()
    parsed: list[dict[str, Any]] = []
    for index, entry in enumerate(entries):
        prefix = f"keys[{index}]"
        if not isinstance(entry, dict):
            raise InputError(f"invalid --trusted-key-store; {prefix} must be an object.")
        key_id = entry.get("key_id")
        subject_id = entry.get("subject_id")
        role = entry.get("role")
        status = entry.get("status")
        if not isinstance(key_id, str) or not key_id.strip():
            raise InputError(f"invalid --trusted-key-store; {prefix}.key_id is required.")
        if key_id in key_ids:
            raise InputError(f"invalid --trusted-key-store; duplicate key_id: {key_id}.")
        key_ids.add(key_id)
        if not isinstance(subject_id, str) or not subject_id.strip():
            raise InputError(f"invalid --trusted-key-store; {prefix}.subject_id is required.")
        if role not in TRUST_ROLES:
            raise InputError(
                f"invalid --trusted-key-store; {prefix}.role must be runner, reviewer or publisher."
            )
        if status not in {"trusted", "revoked"}:
            raise InputError(f"invalid --trusted-key-store; {prefix}.status must be trusted or revoked.")
        for field in ("approved_by", "approval_ref"):
            value = entry.get(field)
            if not isinstance(value, str) or not value.strip():
                raise InputError(f"invalid --trusted-key-store; {prefix}.{field} is required.")
        if status == "revoked":
            for field in ("revocation_ref", "revocation_reason"):
                value = entry.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise InputError(
                        f"invalid --trusted-key-store; revoked {key_id} requires {field}."
                    )
        public_key = decode_public_key(entry.get("public_key_b64"))
        if public_key is None:
            raise InputError(
                f"invalid --trusted-key-store; {prefix}.public_key_b64 must be canonical Ed25519 Base64."
            )
        if public_key in key_bytes_seen:
            raise InputError("invalid --trusted-key-store; the same public key appears more than once.")
        key_bytes_seen.add(public_key)
        subject = (role, subject_id)
        if status == "trusted":
            if subject in active_subjects:
                raise InputError(
                    f"invalid --trusted-key-store; multiple active keys for {role} subject {subject_id}."
                )
            active_subjects.add(subject)
        parsed.append({**entry, "_public_key_bytes": public_key})
    return parsed


def resolve_trusted_entry(
    entries: list[dict[str, Any]], signer_id: str, role: Any, public_key_b64: Any
) -> tuple[dict[str, Any] | None, str | None]:
    """Match an exact signer identity, role and key; fail closed on every mismatch."""
    public_key = decode_public_key(public_key_b64)
    if public_key is None:
        return None, "has an invalid or non-canonical public key"
    same_subject = [entry for entry in entries if entry["subject_id"] == signer_id]
    if not same_subject:
        return None, f"{signer_id} is not enrolled in the trusted key store"
    same_role = [entry for entry in same_subject if entry["role"] == role]
    if not same_role:
        return None, f"{signer_id} is not trusted for role {role!r}"
    for entry in same_role:
        if entry["_public_key_bytes"] == public_key:
            if entry["status"] == "revoked":
                return None, f"{signer_id} used revoked key {entry['key_id']}"
            return entry, None
    return None, f"{signer_id} key does not match the trusted key for role {role!r}"


def parse_role_requirements(values: list[str]) -> dict[str, int]:
    """Parse repeatable ROLE=COUNT thresholds for versioned trust stores."""
    requirements: dict[str, int] = {}
    for value in values:
        match = re.fullmatch(r"([a-z][a-z0-9_-]*)=([1-9][0-9]*)", value)
        if match is None:
            raise InputError("--require-role must use ROLE=COUNT with a positive integer.")
        role, raw_count = match.groups()
        if role not in TRUST_ROLES:
            raise InputError("--require-role supports only runner, reviewer and publisher.")
        if role in requirements:
            raise InputError(f"--require-role may specify each role only once: {role}.")
        count = int(raw_count)
        if count > 100:
            raise InputError("--require-role count must not exceed 100.")
        requirements[role] = count
    return requirements


def verify_signature(record: dict[str, Any]) -> bool:
    try:
        public_key = decode_public_key(record.get("public_key_b64"))
        signature_text = record.get("signature_b64")
        if public_key is None or not isinstance(signature_text, str):
            return False
        signature = base64.b64decode(signature_text, validate=True)
        # Reject alternate encodings of the same signature bytes as well as noncanonical keys.
        if base64.b64encode(signature).decode("ascii") != signature_text:
            return False
        payload = {key: value for key, value in record.items() if key != "signature_b64"}
        Ed25519PublicKey.from_public_bytes(public_key).verify(signature, canonical(payload))
        return True
    except (KeyError, ValueError, TypeError, InvalidSignature):
        return False


def cmd_keygen(args: argparse.Namespace) -> int:
    if args.private_key.exists():
        raise InputError(f"refusing to overwrite existing key: {args.private_key}")
    key = Ed25519PrivateKey.generate()
    raw = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    descriptor = os.open(args.private_key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(base64.b64encode(raw).decode() + "\n")
    public_path = args.private_key.with_suffix(".pub.json")
    write_json(public_path, {"signer_id": args.signer_id, "public_key_b64": public_b64(key)})
    print(f"private key: {args.private_key} (keep it out of bundles and repositories)")
    print(f"public key:  {public_path}")
    return 0


def cmd_manifest(args: argparse.Namespace) -> int:
    bundle = args.bundle
    if not bundle.is_dir():
        raise InputError("bundle directory not found; provide an existing bundle directory.")
    if (bundle / SIGNATURES).exists():
        raise InputError(f"{SIGNATURES} exists; rewriting the manifest would invalidate it. Remove it first.")
    files = [{"path": relpath, "sha256": file_digest(bundle / relpath)} for relpath in bundle_files(bundle)]
    write_json(bundle / MANIFEST, {"format": FORMAT, "bundle_id": args.bundle_id, "files": files})
    print(f"{MANIFEST}: {len(files)} files declared")
    return 0


def cmd_sign(args: argparse.Namespace) -> int:
    manifest = load_manifest(args.bundle)
    if not isinstance(manifest, dict):
        raise InputError(f"{MANIFEST} must be a JSON object")
    key = load_private_key(args.private_key)
    path = args.bundle / SIGNATURES
    signatures = load_json(path) if path.exists() else []
    if not isinstance(signatures, list):
        raise InputError(f"{SIGNATURES} must be a JSON array")
    payload = {
        "format": SIGNATURE_FORMAT,
        "manifest_hash": manifest_hash(manifest),
        "signer_id": args.signer_id,
        "role": args.role,
        "signed_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "public_key_b64": public_b64(key),
    }
    payload["signature_b64"] = base64.b64encode(key.sign(canonical(payload))).decode()
    signatures.append(payload)
    write_json(path, signatures)
    print(f"{SIGNATURES}: signed by {args.signer_id} as {args.role}")
    return 0


PASSING = ("VERIFIED", "VERIFIED_TRUST_NOT_CHECKED", "VERIFIED_INTEGRITY_ONLY")


def passing_status(pinned: bool, min_signatures: int) -> str:
    """Name what a clean result actually proves. Plain VERIFIED needs pinned keys and a minimum."""
    if min_signatures < 1:
        return "VERIFIED_INTEGRITY_ONLY"
    return "VERIFIED" if pinned else "VERIFIED_TRUST_NOT_CHECKED"


def verify(
    bundle: Path,
    min_signatures: int,
    trusted: dict[str, str] | None,
    trust_store: list[dict[str, Any]] | None,
    allow_extra: bool,
    required_roles: dict[str, int],
) -> dict[str, Any]:
    # Do not follow a symlinked bundle root or reserved metadata files before
    # scanning. The manifest/signatures are trust-boundary inputs themselves.
    if bundle.is_symlink():
        raise InputError("bundle directory must not be a symlink")
    if not bundle.is_dir():
        raise InputError("bundle directory not found; provide an existing bundle directory.")
    for reserved_name in RESERVED:
        if (bundle / reserved_name).is_symlink():
            raise InputError(f"symlinks are not allowed in a bundle: {reserved_name}")
    manifest = load_manifest(bundle)
    if not isinstance(manifest, dict):
        raise InputError(f"{MANIFEST} must be a JSON object")
    findings: list[str] = []
    if manifest.get("format") != FORMAT:
        findings.append(f"unsupported format: {manifest.get('format')!r} (expected {FORMAT})")
    entries = manifest.get("files")
    if not isinstance(entries, list):
        findings.append("manifest files must be an array")
        entries = []

    declared: set[str] = set()
    verified = 0
    for index, entry in enumerate(entries):
        relpath = entry.get("path") if isinstance(entry, dict) else None
        expected = entry.get("sha256") if isinstance(entry, dict) else None
        if not is_safe_relpath(relpath) or relpath in RESERVED:
            findings.append(f"unsafe path: {relpath}")
            continue
        if relpath in declared:
            findings.append(f"duplicate path: {relpath}")
            continue
        declared.add(relpath)
        if not isinstance(expected, str) or not SHA256_RE.fullmatch(expected):
            findings.append(f"files[{index}].sha256 must be sha256:<64 lowercase hex>")
            continue
        if has_symlink(bundle, relpath):
            findings.append(f"symlink not allowed: {relpath}")
        elif not (bundle / relpath).is_file():
            findings.append(f"missing file: {relpath}")
        elif file_digest(bundle / relpath) != expected:
            findings.append(f"hash mismatch: {relpath}")
        else:
            verified += 1

    try:
        present = bundle_files(bundle)
    except InputError as exc:
        findings.append(str(exc))
        present = []
    if not allow_extra:
        findings.extend(f"undeclared file: {relpath}" for relpath in present if relpath not in declared)

    expected_hash = manifest_hash(manifest)
    signatures: Any = []
    if (bundle / SIGNATURES).exists():
        try:
            signatures = load_json(bundle / SIGNATURES)
        except InputError as exc:
            findings.append(str(exc))
        if not isinstance(signatures, list):
            findings.append(f"{SIGNATURES} must be an array")
            signatures = []
    valid_signers: set[str] = set()
    # Identity is the decoded Ed25519 key bytes, not its serialized spelling.
    key_owners: dict[bytes, str] = {}
    trusted_signers: set[str] = set()
    trusted_key_ids: set[str] = set()
    trusted_role_keys: dict[str, set[bytes]] = {role: set() for role in TRUST_ROLES}
    for index, record in enumerate(signatures):
        prefix = f"signatures[{index}]"
        if not isinstance(record, dict):
            findings.append(f"{prefix}: must be an object")
            continue
        signer = record.get("signer_id")
        if not isinstance(signer, str) or not signer:
            findings.append(f"{prefix}: signer_id is required")
            continue
        if record.get("format") != SIGNATURE_FORMAT:
            findings.append(f"{prefix}: unsupported signature format")
            continue
        if not verify_signature(record):
            findings.append(f"{prefix}: invalid Ed25519 signature")
            continue
        if record.get("manifest_hash") != expected_hash:
            findings.append(f"{prefix}: signed manifest_hash does not match the manifest")
            continue
        if signer in valid_signers:
            findings.append(f"duplicate signer: {signer}")
            continue
        # The threshold counts keys, not names: one key signing under several
        # signer_ids is still one signer.
        # The threshold counts decoded public-key identities, not signer names or Base64 text.
        public_key = decode_public_key(record.get("public_key_b64"))
        if public_key is None:  # Defensive: verify_signature already validated this field.
            findings.append(f"{prefix}: invalid Ed25519 signature")
            continue
        if public_key in key_owners:
            findings.append(f"{prefix}: duplicate key: {signer} reuses the key of {key_owners[public_key]}")
            continue
        key_owners[public_key] = signer
        valid_signers.add(signer)
        if trust_store is not None:
            entry, issue = resolve_trusted_entry(
                trust_store, signer, record.get("role"), record.get("public_key_b64")
            )
            if issue is not None:
                findings.append(f"{prefix}: {issue}")
            elif entry is not None:
                trusted_signers.add(signer)
                trusted_key_ids.add(entry["key_id"])
                trusted_role_keys[entry["role"]].add(public_key)
        elif trusted is not None:
            if trusted.get(signer) == record.get("public_key_b64"):
                trusted_signers.add(signer)
            else:
                findings.append(f"{prefix}: key for {signer} is not in the trusted key set")

    trust_checked = trusted is not None or trust_store is not None
    counted = len(trusted_signers) if trust_checked else len(valid_signers)
    if counted < min_signatures:
        findings.append(f"signature threshold not met: {counted} < {min_signatures}")
    for role, required in sorted(required_roles.items()):
        actual = len(trusted_role_keys[role])
        if actual < required:
            findings.append(f"role signature threshold not met: {role} {actual} < {required}")

    if findings:
        status = "FAILED"
    elif trust_checked and (min_signatures >= 1 or required_roles):
        status = "VERIFIED"
    elif min_signatures == 0:
        status = "VERIFIED_INTEGRITY_ONLY"
    else:
        status = "VERIFIED_TRUST_NOT_CHECKED"

    return {
        "format": FORMAT,
        "bundle_id": manifest.get("bundle_id"),
        "manifest_hash": expected_hash,
        "status": status,
        "files_declared": len(entries),
        "files_verified": verified,
        "signatures_present": len(signatures),
        "signatures_valid": len(valid_signers),
        "signatures_trusted": len(trusted_signers) if trust_checked else None,
        "trust_mode": "pinned" if trust_checked else "none",
        "trust_source": (
            "trust_store" if trust_store is not None
            else "trusted_keys" if trusted is not None
            else "none"
        ),
        "trust_store_format": TRUST_STORE_FORMAT if trust_store is not None else None,
        "trusted_key_ids": sorted(trusted_key_ids),
        "signatures_by_role": {
            role: len(keys) for role, keys in sorted(trusted_role_keys.items())
        },
        "required_role_signatures": required_roles,
        "min_signatures": min_signatures,
        "findings": findings,
        "limitations": LIMITATIONS,
    }


def format_text_report(report: dict[str, Any]) -> str:
    summary = report["status"]
    if report["status"] != "ERROR":
        trusted = report["signatures_trusted"]
        trust = "trust not checked" if trusted is None else f"{trusted} trusted"
        summary += (
            f"  {report['bundle_id']}  files {report['files_verified']}/{report['files_declared']}"
            f"  signatures {trust} / {report['signatures_valid']} valid"
        )
    return "\n".join([summary, *[f"  - {finding}" for finding in report["findings"]]])


def cmd_verify(args: argparse.Namespace) -> int:
    if args.min_signatures < 0:
        raise InputError("--min-signatures must be >= 0")
    if args.strict and (
        (args.trusted_keys is None and args.trusted_key_store is None)
        or args.min_signatures < 1
    ):
        raise InputError(
            "--strict requires --trusted-keys or --trusted-key-store and --min-signatures >= 1"
        )
    if args.output is not None:
        bundle_root = args.bundle.resolve()
        output_path = args.output.resolve()
        if output_path == bundle_root or bundle_root in output_path.parents:
            raise InputError(
                "--output must be outside the bundle directory; "
                "verification must not modify the bundle"
            )
    trusted = None
    trust_store = None
    if args.trusted_keys is not None:
        try:
            trusted = load_json(args.trusted_keys)
        except InputError as exc:
            raise InputError(
                "cannot read --trusted-keys file; provide a readable UTF-8 "
                "file containing a JSON object mapping signer IDs to base64 public keys."
            ) from exc
        if not isinstance(trusted, dict) or not all(isinstance(v, str) for v in trusted.values()):
            raise InputError(
                "invalid --trusted-keys file; use a JSON object mapping "
                "signer IDs to base64 public keys (string values)."
            )
    if args.trusted_key_store is not None:
        trust_store = load_trusted_key_store(args.trusted_key_store)
    required_roles = parse_role_requirements(args.require_role)
    if required_roles and trust_store is None:
        raise InputError("--require-role requires --trusted-key-store.")
    report = verify(
        args.bundle,
        args.min_signatures,
        trusted,
        trust_store,
        args.allow_extra,
        required_roles,
    )
    text = json.dumps(report, indent=2, sort_keys=True)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    print(format_text_report(report) if args.format == "text" else text)
    return 0 if report["status"] in PASSING else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="e3bundle", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    keygen = commands.add_parser("keygen", help="generate an Ed25519 signing key")
    keygen.add_argument("--private-key", type=Path, required=True, help="where to write the private key (never inside a bundle)")
    keygen.add_argument("--signer-id", required=True)
    keygen.set_defaults(handler=cmd_keygen)

    manifest = commands.add_parser("manifest", help="hash every file in a bundle into manifest.json")
    manifest.add_argument("bundle", type=Path)
    manifest.add_argument("--bundle-id", required=True)
    manifest.set_defaults(handler=cmd_manifest)

    sign = commands.add_parser("sign", help="append an Ed25519 signature over manifest.json")
    sign.add_argument("bundle", type=Path)
    sign.add_argument("--private-key", type=Path, required=True)
    sign.add_argument("--signer-id", required=True)
    sign.add_argument("--role", default="signer", help="free-text role, e.g. runner or reviewer")
    sign.set_defaults(handler=cmd_sign)

    check = commands.add_parser("verify", help="verify a bundle offline (read-only)")
    check.add_argument("bundle", type=Path)
    check.add_argument("--min-signatures", type=int, default=0)
    trust = check.add_mutually_exclusive_group()
    trust.add_argument(
        "--trusted-keys",
        type=Path,
        default=None,
        help="Legacy JSON {signer_id: public_key_b64}; only these keys count.",
    )
    trust.add_argument(
        "--trusted-key-store",
        type=Path,
        default=None,
        help=f"Versioned {TRUST_STORE_FORMAT} registry with identity, role and revocation data.",
    )
    check.add_argument(
        "--require-role",
        action="append",
        default=[],
        metavar="ROLE=COUNT",
        help="Require distinct trusted keys for a role; repeat for runner, reviewer or publisher.",
    )
    check.add_argument("--allow-extra", action="store_true", help="do not fail on files absent from the manifest")
    check.add_argument(
        "--strict",
        action="store_true",
        help="require a trusted-key source and --min-signatures >= 1 (exit 2 otherwise); use this in CI",
    )
    check.add_argument("--output", type=Path, default=None, help="also write the JSON report to this path")
    check.add_argument("--format", choices=("json", "text"), default="json", help="stdout format (default: json); --output always writes JSON")
    check.set_defaults(handler=cmd_verify)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except InputError as exc:
        if args.command == "verify":
            report = {"status": "ERROR", "findings": [str(exc)], "limitations": LIMITATIONS}
            print(format_text_report(report) if args.format == "text" else json.dumps(report, indent=2, sort_keys=True))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
