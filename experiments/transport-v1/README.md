# Experimental encrypted transport and replay receipts — 2027-01-01

**Scope:** isolated research code. IMPLEMENTED and TESTED locally; independent VALIDATED **pending**. Promotion BLOCKED. No changes to the CLI, browser, Action, signature format, package version, trust store, public snapshot or release process. The existing e3bundle does not encrypt data. This experiment is not a new e3.bundle format and is not installed with e3bundle.

## Contract
- Sign the original E3 manifest first; transport opaque signed bytes using AES-256-GCM via cryptography. Verify authentication, then verify the inner manifest and signatures against external trust before recording a receipt.
- Caller supplies a pre-established scope-specific 32-byte key and context. Strict JSON with duplicate/unknown fields rejected; canonical Base64; bounded payload (1 MiB); context (scope, purpose, recipient, key ID), format and random message ID authenticated as AAD. Context must originate from local receiver policy, not from the untrusted envelope. The header is visible, not encrypted. Use opaque synthetic tokens only.
- Each seal generates a random 96-bit nonce; no caller nonce override. Sample uniqueness test is not a proof of uniqueness or randomness quality. Production key volume limits, rotation, entropy, distribution, recovery, revocation and custody policy remain required. No post-quantum claim. References: https://csrc.nist.gov/pubs/sp/800/38/d/final and https://cryptography.io/en/latest/hazmat/primitives/aead/
- Durable local SQLite technical receipts use uniqueness on envelope identity and verified manifest digest within scope/purpose/recipient. Reopened DB and concurrent repeat tested; unavailable DB fails closed, no implicit recreation. Caller must explicitly initialize once in controlled directory; the database is not a tamper-proof ledger, is not encrypted, and loss/rollback or cross-device replay is not solved. SHA must come from actual inner verified evidence, not from the wire. Retention/deletion and live-ledger backup remain pending. A separate bounded synthetic recovery harness now tests externally pinned checkpoint rollback detection. Receipt does not approve any claim; re-signing a different manifest can produce another receipt.
- Keys generated for tests only, never persisted by transport; no real data, real identities, log payloads, endpoints or key stores. No production authorization. Reviewer distinct from proposer required.

## Reproduction
From this directory, in an isolated Python environment:
```sh
python -m unittest discover -v -p 'test_*.py'
```
Executed on Linux x86_64, Python 3.12.16, cryptography 51.0.1: 32/32 (16 transport and 16 recovery). This supersedes the earlier local dependency limitation (50.0.0). The prior unchanged CLI regression was separate. A dedicated pull_request workflow runs the isolated synthetic tests with literal head and pinned 51.0.1; results must be checked on that head, not presumed.

## Recovery experiment
- recovery.py encrypts an opaque synthetic backup, signs a generation/scope/key-id/backup digest checkpoint with a distinct Ed25519 witness, and rejects stale, future, mismatched and unsigned checkpoints against an externally supplied fresh latest generation and anchor SHA-256.
- Restoration requires an independently pinned checker signature bound to the exact anchor and separate maker/checker identities and keys; keys in unknown/retired/revoked state fail closed. No human approval is inferred from generated fixture keys.
- The function returns decrypted bytes only; it does not overwrite any ledger, store keys, automatically rotate, grant access, or publish a witness. The external monotonic witness, key status, and identity binding must be reliably provided from independent custody. If both backup and purported latest witness are rolled back together, the harness cannot establish freshness. No TPM/HSM/KMS, backup retention, crash consistency or live SQLite restore is claimed.
- CI is read-only, no manual dispatch, no network/real data in tests, no publication triggers.

## Acceptance and governance
| Item | State | Next evidence |
|---|---|---|
| Authenticated envelope and local replay receipt | TESTED (synthetic only) | Exact-source independent replay, misuse review, approved key lifecycle |
| Release/profile/Action/browser | BLOCKED for this extension | Tracked change, approved format and compatibility tests before any product integration |
| Compliance or human independence | BLOCKED | Independent review and decision record |
| Export | Complete candidate tree manifest | Verify root manifest before push; no release or promotion |

Owner and independent reviewer: not assigned. No self-approval. The candidate must not replace the status authority, nor alter oneR/oneV/oneA or G1/G2. The root SHA256SUMS.json is the authoritative full-tree candidate manifest, excluding itself. It is not a signature, approval or release.
