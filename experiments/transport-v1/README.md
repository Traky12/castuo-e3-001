# Experimental encrypted transport and replay receipts — 2027-01-01

**Scope:** isolated research code. IMPLEMENTED and TESTED locally; independent VALIDATED **pending**. Promotion BLOCKED. No changes to the CLI, browser, Action, signature format, package version, trust store, public snapshot or release process. The existing e3bundle does not encrypt data. This experiment is not a new e3.bundle format and is not installed with e3bundle.

## Contract
- Sign the original E3 manifest first; transport opaque signed bytes using AES-256-GCM via cryptography. Verify authentication, then verify the inner manifest and signatures against external trust before recording a receipt.
- Caller supplies a pre-established scope-specific 32-byte key and context. Strict JSON with duplicate/unknown fields rejected; canonical Base64; bounded payload (1 MiB); context (scope, purpose, recipient, key ID), format and random message ID authenticated as AAD. Context must originate from local receiver policy, not from the untrusted envelope. The header is visible, not encrypted. Use opaque synthetic tokens only.
- Each seal generates a random 96-bit nonce; no caller nonce override. Sample uniqueness test is not a proof of uniqueness or randomness quality. Key volume limits, rotation, entropy, distribution, recovery, revocation and custody policy are absent and required before production. No post-quantum claim. References: https://csrc.nist.gov/pubs/sp/800/38/d/final and https://cryptography.io/en/latest/hazmat/primitives/aead/
- Durable local SQLite technical receipts use uniqueness on envelope identity and verified manifest digest within scope/purpose/recipient. Reopened DB and concurrent repeat tested; unavailable DB fails closed, no implicit recreation. Caller must explicitly initialize once in controlled directory; the database is not a tamper-proof ledger, is not encrypted, and loss/rollback or cross-device replay is not solved. SHA must come from actual inner verified evidence, not from the wire. Retention and deletion policy, backup and anti-rollback are pending. Receipt does not approve any claim; re-signing a different manifest can produce another receipt.
- Keys generated for tests only, never persisted by transport; no real data, real identities, log payloads, endpoints or key stores. No production authorization. Reviewer distinct from proposer required.

## Reproduction
From this directory, in an isolated Python environment:
```sh
python -m unittest -v test_transport
```
Executed on Linux x86_64, Python 3.12.16, cryptography 50.0.0, SQLite 3.55.0: 16 tests passed. Baseline CLI test file on unmodified main source (base commit bee22c89ac45586f059074d02c2654fd026af407): 48 tests passed separately; this is not the complete repository suite. cryptography 50.0.0 is below main's declared >=50.0.2; repeat at the required version and independently audit dependencies, Python/macOS/Windows, browser and Action parity, fuzzing, denial-of-service, crash/rollback and key management. No Ruff/Gitleaks/pip-audit or official CI evidence is claimed.

## Acceptance and governance
| Item | State | Next evidence |
|---|---|---|
| Authenticated envelope and local replay receipt | TESTED (synthetic only) | Exact-source independent replay, misuse review, approved key lifecycle |
| Release/profile/Action/browser | BLOCKED for this extension | Tracked change, approved format and compatibility tests before any product integration |
| Compliance or human independence | BLOCKED | Independent review and decision record |
| Export | Candidate change-set manifest only | Verify manifest before push; existing root snapshot manifest is historical and not a whole-tree seal of this candidate |

Owner and independent reviewer: not assigned. No self-approval. The candidate must not replace the status authority, nor alter oneR/oneV/oneA or G1/G2. The scoped MANIFEST.json is for the experiment files only and does not replace the existing repository snapshot.
