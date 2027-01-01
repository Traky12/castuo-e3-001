import copy
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import recovery as r
import transport as t


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.witness = Ed25519PrivateKey.generate()
        self.proposer = Ed25519PrivateKey.generate()
        self.reviewer = Ed25519PrivateKey.generate()
        self.key = r.test_key()
        self.payload = b"synthetic receipt snapshot"
        self.wire, self.anchor = r.checkpoint(self.payload, key=self.key, scope="synthetic-a",
                                              key_id="backup-key-v2", generation=2, witness=self.witness)
        self.args = dict(latest_sha256=r.digest(t.canonical(self.anchor)), latest_generation=2,
                         scope="synthetic-a", key_id="backup-key-v2", key_state="active", key=self.key,
                         witness_public=self.witness.public_key(), proposer_id="maker",
                         proposer_public=self.proposer.public_key(), reviewer_id="checker",
                         reviewer_public=self.reviewer.public_key(),
                         approval_signature=t._b64(self.reviewer.sign(t.canonical(
                             r.restore_request(self.anchor, "maker", "checker")))))

    def accept(self, wire=None, anchor=None, **kw):
        return r.restore(self.wire if wire is None else wire, self.anchor if anchor is None else anchor,
                         **{**self.args, **kw})

    def test_roundtrip(self):
        self.assertEqual(self.accept(), self.payload)

    def test_both_older_valid_anchor_and_ciphertext_rejected(self):
        old_wire, old_anchor = r.checkpoint(self.payload, key=self.key, scope="synthetic-a",
                                            key_id="backup-key-v2", generation=1, witness=self.witness)
        with self.assertRaises(t.Rejected):
            self.accept(old_wire, old_anchor)

    def test_future_unconfirmed_anchor_rejected(self):
        wire, anchor = r.checkpoint(self.payload, key=self.key, scope="synthetic-a",
                                    key_id="backup-key-v2", generation=3, witness=self.witness)
        with self.assertRaises(t.Rejected):
            self.accept(wire, anchor)

    def test_same_generation_different_backup_rejected(self):
        wire, anchor = r.checkpoint(b"other synthetic payload", key=self.key, scope="synthetic-a",
                                    key_id="backup-key-v2", generation=2, witness=self.witness)
        with self.assertRaises(t.Rejected):
            self.accept(wire, anchor)

    def test_missing_anchor_rejected(self):
        with self.assertRaises(t.Rejected):
            self.accept(latest_sha256=None)

    def test_missing_generation_rejected(self):
        with self.assertRaises(t.Rejected):
            self.accept(latest_generation=None)

    def test_tampered_wire_rejected(self):
        with self.assertRaises(t.Rejected):
            self.accept(self.wire+b" ")

    def test_wrong_scope_rejected(self):
        with self.assertRaises(t.Rejected):
            self.accept(scope="synthetic-b")

    def test_revoked_key_and_retired_key_rejected(self):
        for state in ("revoked", "retired", "unknown"):
            with self.subTest(state=state), self.assertRaises(t.Rejected):
                self.accept(key_state=state)

    def test_rotated_key_id_mismatch_rejected(self):
        with self.assertRaises(t.Rejected):
            self.accept(key_id="backup-key-v3")

    def test_wrong_key_rejected(self):
        with self.assertRaises(t.Rejected):
            self.accept(key=r.test_key())

    def test_wrong_witness_rejected(self):
        with self.assertRaises(t.Rejected):
            self.accept(witness_public=Ed25519PrivateKey.generate().public_key())

    def test_self_review_rejected(self):
        with self.assertRaises(t.Rejected):
            self.accept(reviewer_id="maker")
        with self.assertRaises(t.Rejected):
            self.accept(reviewer_public=self.proposer.public_key())

    def test_witness_cannot_be_checker(self):
        with self.assertRaises(t.Rejected):
            self.accept(reviewer_public=self.witness.public_key())

    def test_approval_missing_or_wrong(self):
        with self.assertRaises(t.Rejected):
            self.accept(approval_signature="")
        with self.assertRaises(t.Rejected):
            self.accept(approval_signature=t._b64(self.proposer.sign(b"not a decision")))

    def test_forged_anchor_even_if_digest_supplied_rejected(self):
        anchor = copy.deepcopy(self.anchor)
        anchor["body"]["payload_sha256"] = "0"*64
        with self.assertRaises(t.Rejected):
            self.accept(anchor=anchor, latest_sha256=r.digest(t.canonical(anchor)))


if __name__ == "__main__":
    unittest.main()
