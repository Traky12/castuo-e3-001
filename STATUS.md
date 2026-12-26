# Public E3-001 status

**Snapshot date:** 2026-12-26  
**Repository:** [Traky12/castuo-e3-001](https://github.com/Traky12/castuo-e3-001)  
**Reviewed product-source baseline:** main at 21c0a9faa49c60b3854bc99627b309e477e4fad9  
**Claim ceiling:** ALPHA / bounded technical evaluation. No beta, production, certification or independent-validation claim.

## E3-001 protocol gates

| Gate | State |
|---|---|
| Protocol frozen | READY |
| Public templates | AVAILABLE |
| Independent foreign replay | PENDING |
| Runner attestation | PENDING |
| Signed human review | PENDING · quorum 0/2 |
| G2 | REVIEW_REQUIRED · not passed |
| staging-rls handoff | BLOCKED |
| oneR | false |
| oneV | false |
| oneA | false |
| Promotion | BLOCKED |

The public repository describes the protocol and its acceptance contract. It does not contain a completed independent replay or the two required independent human signatures. Those artifacts must be produced by external operators and submitted through governed evidence review. A passing software test or a package release does not close these protocol gates.

## e3bundle product maturity

This section tracks the **software product** separately from the E3-001 protocol gates above.

| Item | Observed state | Evidence |
|---|---|---|
| Product lifecycle classifier | ALPHA | pyproject.toml declares Development Status :: 3 - Alpha |
| Package metadata on reviewed main | 0.1.4 | [pyproject.toml at baseline](https://github.com/Traky12/castuo-e3-001/blob/21c0a9faa49c60b3854bc99627b309e477e4fad9/pyproject.toml) |
| Latest GitHub release | v0.1.3 alpha prerelease | [Release](https://github.com/Traky12/castuo-e3-001/releases/tag/v0.1.3), source commit 3f622a2cfd5cf1826d22d9266b542710d8b0faf1 |
| GHCR image | v0.1.3 published | [Container workflow run 38088766046](https://github.com/Traky12/castuo-e3-001/actions/runs/38088766046), digest sha256:0b491cf8e37247f4b71089b891ad6d77081398f64c02fc46d88a69818500f994 |
| PyPI | NOT PUBLISHED | [Run 38088766020](https://github.com/Traky12/castuo-e3-001/actions/runs/38088766020) failed with invalid-publisher; root cause UNCONFIRMED |
| 0.1.4 | CANDIDATE · NOT TAGGED · NOT RELEASED | Present in package metadata and changelog; no 0.1.4 release found in the repository release list |
| 0.1.4 review package | UNSIGNED REVIEW ARTIFACT | [PR #130](https://github.com/Traky12/castuo-e3-001/pull/130); candidate package and runtime SBOM, not a signed release |
| Security advisory | FIXED-VERSION SCOPE NOT CONFIRMED | Existing changelog reference: [GHSA-55pc-7v4h-jf7c](https://github.com/advisories/GHSA-55pc-7v4h-jf7c); do not assume it covers the additional Base64-alias finding |
| Public Pages deployment | NOT VERIFIED for 0.1.4 | The documented publication gate in [run 38137298070](https://github.com/Traky12/castuo-e3-001/actions/runs/38137298070) skipped deployment; repository demo source references v0.1.1 examples |
| External CLI testers | NO QUALIFYING REPORTS EVIDENCED | [Issue #30](https://github.com/Traky12/castuo-e3-001/issues/30) remains PAUSED; no repository issue with tester-report label was found in this snapshot |

### Base64 security finding

The published v0.1.3 release has a known Base64-alias weakness: the same Ed25519 key could be represented through a non-canonical Base64 encoding and counted as a distinct signer for a threshold. Do not rely on v0.1.3 for multi-signature threshold decisions.

The correction and regression tests are present in the reviewed main source. The candidate is not yet a release, so the public release remains vulnerable until a corrected version is actually distributed. See the [unreleased security notes in CHANGELOG.md](https://github.com/Traky12/castuo-e3-001/blob/21c0a9faa49c60b3854bc99627b309e477e4fad9/CHANGELOG.md).

The repository changelog associates GHSA-55pc-7v4h-jf7c with earlier duplicate-key handling. The public fixed-version metadata for the additional Base64-alias case has not been independently confirmed. Confirm the advisory's scope before changing its fixed-version claim or reusing it for this finding.

### CI evidence observed on the reviewed main baseline

| Workflow | Run | Observed result and limit |
|---|---|---|
| Tests and package | [47569608520](https://github.com/Traky12/castuo-e3-001/actions/runs/47569608520) | SUCCESS across the recorded Python and OS jobs, including package smoke test and Action scenarios |
| Source CLI/browser parity | [47569608393](https://github.com/Traky12/castuo-e3-001/actions/runs/47569608393) | SUCCESS; exact-source parity, Base64 alias cases, malformed/unsafe input and importer negatives |
| EUVP | [47569608400](https://github.com/Traky12/castuo-e3-001/actions/runs/47569608400) | Workflow conclusion SUCCESS, but Dependency Review was SKIPPED; this is not a complete dependency audit |
| Bounded public-release claims | [47569608430](https://github.com/Traky12/castuo-e3-001/actions/runs/47569608430) | SUCCESS within the read-only workflow's declared scope |

These runs establish only the checks actually executed on their source. They do not prove independent review, production readiness, field validation, full operating-system coverage, or the closure of G1/G2.

### Beta-entry criteria (proposed product criteria)

| Condition | Required evidence | State |
|---|---|---|
| Corrected 0.1.4 release | Exact-head CI, reviewed package, signature verification, release/tag and public distribution evidence | PENDING |
| Security advisory reconciled | Confirmed scope and accurate public fixed-version metadata | PENDING |
| Documentation reconciled | README, STATUS, CHANGELOG and package metadata consistent with immutable source/release records | IN REVIEW |
| Minimum input hardening | Duplicate JSON-key rejection, CLI resource limits and explicit extra-file warnings; negative tests on exact SHA | PENDING |
| Minimum trust procedure | Out-of-band key enrollment and manual revocation instructions with reproducible rejection example | PENDING |
| External evaluation | Initial cohort of 3 independent testers; formal repository target remains 5 CLI reproduction reports | PAUSED |

The proposed N0–N6 product scale is independent from the protocol's G1/G2 gates. Reaching an early beta does not by itself validate E3-001, complete an external replay, or authorize production use.

## Known limitations and non-goals

A successful VERIFIED result checks the declared files and the configured signature policy. It does not establish content truth, real-world identity without an independent identity process, signer independence, authorization for an operational decision, trusted time, automatic key revocation, regulatory compliance, certification, or field validity.

The current CLI does not implement automatic key revocation. signed_at is self-declared; there is no trusted timestamp authority. Encryption/confidentiality, TUF, broader SLSA work, RFC 8785 canonicalization and CASTÚO IoT/UAV adapters are post-beta roadmap items, not current capabilities.

## Source and evidence pointers

- [Current README](README.md)
- [Changelog](CHANGELOG.md)
- [Security policy](SECURITY.md)
- [PyPI release runbook](docs/PYPI-RELEASE-RUNBOOK.es.md)
- [Key lifecycle and revocation policy](docs/KEY-LIFECYCLE.es.md)
- [Public adoption roadmap](docs/PUBLIC_ADOPTION_PLAN.md)
- [Repository SHA-256 manifest](SHA256SUMS.json)

The repository manifest excludes itself from its own file-hash inventory. Its path list, per-file hashes, file count and aggregate must be regenerated whenever tracked files change. Historical tags are immutable records and must not be rewritten merely to reconcile current documentation.
