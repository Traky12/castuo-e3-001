# e3bundle reproduction report — template

> Submit only after executing the pinned public source yourself. Do not fill missing results by inference. Redact local paths, account identifiers, personal data and secrets.

## 1. Reviewer and independence

- Reviewer name or public handle (optional):
- Public profile / institutional affiliation (optional):
- Date (UTC):
- Relationship to the author/project:
- Financial, employment, advisory, authorship or other conflict:
- Independence statement: I am not the author of the tested change and I have disclosed any relevant relationship.

Do not publish private contact details. If the reviewer prefers anonymity, arrange a confidential review route and do not list it as a public independent reproduction until the acceptance policy permits that status.

## 2. Exact subject

- Repository: https://github.com/Traky12/castuo-e3-001
- Tag: `v0.1.3`
- Expected source commit: `3f622a2cfd5cf1826d22d9266b542710d8b0faf1`
- Actual `git rev-parse HEAD`:
- Operating system and version:
- Architecture:
- Python version:
- Git version:
- e3bundle version:

## 3. Environment and commands

- Clean checkout confirmed: YES / NO
- Commands executed (copy exactly; exclude secrets):
- Dependency installation result:
- Test command and result (if executed):
- Network access required after checkout: YES / NO
- Any environment changes:

## 4. Fixed fixture results

| Case | Expected | Observed | Exit code | PASS / FAIL / NOT RUN |
|---|---|---|---:|---|
| Valid synthetic bundle | `VERIFIED`, exit 0 | | | |
| Tampered synthetic bundle | `FAILED`, hash mismatch on `data/readings.csv`, exit 1 | | | |
| Create/sign/verify own disposable bundle | `VERIFIED`, exit 0 | | | |
| Modify own bundle after signing | `FAILED`, hash mismatch, exit 1 | | | |

Paste relevant stdout/stderr below after checking that it contains no secrets, personal data or private paths.

```text
[REDACTED OUTPUT]
```

## 5. Discrepancies and limitations

- Unexpected output:
- Reproducible steps:
- Differences from the expected hashes:
- Tests not run and why:
- Platform-specific issues:
- Security concerns:
- Claims this reproduction does not establish:

## 6. Conclusion

Choose one:
- REPRODUCED — all declared cases match on the exact pinned source commit.
- PARTIAL — some declared cases match; list the remainder.
- NOT REPRODUCED — an expected result did not match.
- NOT RUN — the environment or prerequisites prevented execution.

This report concerns the bounded e3bundle v0.1.3 synthetic CLI path only. It is not a reproduction of the complete S-001A protocol, field operation, external identity validation, regulatory compliance or production readiness.

## 7. Optional signature

A reviewer may sign this report or publish a signed commit/report URL. A signature authenticates the signed bytes under the relevant key; it does not by itself prove the signer's real-world identity or independence.

- Signature format / public key reference (optional):
- Signed report digest (optional):
- Public verification link (optional):

## 8. Maintainer acceptance

- Accepted by:
- Acceptance date:
- Review record / issue:
- Exact report digest:
- Status: PENDING / ACCEPTED / REJECTED

An accepted report requires maintainer review and must not be self-approved by its author.
