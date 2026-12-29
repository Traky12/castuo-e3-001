import base64
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).parents[1]
CLI = ROOT / "scripts" / "e3bundle.py"


def run(*args: object) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True)


class E3BundleTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.bundle = self.root / "bundle"
        (self.bundle / "data").mkdir(parents=True)
        (self.bundle / "data" / "readings.csv").write_text("t,value\n0,21.5\n", encoding="utf-8")
        (self.bundle / "report.txt").write_text("summary\n", encoding="utf-8")
        self.keys = {}
        for signer in ("alice", "bob"):
            key = self.root / f"{signer}.key"
            proc = run("keygen", "--private-key", key, "--signer-id", signer)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.keys[signer] = key
        self.assertEqual(run("manifest", self.bundle, "--bundle-id", "demo-001").returncode, 0)

    def sign(self, signer: str, role: str = "reviewer") -> None:
        proc = run("sign", self.bundle, "--private-key", self.keys[signer], "--signer-id", signer, "--role", role)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def trusted(self, *signers: str) -> Path:
        path = self.root / "trusted.json"
        entries = {}
        for signer in signers:
            public = json.loads(self.keys[signer].with_suffix(".pub.json").read_text(encoding="utf-8"))
            entries[signer] = public["public_key_b64"]
        path.write_text(json.dumps(entries), encoding="utf-8")
        return path

    def verify(self, *extra: object) -> tuple[int, dict]:
        proc = run("verify", self.bundle, *extra)
        return proc.returncode, json.loads(proc.stdout)

    def trust_store(self, *specs: tuple[str, str, str]) -> Path:
        entries = []
        for signer, role, status in specs:
            public = json.loads(
                self.keys[signer].with_suffix(".pub.json").read_text(encoding="utf-8")
            )["public_key_b64"]
            entry = {
                "key_id": f"{role}-{signer}-v1",
                "subject_id": signer,
                "role": role,
                "public_key_b64": public,
                "status": status,
                "approved_by": "independent-test-approver",
                "approval_ref": "synthetic-test-fixture",
            }
            if status == "revoked":
                entry["revocation_ref"] = "synthetic-test-revocation"
                entry["revocation_reason"] = "test fixture"
            entries.append(entry)
        path = self.root / "trust-store.json"
        path.write_text(
            json.dumps({"format": "castuo.e3-001.trust-store.v1", "keys": entries}),
            encoding="utf-8",
        )
        return path


    def assert_failed(self, expected: str, *extra: object) -> None:
        code, report = self.verify(*extra)
        self.assertEqual(code, 1, report)
        self.assertEqual(report["status"], "FAILED")
        self.assertTrue(any(expected in finding for finding in report["findings"]), report["findings"])

    def assert_actionable_error(self, proc, problem, action, json_output=False):
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        output = proc.stdout + proc.stderr
        self.assertNotIn("Traceback", output)
        # Actionable diagnostics must not disclose local absolute paths.
        self.assertNotIn(str(self.root.resolve()), output)
        if json_output:
            self.assertEqual(proc.stderr, "")
            report = json.loads(proc.stdout)
            self.assertEqual(report["status"], "ERROR")
            self.assertEqual(len(report["findings"]), 1)
            message = report["findings"][0]
        else:
            message = proc.stdout if proc.stdout else proc.stderr
        self.assertIn(problem, message)
        self.assertIn(action, message)

    def test_missing_bundle_has_corrective_guidance(self):
        missing = self.root / "missing"
        for command, extra in (("manifest", ("--bundle-id", "demo")),
                               ("sign", ("--private-key", self.keys["alice"], "--signer-id", "alice")),
                               ("verify", ())):
            with self.subTest(command=command):
                self.assert_actionable_error(
                    run(command, missing, *extra), "bundle directory not found",
                    "existing bundle directory", command == "verify",
                )

    def test_missing_manifest_suggests_manifest_command(self):
        (self.bundle / "manifest.json").unlink()
        for command, extra in (("sign", ("--private-key", self.keys["alice"], "--signer-id", "alice")),
                               ("verify", ())):
            with self.subTest(command=command):
                self.assert_actionable_error(
                    run(command, self.bundle, *extra), "manifest.json is missing",
                    "e3bundle manifest", command == "verify",
                )

    def test_invalid_trusted_keys_has_corrective_guidance(self):
        path = self.root / "trusted.json"
        for content in (None, "[]", "null", '"text"', "42", "{broken", '{"alice": 1}'):
            for output_format in ("json", "text"):
                with self.subTest(content=content, output_format=output_format):
                    if content is not None:
                        path.write_text(content, encoding="utf-8")
                    self.assert_actionable_error(
                        run("verify", self.bundle, "--trusted-keys", path, "--format", output_format),
                        "--trusted-keys", "JSON object mapping signer IDs to base64 public keys",
                        output_format == "json",
                    )

    def test_unreadable_signing_key_has_corrective_guidance(self):
        # A directory is unreadable as a key file on all supported platforms,
        # including privileged runners where chmod cannot deny file access.
        for path in (self.root / "missing.key", self.root):
            with self.subTest(path=path):
                self.assert_actionable_error(
                    run("sign", self.bundle, "--private-key", path, "--signer-id", "alice"),
                    "cannot read private key", "check the --private-key path and read permissions",
                )
                self.assertFalse((self.bundle / "signatures.json").exists())

    def test_unsigned_bundle_verifies_integrity_only(self):
        code, report = self.verify()
        self.assertEqual(code, 0, report["findings"])
        self.assertEqual(report["status"], "VERIFIED_INTEGRITY_ONLY")
        self.assertEqual(report["files_verified"], 2)
        self.assertEqual(report["signatures_valid"], 0)

    def test_pinned_keys_with_minimum_zero_are_integrity_only(self):
        self.sign("alice")
        code, report = self.verify("--trusted-keys", self.trusted("alice"))
        self.assertEqual(code, 0, report["findings"])
        self.assertEqual(report["status"], "VERIFIED_INTEGRITY_ONLY")

    def test_threshold_without_pinned_keys_is_trust_not_checked(self):
        self.sign("alice")
        self.sign("bob")
        code, report = self.verify("--min-signatures", 2)
        self.assertEqual(code, 0, report["findings"])
        self.assertEqual(report["status"], "VERIFIED_TRUST_NOT_CHECKED")
        self.assertEqual(report["trust_mode"], "none")

    def test_strict_requires_pinned_keys_and_a_minimum(self):
        self.sign("alice")
        for extra in ((), ("--min-signatures", 1), ("--trusted-keys", self.trusted("alice"))):
            with self.subTest(extra=extra):
                code, report = self.verify("--strict", *extra)
                self.assertEqual(code, 2, report)
                self.assertEqual(report["status"], "ERROR")
                self.assertIn("--strict requires --trusted-keys or --trusted-key-store and --min-signatures >= 1", report["findings"][0])
        code, report = self.verify("--strict", "--min-signatures", 1, "--trusted-keys", self.trusted("alice"))
        self.assertEqual((code, report["status"]), (0, "VERIFIED"), report["findings"])

    def test_two_trusted_signatures_meet_threshold(self):
        self.sign("alice")
        self.sign("bob")
        code, report = self.verify("--min-signatures", 2, "--trusted-keys", self.trusted("alice", "bob"))
        self.assertEqual(code, 0, report["findings"])
        self.assertEqual(report["signatures_trusted"], 2)

    def test_verify_formats_preserve_json_report_and_exit_codes(self):
        self.sign("alice")
        self.sign("bob")
        trusted = self.trusted("alice", "bob")
        for tampered in (False, True):
            with self.subTest(tampered=tampered):
                if tampered:
                    (self.bundle / "data" / "readings.csv").write_text("changed\n", encoding="utf-8")
                args = ("verify", self.bundle, "--min-signatures", 2, "--trusted-keys", trusted)
                default = run(*args)
                explicit = run(*args, "--format", "json")
                report = json.loads(default.stdout)
                self.assertEqual(default.returncode, int(tampered))
                self.assertEqual(explicit.returncode, default.returncode)
                self.assertEqual(explicit.stdout, default.stdout)
                self.assertEqual(default.stdout, json.dumps(report, indent=2, sort_keys=True) + "\n")
                for output_format in ("json", "text"):
                    output = self.root / "reports" / f"{output_format}.json"
                    proc = run(*args, "--format", output_format, "--output", output)
                    self.assertEqual(proc.returncode, default.returncode, proc.stderr)
                    self.assertEqual(proc.stderr, "")
                    self.assertEqual(output.read_text(encoding="utf-8"), default.stdout)
                    if output_format == "json":
                        self.assertEqual(proc.stdout, default.stdout)
                    else:
                        status = "FAILED" if tampered else "VERIFIED"
                        count = 1 if tampered else 2
                        expected = f"{status}  demo-001  files {count}/2  signatures 2 trusted / 2 valid\n"
                        if tampered:
                            expected += "  - hash mismatch: data/readings.csv\n"
                        self.assertEqual(proc.stdout, expected)

    def sign_as(self, key_owner: str, signer_id: str, role: str = "reviewer") -> None:
        proc = run("sign", self.bundle, "--private-key", self.keys[key_owner], "--signer-id", signer_id, "--role", role)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_one_key_cannot_meet_threshold_under_two_pinned_signer_ids(self):
        self.sign_as("alice", "alice", "runner")
        self.sign_as("alice", "bob")
        public = json.loads(self.keys["alice"].with_suffix(".pub.json").read_text(encoding="utf-8"))["public_key_b64"]
        trusted = self.root / "same-key.json"
        trusted.write_text(json.dumps({"alice": public, "bob": public}), encoding="utf-8")
        self.assert_failed("signature threshold not met: 1 < 2", "--min-signatures", 2, "--trusted-keys", trusted)
        _, report = self.verify("--min-signatures", 2, "--trusted-keys", trusted)
        self.assertIn("signatures[1]: duplicate key: bob reuses the key of alice", report["findings"])
        self.assertEqual(report["signatures_valid"], 1)
        self.assertEqual(report["signatures_trusted"], 1)

    def test_one_key_cannot_meet_threshold_without_pinned_keys(self):
        self.sign_as("alice", "alice", "runner")
        self.sign_as("alice", "bob")
        self.assert_failed("signatures[1]: duplicate key: bob reuses the key of alice", "--min-signatures", 2)

    def test_noncanonical_base64_alias_cannot_count_same_key_twice(self):
        self.sign("alice", "runner")
        signatures_path = self.bundle / "signatures.json"
        signatures = json.loads(signatures_path.read_text(encoding="utf-8"))
        first = signatures[0]
        canonical_key = first["public_key_b64"]
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        last_index = alphabet.index(canonical_key[-2])
        alias_key = canonical_key[:-2] + alphabet[last_index | 1] + "="
        self.assertNotEqual(alias_key, canonical_key)
        self.assertEqual(
            base64.b64decode(alias_key, validate=True),
            base64.b64decode(canonical_key, validate=True),
        )

        private_raw = base64.b64decode(
            self.keys["alice"].read_text(encoding="utf-8").strip(),
            validate=True,
        )
        private_key = Ed25519PrivateKey.from_private_bytes(private_raw)
        second = dict(first)
        second["signer_id"] = "bob"
        second["role"] = "reviewer"
        second["public_key_b64"] = alias_key
        payload = {key: value for key, value in second.items() if key != "signature_b64"}
        second["signature_b64"] = base64.b64encode(
            private_key.sign(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8"))
        ).decode("ascii")
        signatures_path.write_text(json.dumps([first, second]), encoding="utf-8")

        trusted = self.root / "same-key-alias.json"
        trusted.write_text(json.dumps({"alice": canonical_key, "bob": alias_key}), encoding="utf-8")
        code, report = self.verify("--min-signatures", 2, "--trusted-keys", trusted)
        self.assertEqual(code, 1, report)
        self.assertEqual(report["status"], "FAILED")
        self.assertIn("signatures[1]: invalid Ed25519 signature", report["findings"])
        self.assertIn("signature threshold not met: 1 < 2", report["findings"])
        self.assertEqual(report["signatures_valid"], 1)
        self.assertEqual(report["signatures_trusted"], 1)

    def test_noncanonical_signature_base64_alias_is_rejected(self):
        self.sign("alice", "runner")
        signatures_path = self.bundle / "signatures.json"
        signatures = json.loads(signatures_path.read_text(encoding="utf-8"))
        record = signatures[0]
        canonical_signature = record["signature_b64"]
        self.assertTrue(canonical_signature.endswith("=="))

        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        last_index = alphabet.index(canonical_signature[-3])
        alias_signature = canonical_signature[:-3] + alphabet[last_index | 1] + "=="
        self.assertNotEqual(alias_signature, canonical_signature)
        self.assertEqual(
            base64.b64decode(alias_signature, validate=True),
            base64.b64decode(canonical_signature, validate=True),
        )

        # These are the same 64 signature bytes. Only the Base64 spelling differs.
        record["signature_b64"] = alias_signature
        signatures_path.write_text(json.dumps(signatures), encoding="utf-8")
        code, report = self.verify(
            "--min-signatures", "1", "--trusted-keys", self.trusted("alice")
        )
        self.assertEqual(code, 1, report)
        self.assertEqual(report["status"], "FAILED")
        self.assertIn("signatures[0]: invalid Ed25519 signature", report["findings"])
        self.assertIn("signature threshold not met: 0 < 1", report["findings"])
        self.assertEqual(report["signatures_valid"], 0)
        self.assertEqual(report["signatures_trusted"], 0)

    def test_text_without_pinned_keys_does_not_claim_trust(self):
        self.sign("alice")
        proc = run("verify", self.bundle, "--min-signatures", 1, "--format", "text")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "VERIFIED_TRUST_NOT_CHECKED  demo-001  files 2/2  signatures trust not checked / 1 valid\n")

    def test_text_lists_all_findings_and_distinguishes_untrusted_keys(self):
        self.sign("alice")
        self.sign("bob")
        args = ("verify", self.bundle, "--min-signatures", 2, "--trusted-keys", self.trusted("alice"))
        report = json.loads(run(*args).stdout)
        proc = run(*args, "--format", "text")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout.splitlines(), [
            "FAILED  demo-001  files 2/2  signatures 1 trusted / 2 valid",
            *[f"  - {finding}" for finding in report["findings"]],
        ])

    def test_input_error_in_both_formats_preserves_exit_and_output_behavior(self):
        (self.bundle / "manifest.json").write_text("{not json", encoding="utf-8")
        default = run("verify", self.bundle)
        report = json.loads(default.stdout)
        for output_format in ("json", "text"):
            with self.subTest(output_format=output_format):
                output = self.root / "error.json"
                proc = run("verify", self.bundle, "--format", output_format, "--output", output)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stderr, "")
                # Input errors did not write --output before this change.
                self.assertFalse(output.exists())
                expected = default.stdout if output_format == "json" else (
                    "ERROR\n" + "".join(f"  - {finding}\n" for finding in report["findings"])
                )
                self.assertEqual(proc.stdout, expected)

    def test_invalid_output_format_is_a_usage_error(self):
        proc = run("verify", self.bundle, "--format", "yaml")
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertIn("invalid choice", proc.stderr)

    def test_modified_file_is_detected(self):
        (self.bundle / "data" / "readings.csv").write_text("t,value\n0,99.9\n", encoding="utf-8")
        self.assert_failed("hash mismatch: data/readings.csv")

    def test_missing_file_is_detected(self):
        (self.bundle / "report.txt").unlink()
        self.assert_failed("missing file: report.txt")

    def test_undeclared_file_is_detected_unless_allowed(self):
        (self.bundle / "extra.bin").write_bytes(b"\x00")
        self.assert_failed("undeclared file: extra.bin")
        code, _ = self.verify("--allow-extra")
        self.assertEqual(code, 0)

    def test_manifest_edited_after_signing_invalidates_signature(self):
        self.sign("alice")
        manifest = json.loads((self.bundle / "manifest.json").read_text(encoding="utf-8"))
        manifest["bundle_id"] = "demo-edited"
        (self.bundle / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.assert_failed("does not match the manifest", "--min-signatures", 1)

    def test_forged_signature_is_detected(self):
        self.sign("alice")
        signatures = json.loads((self.bundle / "signatures.json").read_text(encoding="utf-8"))
        signatures[0]["role"] = "auditor"
        (self.bundle / "signatures.json").write_text(json.dumps(signatures), encoding="utf-8")
        self.assert_failed("signatures[0]: invalid Ed25519 signature", "--min-signatures", 1)

    def test_untrusted_key_does_not_count(self):
        self.sign("alice")
        self.sign("bob")
        self.assert_failed("signature threshold not met: 1 < 2", "--min-signatures", 2, "--trusted-keys", self.trusted("alice"))

    def test_duplicate_signer_counts_once(self):
        self.sign("alice")
        self.sign("alice")
        self.assert_failed("duplicate signer: alice", "--min-signatures", 2)

    def test_path_traversal_in_manifest_is_rejected(self):
        manifest = json.loads((self.bundle / "manifest.json").read_text(encoding="utf-8"))
        manifest["files"].append({"path": "../outside.txt", "sha256": "sha256:" + "0" * 64})
        (self.bundle / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.assert_failed("unsafe path: ../outside.txt")

    def test_unreadable_manifest_exits_2(self):
        (self.bundle / "manifest.json").write_text("{not json", encoding="utf-8")
        code, report = self.verify()
        self.assertEqual(code, 2)
        self.assertEqual(report["status"], "ERROR")

    def test_corrupt_signatures_json_is_failed_without_crashing(self):
        self.sign("alice")
        (self.bundle / "signatures.json").write_text('[{"signer_id":', encoding="utf-8")
        proc = run("verify", self.bundle, "--min-signatures", 1)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], "FAILED")
        self.assertTrue(
            any("cannot read signatures.json" in finding for finding in report["findings"]),
            report["findings"],
        )

    def test_non_utf8_manifest_is_an_input_error(self):
        (self.bundle / "manifest.json").write_bytes(b'{"format":"e3.bundle.v1","files":\xff}')
        proc = run("verify", self.bundle)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], "ERROR")
        self.assertTrue(
            any("cannot read manifest.json" in finding for finding in report["findings"]),
            report["findings"],
        )

    def test_private_key_is_not_written_into_bundle(self):
        self.sign("alice")
        names = {path.name for path in self.bundle.rglob("*")}
        self.assertNotIn("alice.key", names)
        self.assertNotIn("PRIVATE", (self.bundle / "signatures.json").read_text(encoding="utf-8"))

    def test_symlinked_file_is_rejected(self):
        target = self.root / "outside.txt"
        target.write_text("summary\n", encoding="utf-8")
        (self.bundle / "report.txt").unlink()
        try:
            (self.bundle / "report.txt").symlink_to(target)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        self.assert_failed("symlink not allowed: report.txt")

    def test_extra_symlink_is_rejected_even_when_extra_files_are_allowed(self):
        target = self.root / "extra-target.txt"
        target.write_text("outside bundle\n", encoding="utf-8")
        link = self.bundle / "extra-link.txt"
        try:
            link.symlink_to(target)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        code, report = self.verify("--allow-extra")
        self.assertEqual(code, 1, report)
        self.assertTrue(
            any(
                "symlinks are not allowed in a bundle: extra-link.txt" in x
                for x in report["findings"]
            ),
            report["findings"],
        )

    def test_symlinked_reserved_metadata_is_rejected_before_reading(self):
        manifest_path = self.bundle / "manifest.json"
        external_manifest = self.root / "outside-manifest.json"
        external_manifest.write_bytes(manifest_path.read_bytes())
        manifest_path.unlink()
        try:
            manifest_path.symlink_to(external_manifest)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        proc = run("verify", self.bundle)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], "ERROR")
        self.assertIn(
            "symlinks are not allowed in a bundle: manifest.json",
            report["findings"],
        )

        manifest_path.unlink()
        manifest_path.write_bytes(external_manifest.read_bytes())
        self.sign("alice")
        signatures_path = self.bundle / "signatures.json"
        external_signatures = self.root / "outside-signatures.json"
        external_signatures.write_bytes(signatures_path.read_bytes())
        signatures_path.unlink()
        signatures_path.symlink_to(external_signatures)
        proc = run("verify", self.bundle, "--min-signatures", 1)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], "ERROR")
        self.assertIn(
            "symlinks are not allowed in a bundle: signatures.json",
            report["findings"],
        )

    def test_symlinked_bundle_root_is_rejected(self):
        alias = self.root / "bundle-alias"
        try:
            alias.symlink_to(self.bundle, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"directory symlinks unavailable: {exc}")
        proc = run("verify", alias)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], "ERROR")
        self.assertIn("bundle directory must not be a symlink", report["findings"])

    def test_manifest_refuses_to_overwrite_signed_bundle(self):
        self.sign("alice")
        proc = run("manifest", self.bundle, "--bundle-id", "demo-002")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("would invalidate", proc.stderr)

    def test_negative_min_signatures_is_an_input_error(self):
        for output_format in ("json", "text"):
            with self.subTest(output_format=output_format):
                proc = run(
                    "verify", self.bundle, "--min-signatures", -1,
                    "--format", output_format,
                )
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stderr, "")
                if output_format == "json":
                    report = json.loads(proc.stdout)
                    self.assertEqual(report["status"], "ERROR")
                    self.assertTrue(
                        any("--min-signatures must be >= 0" in x for x in report["findings"]),
                        report["findings"],
                    )
                else:
                    self.assertEqual(
                        proc.stdout,
                        "ERROR\n  - --min-signatures must be >= 0\n",
                    )

    def test_noncanonical_manifest_paths_are_rejected(self):
        unsafe_paths = (
            "./report.txt",
            "data//readings.csv",
            "data/./readings.csv",
            "report.txt/",
            "./manifest.json",
            "\x00bad",
        )
        manifest_path = self.bundle / "manifest.json"
        for unsafe_path in unsafe_paths:
            with self.subTest(path=unsafe_path):
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                manifest["files"][0]["path"] = unsafe_path
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                self.assert_failed(f"unsafe path: {unsafe_path}")

    def test_output_inside_bundle_is_rejected_without_mutating_bundle(self):
        output = self.bundle / "verification.json"
        before = {
            path.relative_to(self.bundle).as_posix(): path.read_bytes()
            for path in self.bundle.rglob("*")
            if path.is_file()
        }
        proc = run("verify", self.bundle, "--output", output)
        self.assertEqual(proc.returncode, 2)
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], "ERROR")
        self.assertTrue(
            any(
                "--output must be outside the bundle directory" in x
                for x in report["findings"]
            ),
            report["findings"],
        )
        self.assertFalse(output.exists())
        after = {
            path.relative_to(self.bundle).as_posix(): path.read_bytes()
            for path in self.bundle.rglob("*")
            if path.is_file()
        }
        self.assertEqual(before, after)


    def test_trust_store_role_quorum_verifies_distinct_roles(self):
        self.sign("alice", "reviewer")
        self.sign("bob", "runner")
        store = self.trust_store(("alice", "reviewer", "trusted"), ("bob", "runner", "trusted"))
        code, report = self.verify(
            "--min-signatures", 2,
            "--trusted-key-store", store,
            "--require-role", "reviewer=1",
            "--require-role", "runner=1",
            "--strict",
        )
        self.assertEqual((code, report["status"]), (0, "VERIFIED"), report["findings"])
        self.assertEqual(report["trust_source"], "trust_store")
        self.assertEqual(report["trust_store_format"], "castuo.e3-001.trust-store.v1")
        self.assertEqual(report["signatures_trusted"], 2)
        self.assertEqual(report["signatures_by_role"], {"publisher": 0, "reviewer": 1, "runner": 1})
        self.assertEqual(report["required_role_signatures"], {"reviewer": 1, "runner": 1})
        self.assertEqual(len(report["trusted_key_ids"]), 2)

    def test_two_runners_cannot_satisfy_reviewer_quorum(self):
        self.sign("alice", "runner")
        self.sign("bob", "runner")
        store = self.trust_store(("alice", "runner", "trusted"), ("bob", "runner", "trusted"))
        code, report = self.verify(
            "--min-signatures", 2,
            "--trusted-key-store", store,
            "--require-role", "reviewer=1",
            "--strict",
        )
        self.assertEqual(code, 1, report)
        self.assertEqual(report["status"], "FAILED")
        self.assertIn("role signature threshold not met: reviewer 0 < 1", report["findings"])

    def test_revoked_trust_store_key_does_not_count(self):
        self.sign("alice", "reviewer")
        store = self.trust_store(("alice", "reviewer", "revoked"))
        code, report = self.verify(
            "--min-signatures", 1, "--trusted-key-store", store, "--strict"
        )
        self.assertEqual(code, 1, report)
        self.assertEqual(report["signatures_trusted"], 0)
        self.assertTrue(any("used revoked key reviewer-alice-v1" in item for item in report["findings"]))

    def test_trust_store_rejects_role_mismatch(self):
        self.sign("alice", "runner")
        store = self.trust_store(("alice", "reviewer", "trusted"))
        code, report = self.verify(
            "--min-signatures", 1, "--trusted-key-store", store, "--strict"
        )
        self.assertEqual(code, 1, report)
        self.assertTrue(any("not trusted for role 'runner'" in item for item in report["findings"]))

    def test_trust_store_rejects_unknown_signer_identity(self):
        self.sign_as("alice", "unregistered-runner", "runner")
        store = self.trust_store(("alice", "runner", "trusted"))
        code, report = self.verify(
            "--min-signatures", 1, "--trusted-key-store", store, "--strict"
        )
        self.assertEqual(code, 1, report)
        self.assertTrue(any("unregistered-runner is not enrolled" in item for item in report["findings"]))

    def test_trust_store_rejects_duplicate_key_ids(self):
        self.sign("alice", "reviewer")
        store = self.trust_store(("alice", "reviewer", "trusted"))
        data = json.loads(store.read_text(encoding="utf-8"))
        data["keys"].append(dict(data["keys"][0]))
        store.write_text(json.dumps(data), encoding="utf-8")
        proc = run(
            "verify", self.bundle, "--min-signatures", 1,
            "--trusted-key-store", store, "--strict",
        )
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], "ERROR")
        self.assertIn("duplicate key_id", report["findings"][0])

    def test_trust_store_rejects_noncanonical_base64(self):
        self.sign("alice", "reviewer")
        store = self.trust_store(("alice", "reviewer", "trusted"))
        data = json.loads(store.read_text(encoding="utf-8"))
        public_key = data["keys"][0]["public_key_b64"]
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        last_index = alphabet.index(public_key[-2])
        data["keys"][0]["public_key_b64"] = (
            public_key[:-2] + alphabet[last_index | 1] + "="
        )
        store.write_text(json.dumps(data), encoding="utf-8")
        proc = run(
            "verify", self.bundle, "--min-signatures", 1,
            "--trusted-key-store", store, "--strict",
        )
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], "ERROR")
        self.assertIn("canonical Ed25519 Base64", report["findings"][0])

    def test_require_role_requires_versioned_trust_store(self):
        proc = run("verify", self.bundle, "--require-role", "reviewer=1")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("--require-role requires --trusted-key-store", json.loads(proc.stdout)["findings"][0])

    def test_trusted_key_sources_are_mutually_exclusive(self):
        legacy = self.trusted("alice")
        proc = run(
            "verify", self.bundle,
            "--trusted-keys", legacy,
            "--trusted-key-store", self.root / "trust-store.json",
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("not allowed with argument", proc.stderr)

    def test_trust_store_rejects_duplicate_json_object_keys(self):
        self.sign("alice", "reviewer")
        store = self.root / "duplicate.json"
        store.write_text(
            '{"format":"castuo.e3-001.trust-store.v1",'
            '"format":"castuo.e3-001.trust-store.v1","keys":[]}',
            encoding="utf-8",
        )
        proc = run(
            "verify", self.bundle, "--min-signatures", 1,
            "--trusted-key-store", store, "--strict",
        )
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("without duplicate keys", json.loads(proc.stdout)["findings"][0])

if __name__ == "__main__":
    unittest.main()
