# e3bundle — verify evidence bundles offline

[![Tests](https://github.com/Traky12/castuo-e3-001/actions/workflows/tests.yml/badge.svg)](https://github.com/Traky12/castuo-e3-001/actions/workflows/tests.yml)
![Python 3.11–3.13](https://img.shields.io/badge/python-3.11%E2%80%933.13-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Status: alpha](https://img.shields.io/badge/status-alpha-orange)

**Detect any change to a folder of evidence files, and check who signed it, without a server.**

`e3bundle` records the SHA-256 of every file in a directory, lets one or more people sign that manifest with Ed25519, and verifies the result offline: changed, missing or added files and forged or stale signatures are reported in a machine-readable JSON report with a clear exit code.

It is part of the E3-001 public protocol of CASTÚO-SYSTEM, but it works on any directory and needs nothing from CASTÚO.

## Why

Test reports, datasets, audit exports and lab results are often shared as plain folders or zips. Months later, nobody can easily show that the files are the ones that were reviewed, or who approved them. Hosted signing services solve this, but add accounts, network access and a third party. `e3bundle` keeps it to one Python file, one dependency (`cryptography`) and plain JSON you can read.

## Install

**Release state — snapshot 2026-12-26.** The latest published GitHub release is [v0.1.3](https://github.com/Traky12/castuo-e3-001/releases/tag/v0.1.3), an alpha prerelease. The 0.1.3 container image is also published to GHCR. **Neither publication contains the Base64-alias correction now present in the main candidate.**

- v0.1.3 is affected by a Base64-alias issue that can let one Ed25519 key appear under non-canonical encodings and satisfy a multi-signature threshold more than once. Do not use v0.1.3 for threshold-sensitive decisions.
- main declares package version 0.1.4 and contains the fix at reviewed baseline commit 21c0a9faa49c60b3854bc99627b309e477e4fad9, but **0.1.4 is not tagged or released**.
- PyPI publication remains blocked. [Run 38088766020](https://github.com/Traky12/castuo-e3-001/actions/runs/38088766020) ended with invalid-publisher; the root cause is **unconfirmed**. Follow the [PyPI release runbook](docs/PYPI-RELEASE-RUNBOOK.es.md); do not repeat blind attempts.
- The public fixed-version metadata for the Base64-alias finding has not been confirmed. The existing GHSA-55pc-7v4h-jf7c reference in the changelog must not automatically be assumed to cover this additional finding.
- The live Pages deployment has not been verified against the 0.1.4 candidate. The repository demo source still documents v0.1.1 example bundles.

**Controlled source evaluation only — not a published installation.** To inspect the corrected candidate, clone the repository and check out the exact baseline commit:

~~~bash
git clone https://github.com/Traky12/castuo-e3-001.git
cd castuo-e3-001
git checkout 21c0a9faa49c60b3854bc99627b309e477e4fad9
python -m venv .venv
. .venv/bin/activate
python -m pip install .
~~~

On Windows PowerShell, activate with .venv\Scripts\Activate.ps1. This is a source-level candidate for controlled evaluation, not a signed release, a supported general installation route, or a production recommendation. Do not use the historical v0.1.3 installation command for multi-signature threshold decisions.

## Try it in your browser

Verify the signed example bundles without installing anything: **[open the browser demo](https://traky12.github.io/castuo-e3-001/)**.

The demo uses the real `v0.1.1` example bundles and performs SHA-256 and Ed25519 verification locally with WebCrypto. You can tamper with the files in eight ways, create and sign your own bundle and verify it later with the CLI, or [verify a bundle folder from your device](https://traky12.github.io/castuo-e3-001/paquete.html) without uploading it (browser limits: 200 files, 50 MiB). On every change, CI checks that the demo gives the same result as the `v0.1.1` CLI (`docs/demo/tests/`) in Chromium, Firefox and WebKit. Data is synthetic; a successful verification does not certify that content is true.

## Run with Docker

The `v0.1.3` alpha image was published by GitHub Actions and attested with SBOM/build provenance. For reproducibility, pin the verified multi-platform image digest:

```bash
docker pull ghcr.io/traky12/e3bundle:0.1.3
docker run --rm -v "$PWD:/data:ro" ghcr.io/traky12/e3bundle@sha256:0b491cf8e37247f4b71089b891ad6d77081398f64c02fc46d88a69818500f994 \
  verify /data/examples/bundles/valid --min-signatures 2 \
  --trusted-keys /data/examples/bundles/trusted-keys.json --format text
```

The image workflow's build-test and publish jobs both passed ([run 38088766046](https://github.com/Traky12/castuo-e3-001/actions/runs/38088766046)). This establishes the container artifact and its release workflow, not independent review, a public fixed-version advisory, or production authorization.

## 30-second demo

![Terminal: the valid bundle verifies with exit code 0; the tampered bundle fails with hash mismatch: data/readings.csv and exit code 1](docs/assets/demo.svg)

The repository ships two signed example bundles: [`valid`](examples/bundles/valid) and [`tampered`](examples/bundles/tampered), which differs by one temperature value in `data/readings.csv`.

```console
$ e3bundle verify examples/bundles/valid --min-signatures 2 --trusted-keys examples/bundles/trusted-keys.json
{ ... "files_verified": 2, "signatures_trusted": 2, "status": "VERIFIED", "findings": [] ... }
$ echo $?
0

$ e3bundle verify examples/bundles/tampered --min-signatures 2 --trusted-keys examples/bundles/trusted-keys.json
{ ... "files_verified": 1, "status": "FAILED", "findings": ["hash mismatch: data/readings.csv"] ... }
$ echo $?
1
```

Both commands run in CI on every change, so this output is checked, not illustrative.

Read the full [dataset-tampering walkthrough in English](docs/tutorial-dataset-tampering.md) or [en español](docs/tutorial-dataset-tampering.es.md) to reproduce signing, trusted-key verification, and the edit/add/delete negative cases from a clean workspace.

For a human-readable summary, add `--format text`:

```console
$ e3bundle verify examples/bundles/valid --min-signatures 2 --trusted-keys examples/bundles/trusted-keys.json --format text
VERIFIED  example-001  files 2/2  signatures 2 trusted / 2 valid
$ e3bundle verify examples/bundles/tampered --min-signatures 2 --trusted-keys examples/bundles/trusted-keys.json --format text
FAILED  example-001  files 1/2  signatures 2 trusted / 2 valid
  - hash mismatch: data/readings.csv
```

JSON remains the default (`--format json`). `--format` changes stdout only:
`--output reports/verification.json` still writes the full JSON verification
report, including limitations, even with `--format text`. Exit codes are
unchanged. Input errors print `ERROR` and its findings in the selected format;
as before, they do not write an output file. Without `--trusted-keys`, the text
summary says `trust not checked` rather than implying signer identity was verified.

The [verify report JSON Schema](schemas/e3bundle-report.schema.json) (draft 2020-12)
describes current JSON output, including all three success statuses, `FAILED`,
and the minimal `ERROR` report (`status`, `findings`, `limitations`).
It validates report structure, not evidence or trust. `bundle_id` is passed
through from the manifest without type validation and is `null` when absent.

`--format text` is available from v0.1.1; `v0.1.0` supports JSON output only.

## Use it on your own files

```bash
e3bundle keygen   --private-key ~/keys/alice.key --signer-id alice        # once per signer
e3bundle manifest my-bundle --bundle-id my-bundle-001                     # hash every file
e3bundle sign     my-bundle --private-key ~/keys/alice.key --signer-id alice --role reviewer
e3bundle verify   my-bundle --min-signatures 1 --trusted-keys trusted.json
```

`trusted.json` maps signer ids to public keys, for example `{"alice": "<public_key_b64 from ~/keys/alice.pub.json>"}`. Keep private keys outside the bundle and outside any repository.

| Exit code | Status | Meaning |
|---|---|---|
| `0` | `VERIFIED` | files unchanged, nothing undeclared, and at least `--min-signatures` (≥ 1) distinct keys **you pinned** with `--trusted-keys` signed this manifest |
| `0` | `VERIFIED_TRUST_NOT_CHECKED` | the same, but without `--trusted-keys`: valid signatures, unknown signers |
| `0` | `VERIFIED_INTEGRITY_ONLY` | files unchanged and nothing undeclared; no signature was required (`--min-signatures 0`) |
| `1` | `FAILED` | see `findings` |
| `2` | `ERROR` | unreadable manifest or invalid input, or `--strict` without `--trusted-keys` and `--min-signatures >= 1` |

Only plain `VERIFIED` says who signed. In CI, add `--strict` so a missing key file or minimum is an error instead of a weaker pass.

What `verify` detects: modified, missing and undeclared files; path traversal and symlinks; forged, stale or duplicate signatures; and non-canonical Base64 encodings of cryptographic fields. Signature thresholds count distinct decoded public keys, not signer IDs or their textual encodings. With `--trusted-keys`, signatures from keys you did not pin are rejected.

## Use it in GitHub Actions

The composite Action source is included in the `v0.1.3` alpha tag, but no versioned Action example is promoted here while PyPI publication and advisory closeout remain pending. For any evaluation, use the full 40-character commit SHA for `v0.1.3` (`3f622a2cfd5cf1826d22d9266b542710d8b0faf1`) and provide an explicit trusted-key set with a positive signature threshold. Do not treat this alpha as independently reviewed or production-authorized.

`trusted-keys` is required and `min-signatures` defaults to `1`; signatures count once per distinct key. To check file hashes only, set `integrity-only: "true"`: the status is then `VERIFIED_INTEGRITY_ONLY`, never `VERIFIED`.

The step writes the JSON report (`report-path`, default `e3bundle-report.json`), adds the findings to the job summary and fails when verification does not pass. Set `fail-on-error: "false"` to keep the job going and branch on the `status` output (`VERIFIED`, `VERIFIED_INTEGRITY_ONLY`, `FAILED` or `ERROR`) instead; GitHub does not expose outputs of a failed step.

## Limits

A `VERIFIED` result means the declared files are unchanged and enough valid signatures cover this exact manifest. It does not mean:

- that the content is true or correct;
- who signed, unless you pin keys with `--trusted-keys`;
- that signers are independent of each other or of the author;
- when something was signed (`signed_at` is self-declared, there is no timestamp authority);
- that keys were not compromised or have not been revoked (there is no revocation list);
- it is not a certification, regulatory compliance assessment or production authorization.

The bundle format `e3.bundle.v1` is **experimental** and may change before `1.0`.

Legal claim boundary and pre-pilot controls: [docs/LEGAL-CLAIM-BOUNDARY.es.md](docs/LEGAL-CLAIM-BOUNDARY.es.md).

## Security

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md). The tool never reads private keys during `verify`, makes no network calls and does not modify the bundle.

## Roadmap (proposed, not committed)

The current critical path is intentionally limited to the transition from alpha to an early beta:

1. **PR-00 — reconcile status and documentation.** Keep this README, STATUS.md, CHANGELOG.md and package metadata consistent without rewriting historical tags.
2. **PR-01 — close 0.1.4.** Re-run the exact-head regression suite, validate wheel/sdist, confirm the applicable public security-advisory metadata, obtain an independent review, and publish only after the release gates pass.
3. **PR-02 — minimum hardening.** Reject duplicate JSON keys, add CLI resource limits, and make --allow-extra warnings explicit in both CLI and JSON reports.
4. **PR-03 — minimum trust lifecycle.** Document out-of-band key enrollment and manual revocation, with a reproducible negative example. This does not claim automatic revocation.
5. **External testing.** Start a small pilot cohort after the release gates are clear. The existing [issue #30](https://github.com/Traky12/castuo-e3-001/issues/30) remains the source of record for the formal five-independent-CLI-reproduction target.

PyPI's invalid-publisher root cause remains unconfirmed; see the [release runbook](docs/PYPI-RELEASE-RUNBOOK.es.md). Do not infer the cause from the error alone or retry without a verified corrective change.

**Post-beta, not on the critical path:** RFC 8785 canonicalization, Sigstore/Cosign, TUF, broader SLSA work, RFC 3161 timestamping, encryption, and CASTÚO IoT/UAV adapters.

Changes are recorded in [CHANGELOG.md](CHANGELOG.md). Contributions, bug reports and *reproduction reports* are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). The [public adoption roadmap](docs/PUBLIC_ADOPTION_PLAN.md) records tester-first milestones and community work.

## Community

Start in 10 minutes, improve the project in an hour, or become an independent E3-001 reviewer: see the contribution levels in [CONTRIBUTING.md](CONTRIBUTING.md). Questions: [SUPPORT.md](SUPPORT.md). Decisions and AI-assisted development: [GOVERNANCE.md](GOVERNANCE.md). Conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Thanks to everyone in [CONTRIBUTORS.md](CONTRIBUTORS.md).

### What we need now

**Tester-gate snapshot — 2026-12-26:** the existing [issue #30](https://github.com/Traky12/castuo-e3-001/issues/30) remains **PAUSED**. No issue carrying the tester-report label was found in the repository at this snapshot; therefore no qualifying independent CLI reproduction is evidenced here. The formal target remains five independent reports.

Do not restart the recruitment gate until the tested release, applicable public security-advisory metadata and matching public demo status have been reconciled. The author's own runs, GitHub Actions, bots and synthetic identities do not count as external testers.

Useful existing contribution tasks (check their current state before starting): [clean-install guide #22](https://github.com/Traky12/castuo-e3-001/issues/22), [trusted-key bootstrap and rotation #24](https://github.com/Traky12/castuo-e3-001/issues/24), [reusable GitHub Actions example #25](https://github.com/Traky12/castuo-e3-001/issues/25), and [threat model #26](https://github.com/Traky12/castuo-e3-001/issues/26). Do not create duplicates.

Every change goes through a pull request with public review and automated tests; changes without context, a test or a reason are not merged. An accepted contribution or a successful reproduction is not a validation, certification or institutional endorsement of the project.

---

## E3-001 protocol

**Signer trust is fail-closed.** `trust/e3-001-trust-store.json` contains no enrolled runner, reviewer or publisher keys yet. External evidence cannot qualify for G2 and a public snapshot cannot pass its publication firewall until those identities and key fingerprints are verified out of band and enrolled through separate reviewed changes. A public key embedded in a snapshot is not, by itself, a trust anchor. The synthetic demo remains `DEMO_VALIDATED` only; this is not production readiness, independent review or certification. See [key lifecycle and revocation policy](docs/KEY-LIFECYCLE.es.md).

`e3bundle` is also the public tooling of the CASTÚO-SYSTEM E3-001 public protocol for controlled independent reproduction. Controlled-review material may be provided under defined review conditions; the private core stays outside the public scope, and a successful reproduction does not validate, certify or promote it. Castuo-system remains the private canonical authority for current technical state and promotion decisions.

**Current state:** external replay pending · signed review 0/2 · promotion `BLOCKED`. The replay harness is not published here, so a clean clone reproduces the verifiers and example bundles, not the complete S-001A replay.

Full protocol, authority boundary, synthetic S-001A demo and history: [docs/E3-001.md](docs/E3-001.md) · [PROTOCOL.md](PROTOCOL.md) · [STATUS.md](STATUS.md).

## License

MIT — see [LICENSE](LICENSE).
