# e3bundle v0.1.3 — bounded reproduction kit

**Status:** alpha source evaluation · synthetic fixtures · not an independent E3-001 reproduction  
**Pinned source:** tag `v0.1.3`  
**Commit:** `3f622a2cfd5cf1826d22d9266b542710d8b0faf1`  
**Python:** 3.11 or newer  
**License:** MIT

## 1. What this kit does and does not reproduce

This kit lets a reviewer reproduce the public CLI's bounded integrity/signature-policy path against the synthetic fixtures shipped in the `v0.1.3` tag. It also provides a small create/sign/verify/tamper exercise.

It does **not** reproduce the complete S-001A protocol replay. The full replay harness is not published in this repository. It does not validate field data, prove content truth, establish a signer's real-world identity, demonstrate reviewer independence, certify compliance, or authorize production use.

The example trusted-key file is a test fixture. It is not an external identity register and does not establish that the keys belong to real people or organizations.

## 2. Evidence anchor

| Item | Observed value |
|---|---|
| Release | [GitHub alpha prerelease v0.1.3](https://github.com/Traky12/castuo-e3-001/releases/tag/v0.1.3) |
| Tag target | `3f622a2cfd5cf1826d22d9266b542710d8b0faf1` |
| GitHub commit signature API | `verified=true`, reason `valid` |
| Tag form | Lightweight tag (the tag ref points directly to a commit); no separate signed tag object |
| Historical test workflow | [Run 38079792715](https://github.com/Traky12/castuo-e3-001/actions/runs/38079792715), completed successfully |
| Historical matrix | Python 3.11, 3.12 and 3.13; Ubuntu, Windows and macOS jobs shown as successful in that run |
| Release assets | No binary assets attached to the GitHub release |
| Global source manifest | `SHA256SUMS.json` is absent from the v0.1.3 tag; do not claim a source-tree aggregate for this tag |

The commit signature and the successful CI run are evidence about this exact source commit. They do not prove a reproducible build, a signed release archive, an independently reviewed release, or the state of current `main`.

**Distribution rule:** evaluate from the pinned source tag. Do not describe this as a one-step PyPI/pipx installation or as a production installer.

## 3. Five-minute source evaluation

Run in Bash, Git Bash, WSL or a POSIX shell. Use a disposable working directory.

```bash
git clone --branch v0.1.3 --depth 1 https://github.com/Traky12/castuo-e3-001.git
cd castuo-e3-001

git rev-parse HEAD
# Expected:
# 3f622a2cfd5cf1826d22d9266b542710d8b0faf1

python -m venv .venv
. .venv/bin/activate
python -m pip install .
```

On Windows PowerShell, activate with:

```powershell
.venv\Scripts\Activate.ps1
```

The command installs the package from the checked-out source tree; it does not fetch a published PyPI package.

## 4. Fixed synthetic vectors: valid then tampered

Verify the valid fixture:

```bash
e3bundle verify examples/bundles/valid \
  --min-signatures 2 \
  --trusted-keys examples/bundles/trusted-keys.json \
  --format text
echo $?
```

Expected stdout:

```text
VERIFIED  example-001  files 2/2  signatures 2 trusted / 2 valid
```

Expected exit code: `0`.

Now verify the deliberately altered fixture:

```bash
e3bundle verify examples/bundles/tampered \
  --min-signatures 2 \
  --trusted-keys examples/bundles/trusted-keys.json \
  --format text
echo $?
```

Expected stdout:

```text
FAILED  example-001  files 1/2  signatures 2 trusted / 2 valid
  - hash mismatch: data/readings.csv
```

Expected exit code: `1`.

Fixed vector digests declared by the fixture manifest:

| Path | Expected SHA-256 |
|---|---|
| `data/readings.csv` | `b34bf28a4614d0955cdab28a04207d5c5db90c60486024c7ed5d1ad7a59db76e` |
| `report.md` | `f8ced45800759e28c7689e56e0a365a60c64e79b1eae4af38d2c1f2cef046e71` |

The altered `data/readings.csv` fixture currently hashes to `29ea51ba962913af263bd70f78ebb266307cf3358478a43c13161fd9faff0f81`, which differs from the declared digest. This value is an audit calculation over the public fixture bytes, not a result of an independent reproduction report.

## 5. Create, sign, verify and tamper with a disposable bundle

This optional exercise creates a new local key pair and a new bundle. Keep the private key outside Git and outside the bundle. Do not upload it.

```bash
mkdir -p keys bundle
printf 'timestamp,value\n0,21.5\n' > bundle/readings.csv

e3bundle keygen --private-key keys/alice.key --signer-id alice
e3bundle manifest bundle --bundle-id quickstart-001
e3bundle sign bundle --private-key keys/alice.key --signer-id alice --role reviewer

python -c "import json; k=json.load(open('keys/alice.pub.json')); json.dump({k['signer_id']: k['public_key_b64']}, open('trusted.json','w'))"

e3bundle verify bundle --min-signatures 1 --trusted-keys trusted.json
```

Acceptance condition for the first verification: JSON stdout contains `"status": "VERIFIED"`; process exit code is `0`.

Modify a declared data file and verify again:

```bash
printf 'timestamp,value\n0,99.9\n' > bundle/readings.csv
e3bundle verify bundle --min-signatures 1 --trusted-keys trusted.json
```

Acceptance condition for the second verification: JSON stdout contains `"status": "FAILED"` and a hash-mismatch finding for `readings.csv`; process exit code is `1`.

Remove the disposable directory when finished. Do not commit `keys/alice.key`, `trusted.json`, generated reports or local data.

## 6. Interpretation boundary

- `VERIFIED` means the declared files match the manifest and the configured signature policy is satisfied against the trusted public keys supplied to this invocation.
- It does not prove that the underlying observation is true or was collected correctly.
- It does not independently confirm the real-world identity, role, independence or authorization of a signer.
- The fixture trusted keys are not a production trust store.
- The signature threshold counts cryptographic keys according to the implementation; it is not a social independence check.
- No field activity, external reviewer or institutional endorsement is implied.

## 7. Reproduction record

Use [the report template](REPRODUCTION-REPORT-TEMPLATE.md) to record the exact commit, operating system, Python version, commands, exit codes, output, discrepancies and reviewer conflict-of-interest declaration.

A third-party reproduction is only counted after a real external reviewer submits a report and the maintainer accepts it under the project's review process. This document and its author are not an independent reproduction.

## 8. Current boundaries

- Release: alpha `v0.1.3`.
- Current public `main`: separate from the pinned release tag.
- Browser demo: synthetic v0.1.1 examples; not the same CLI build.
- Complete E3-001/S-001A external replay: **PENDING / NOT DEMONSTRATED**.
- Independent signed reviews: **PENDING**.
- Production, field validation and certification: **NOT CLAIMED**.
