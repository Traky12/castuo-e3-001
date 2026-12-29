# Governance

## Roles and separation of duties

- **Maintainer / decision owner:** [@Traky12](https://github.com/Traky12) (Gregorio Jiménez Bodes) maintains the roadmap and records repository decisions. Maintainer status does not waive independent review.
- **Proposer / author:** prepares a change and its evidence; cannot approve that same change.
- **Independent reviewer:** a human outside the authoring path who inspects the exact diff and evidence. A review comment, green CI, bot result or AI analysis is not an approval.
- **Trust custodian:** proposes identity/key enrolment, rotation or revocation with out-of-band proof of possession and identity. The custodian cannot self-approve the change.
- **Release operator:** performs a separately authorized publication after the release gates and decision record are complete.
- **Contributors:** accepted contributors are listed in [CONTRIBUTORS.md](CONTRIBUTORS.md).
- **Independent E3-001 reviewers:** people outside the authoring path who reproduce the protocol and sign a review under [PROTOCOL.md](PROTOCOL.md).

Roles describe duties, not permissions automatically granted by GitHub. Multiple role labels held by one person do not create independent approval. If there is no second qualified human, a trust-store change, security-sensitive policy change or release requiring independent review remains `BLOCKED`.

## Maker-checker decisions

For trust-store enrolment, key rotation/revocation, security-sensitive behaviour, release candidates and changes that affect assurance claims:

1. Record the objective, scope, source SHA, expected behaviour, risks, evidence and acceptance criteria in an issue or pull request.
2. The proposer submits the change and any public-key fingerprint; real identity and proof of key possession are checked out of band. Never derive trust from a key carried only by the candidate bundle.
3. A different human reviews the exact diff, tests, manifest and source SHA. The proposer cannot approve, including when that person holds multiple repository roles.
4. The maintainer records the decision and any bounded exception. The decision must identify a reviewer distinct from the proposer.
5. A separately authorized operator publishes only the exact reviewed SHA and artifact digest. Any later change invalidates affected review and test evidence.

A missing second reviewer, missing out-of-band proof, unknown identity, failed or skipped required check, stale manifest, or absent decision record is a hard stop. Do not populate the public trust store with demonstration keys to make a test pass.

The trust store records accepted identity/role/key associations and revocation state. It does not prove social independence, lack of conflicts of interest, content truth, legal authority, certification or production readiness. CI validates structure and cryptography, not the human trust decision.

## How decisions are made

- Documentation-only changes may use the ordinary pull-request path, but must not change security claims or trust policy without independent review.
- Behaviour or format changes (`e3.bundle.v1`, CLI flags, exit codes, Action inputs, trust semantics) require a tracked issue, tests, a CHANGELOG entry and review of the exact PR head.
- Releases follow Semantic Versioning. Before `1.0` the format and CLI may change; every change is recorded in [CHANGELOG.md](CHANGELOG.md).

## Authority boundary

This repository decides what `e3bundle` and the public E3-001 protocol do. It does not decide the technical state or promotion of the private CASTÚO-SYSTEM core; that authority stays in the private canonical repository. A passing verification, a merged pull request or green CI is not certification, independent validation or production authorization.

## AI-assisted development

AI tools may draft code, tests, documentation and analysis. A human contributor remains responsible for provenance, licence compatibility, security impact and the contents of the submission. AI tools may not attest identity, prove possession of a private key, approve a change, enrol/revoke a key, sign a human review, merge, publish or decide promotion. An AI-generated recommendation is not independent review evidence.

Every AI-assisted change goes through the same pull request and checks as any other. The exact head SHA and test evidence must be reviewed by a human distinct from the proposer where maker-checker applies. Contributor rules are in [CONTRIBUTING.md](CONTRIBUTING.md#ai-assisted-contributions).

## Decision record

For governed changes, the pull request must retain: proposal and scope; proposer; independent reviewer; decision owner; operator if publication is authorized; exact source SHA; check/run references and outcomes; manifest file count and global SHA-256; artifact digest where applicable; decision and limitations. Do not include private keys, tokens, personal data or confidential identity evidence in the public record.

Branch protection, required reviewers, environments and repository permissions are separate GitHub controls. This document does not claim that those controls are configured or that the current single-maintainer repository can satisfy a two-human quorum.

## Becoming a maintainer

Sustained, high-quality contributions and reviews may lead to an invitation to co-maintain. Any change to this governance is made by pull request to this file.
