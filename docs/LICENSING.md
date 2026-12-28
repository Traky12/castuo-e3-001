# Licensing, contributions and project-name boundaries

> **DRAFT FOR REVIEW — 28 December 2026.** This document records the current repository evidence and proposed controls. It is not legal advice, a legal opinion, a trademark registration statement, a contributor agreement, or an amendment to any licence. It does not change the existing MIT licence, transfer copyright, grant new rights, or authorize publication of controlled-review material.

**Audit basis:** read-only inspection of `main` at `21c0a9faa49c60b3854bc99627b309e477e4fad9` on 28 December 2026, including `LICENSE`, `pyproject.toml`, `Dockerfile`, `CONTRIBUTING.md`, `CONTRIBUTORS.md`, `GOVERNANCE.md`, public repository metadata and selected historical pull requests.

## 1. Decision for e3bundle: retain MIT

The current decision is to **retain MIT** for e3bundle. No switch to Apache-2.0 or another licence is proposed in this change.

Evidence already present:

| Control | Observed state | Interpretation |
|---|---|---|
| Root `LICENSE` | MIT License; notice says `Copyright (c) 2026 Traky12` | Existing licence; do not replace in this PR |
| GitHub repository metadata | `MIT` | GitHub detects MIT |
| `pyproject.toml` | `license = "MIT"`; `license-files = ["LICENSE"]` | Package metadata already declares MIT |
| `Dockerfile` | `org.opencontainers.image.licenses="MIT"` | OCI label is declared in the build recipe; the published image label has not been inspected in this audit |
| `pyproject.toml` author | `Gregorio J. Jiménez Bodes` | Display name differs from the `Traky12` copyright notice; confirm the intended rights-holder wording with counsel |

The MIT notice is not being changed. A future company formation, assignment, or relicensing decision requires a documented chain of title and advice from a qualified lawyer. Do not infer that a GitHub username, package author field, or contributor listing alone proves legal ownership.

The MIT text in this repository contains no separate trademark policy and no express patent-grant clause. Do not make additional trademark or patent-right claims based solely on the MIT notice.

## 2. Public-repository licence snapshot

This is a **partial public-surface snapshot**, not the complete CASTÚO-SYSTEM portfolio register. It intentionally does not disclose private repository names or private project details. Recheck each repository before relying on this table.

| Public repository | Evidence inspected | Recorded state | Required treatment |
|---|---|---|---|
| `Traky12/castuo-e3-001` | Root `LICENSE`, package metadata, repository metadata | MIT — DECIDED | Retain MIT |
| `Traky12/castuo-offline-field-operations` | Root `LICENSE` | Apache-2.0 | Preserve its independent licence; do not assume it applies to e3bundle |
| `Traky12/castuo-agro-edge` | Root `LICENSE` | “License Pending”; file says all rights reserved until a licence is selected | No open-source grant should be claimed until the rights-holder selects and records a licence |
| `Traky12/castuo-evidence` | Root listing and repository metadata | No root `LICENSE` file found in this inspection | Licence decision and contributor terms remain pending |
| `Traky12/castuo-geo-lab-` | Root listing and repository metadata | No root `LICENSE` file found in this inspection | Licence decision remains pending |
| `Traky12/-traky12-systems-overview` | Repository contents endpoint | Repository reported empty | No content licence can be inferred |
| `Traky12/Traky12` | Root listing and repository metadata | No root `LICENSE` file found in this inspection | Profile text and assets need an explicit rights review |
| `Traky12/n8n` | Archived fork; `LICENSE.md` | Third-party Sustainable Use License text, with additional restrictions for Enterprise files | Keep segregated; do not describe as MIT |
| `Traky12/openclaw` | Archived fork; `LICENSE` | Third-party MIT licence | Keep segregated; preserve upstream notices and do not imply CASTÚO authorship |

A missing or unrecognised GitHub licence field is not itself a licence grant. A repository with no licence file must not be presented as granting public reuse rights. Forks remain subject to their upstream provenance and licence conditions.

## 3. What the e3bundle MIT decision does and does not settle

The existing root MIT file and package metadata are the current licensing basis for this repository. A file-level audit has **not** yet classified every source file, test, schema, synthetic fixture, protocol document, website asset, generated image, dependency, and third-party component.

Until that classification is complete:

- Preserve the existing MIT notice and all upstream copyright/licence notices.
- Do not claim that every external asset, embedded work, third-party excerpt, or dependency is owned by the maintainer.
- Do not add a separate CC BY 4.0 or CC0 grant for protocol text or examples until the rights-holder and scope have been checked.
- Do not remove attribution, upstream notices, or restrictions contained in third-party material.
- Treat the examples as synthetic for evidence/validation purposes; “synthetic” does not, by itself, decide their copyright or reuse terms.

A later file-level map may distinguish software, documentation, protocol text, synthetic examples, and third-party assets. It must not silently narrow or broaden the current licence.

## 4. Project names, marks and attribution

MIT grants copyright permissions for covered material; it does not provide a general licence to use project names or imply endorsement.

For now:

- Use `e3bundle` and `CASTÚO-SYSTEM` only as accurate referential names.
- Do not describe a fork, derivative, package, integration, or contributor as an official CASTÚO-SYSTEM release or partner without written authorization.
- Do not use project logos or visual identity in a way that suggests endorsement.
- Do not claim that a name is a registered trademark unless the relevant registry evidence has been checked and the exact owner/status confirmed.
- Keep trademark ownership, permitted nominative use, logo use, and any future company assignment as separate decisions from the MIT software licence.

A short public trademark/brand-use policy requires a separate rights-holder review before adoption.

## 5. Contributions and provenance

### Existing contributions

`CONTRIBUTORS.md` currently recognises an external contributor. The inspected historical commits in PRs #32, #73 and #80 did not contain a `Signed-off-by:` trailer. This means those commits must **not** be labelled DCO-signed retroactively. It does not, by itself, decide whether the existing submissions were validly licensed under the repository's then-current terms.

No change to the contributor roster, attribution, or historical licence is made here. Before any relicensing or material change to the contribution terms, obtain and retain the relevant contributor confirmations and legal review. Do not infer contributor consent from a merged PR or a row in `CONTRIBUTORS.md`.

### Proposed future mechanism: DCO 1.1, not a copyright-assignment CLA

The preferred option for future contributions is to evaluate the Developer Certificate of Origin (DCO) 1.1 rather than introduce a copyright-assignment CLA. A DCO sign-off is a contributor's certification that they have the right to submit the contribution under the stated open-source licence; it is **not a transfer of copyright to the maintainer**.

**This proposal is not yet in force.** Before activation, the maintainer must approve the policy, obtain legal review, announce an effective date, define treatment of co-authors and bots, add an automated PR check, document remediation for unsigned commits, and ensure the check is required by the protected-branch rules. Do not apply it retroactively.

If adopted, the expected workflow would use `git commit -s` and a `Signed-off-by: Name <email>` trailer for each human-authored contribution/commit within the policy scope. A sign-off must be made only by the human who can truthfully make the DCO certification. An AI tool cannot sign a DCO or establish a human contributor's rights.

Reference: [Developer Certificate of Origin](https://developercertificate.org/) and [Linux Foundation DCO guidance](https://bestpractices.linuxfoundation.org/ip/contribution-mechanisms-dco.html).

## 6. AI-assisted development

The existing `CONTRIBUTING.md` and `GOVERNANCE.md` already require human responsibility, testing, maintainer review, and prohibit AI tools from approving or merging.

Clarification for future governance:

- AI assistance is a tooling/provenance disclosure, not proof of copyright ownership or a rights transfer.
- The human submitting a contribution remains responsible for its provenance, legality, tests, and licence compatibility.
- Do not represent an AI system as a DCO signatory or as the rights-holder.
- A `Co-authored-by` trailer naming a model does not resolve copyright ownership or third-party rights.
- Record material generated/adapted content and its sources where relevant; escalate unresolved ownership questions for legal review.

This section does not decide the legal status of any particular AI-generated material or historical commit.

## 7. REUSE and SPDX status

The package-level `license = "MIT"` field is already present. It does **not** demonstrate file-by-file REUSE compliance.

At the audit revision, no complete REUSE inventory, `REUSE.toml`, `LICENSES/` directory, or successful `reuse lint` result was evidenced. Do not add blanket SPDX declarations to directories before distinguishing maintainer-owned code from contributor-owned material and third-party files.

Proposed acceptance criteria:

1. Inventory all tracked files and classify maintainer-created, contributor-created, generated, third-party, and binary assets.
2. Resolve rights-holder and licence expression for each class; preserve exceptions and notices.
3. Add SPDX headers or a reviewed `REUSE.toml` for files whose licence is actually established.
4. Include the required licence texts under `LICENSES/`.
5. Add `reuse lint` to CI and retain a successful run on the exact PR head SHA.

Reference: [REUSE Specification](https://reuse.software/spec/) and [reuse lint documentation](https://reuse.readthedocs.io/en/latest/man/reuse-lint.html).

## 8. Dependency and container licence inventory

The current `pyproject.toml` declares `cryptography>=50.0.2` as a direct runtime dependency. The resolved transitive dependency graph and licence expressions have not been independently inventoried in this change.

The Dockerfile pins a `python:3.12-slim` base image by digest. A Python package licence scan alone would not cover the OS/base-image components.

Before adding a failing licence gate:

1. Generate a locked, version-specific runtime dependency inventory.
2. Record SPDX licence expressions for direct and transitive dependencies.
3. Generate and inspect an SBOM for the actual container image digest, including base-image components.
4. Have the rights-holder/legal reviewer approve an explicit allowlist and exception process.
5. Add CI checks that fail on unknown or unapproved licences and preserve the reports.

No licence allowlist or complete licence scan is claimed by this draft. A vulnerability/dependency review is not a substitute for a licence-policy decision.

## 9. OCI licence label

`Dockerfile` already declares `org.opencontainers.image.licenses="MIT"`. This confirms the build recipe contains the label; it does **not** prove that the published image has that label or that every base-image layer is MIT-licensed.

Acceptance requires building the candidate image, inspecting its OCI configuration, and recording the exact image digest and label. The label should be understood as the e3bundle application licence only if the SBOM and legal review support that interpretation; do not use it to erase third-party/base-image licence obligations.

## 10. Controlled-review material

The repository describes a controlled-review path while keeping the private CASTÚO-SYSTEM core outside the public scope. This document is not a reviewer agreement.

Before providing controlled or non-public material, obtain legal review and a signed agreement that defines, at minimum: named parties and authorized users; exact material and purpose; access method and duration; confidentiality; permitted copying and storage; prohibition on onward disclosure; handling of personal/third-party data; intellectual property and feedback; permitted publication of findings; deletion/return; incident notification; and applicable law/dispute route.

Do not expose private source, credentials, tenant data, private evidence, or internal infrastructure merely to facilitate a review. No access is granted by this document.

## 11. GitHub Marketplace and releases

`action.yml` exists in the repository. This audit does not establish that the Action is published on GitHub Marketplace or that Marketplace terms have been accepted for a listing.

Do not publish the Action or create a release as part of this licensing work. Keep publication blocked until the existing release/security/advisory gates are independently refreshed and closed for the exact release candidate, and the maintainer separately authorizes publication.

## 12. Decision register

| Item | Current state | Acceptance evidence |
|---|---|---|
| Retain MIT for e3bundle | DECIDED / EXISTING | Root LICENSE, package metadata |
| Clarify copyright notice vs package-author name | PENDING | Rights-holder confirmation and legal review |
| Public cross-repository licence map | PARTIAL | Full owner-approved repository inventory; private details kept in private register |
| Future DCO instead of assignment CLA | PROPOSED / NOT IN FORCE | Maintainer decision, legal review, effective-date notice, automated check |
| Historical external contributor permissions | PENDING REVIEW | Existing submission terms and direct contributor confirmation if needed |
| AI-assisted contribution boundary | DOCUMENTED / REVIEW NEEDED | Human provenance and counsel review for disputed rights |
| Trademark/brand policy | PENDING | Registry/ownership check and approved usage policy |
| REUSE/SPDX | NOT IMPLEMENTED / NOT TESTED | Complete file-level audit and green `reuse lint` |
| Dependency/image licence scan | NOT IMPLEMENTED / NOT TESTED | SBOMs, approved allowlist and CI evidence |
| OCI label | DECLARED / NOT VERIFIED IN IMAGE | Inspection of published candidate image by digest |
| Controlled-review agreement | BLOCKED | Counsel-reviewed agreement and explicit authorization |
| Marketplace publication | NOT AUTHORIZED | Release/security gates and separate owner authorization |

**No merge, release, Marketplace publication, licence change, copyright assignment, contributor re-licensing, or controlled-source disclosure is authorized by this draft.**
