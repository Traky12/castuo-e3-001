# Release correction and custody readiness — 2027-01-01

Candidate only, alpha. No release, tag, change to package version, deployment, or real key enrolment authorized by this document.

## Reconciled registry state
GitHub REST read 2027-01-01: main bee22c89ac45586f059074d02c2654fd026af407 declares 0.1.4 in pyproject; latest published GitHub prerelease observed v0.1.3. Both git/ref/tags/v0.1.4 and releases/tags/v0.1.4 returned HTTP 404. A declared version is not a publication. The existing base has the Base64 canonicalization and role/revocation changes; retain corrected regressions and keep old releases historical. PyPI/GHCR current registry state not verified in this assessment; no claims of new publication. Do not update downstream pins (Membrío or others) automatically.

Existing tests.yml package job builds wheel/sdist, installs a clean wheel, checks resolved runtime SBOM, and retains unsigned candidate artifacts. Evaluate that job on the new exact head; artifact SHA, SBOM, clean install and reproducible fresh download must be checked before promotion. Signature/attestation and a distinct human review remain missing. Publishing a GitHub release triggers PyPI trusted publishing; container and Pages have separate publication gates. Do not trigger them from the candidate. Keep prerelease alpha, no beta.

## Key and recovery stage
| Control | State | Acceptance / missing evidence |
|---|---|---|
| External backup context and AEAD | TESTED_LOCAL | 16 transport tests + 16 recovery tests on synthetic fixtures |
| Bounded checkpoint signature, exact fresh anchor, generation | TESTED_LOCAL | Valid prior anchor rejected given current independently pinned anchor; no live witness implementation |
| Separate maker, checker and witness keys | TESTED_LOCAL | Distinct synthetic keys and roles only; human identities and approval NOT demonstrated |
| Revoked/retired/unknown key state denied | TESTED_LOCAL | External authority must supply live status; actual rotation and destruction not executed |
| Recovery | TESTED_LOCAL | Returns authenticated bytes only; never restores a real store |
| Hardware custody, access audit, rotation and emergency revocation | BLOCKED | Owner and independent custodian, approved KMS/HSM/TPM, key inventory, retention, drill and rollback-safe external witness |
| Restore of live ledger, atomic crash consistency and witness disaster recovery | BLOCKED | Isolated test of transactional recovery, signed/latest witness outside backup failure domain, dual authorization and explicit recovery objective |
| Human replay, review, immutable retention and authority signature | BLOCKED | No reviewer designated; quorum 0/2 as recorded by status |

Neither cryptographic signatures nor local test fixtures establish human independence. No secret material, identities or deployments are introduced. A technical receipt is not a decision. See STATUS.md for gates.
