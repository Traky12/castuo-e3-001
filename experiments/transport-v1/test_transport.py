import json
import secrets
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import transport as t


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_bytes(32)
        self.ctx = dict(scope="synthetic-org-a", purpose="evidence", recipient="synthetic-review", key_id="test-key")
        self.payload = b"synthetic-evidence-not-personal"
        self.wire = t.seal(self.payload, key=self.key, context=self.ctx)

    def decode(self, wire=None, key=None, context=None):
        return t.open_envelope(self.wire if wire is None else wire,
                               key=self.key if key is None else key,
                               expected_context=self.ctx if context is None else context)

    def mutate(self, fn):
        data = json.loads(self.wire)
        fn(data)
        return t.canonical(data)

    def test_roundtrip(self):
        self.assertEqual(self.decode()[0], self.payload)
        self.assertNotIn(self.payload, self.wire)

    def test_nonces_differ_in_sample(self):
        wires = [json.loads(t.seal(self.payload,key=self.key,context=self.ctx)) for _ in range(128)]
        self.assertEqual(len({w["nonce"] for w in wires}),128)
        self.assertEqual(len({w["header"]["message_id"] for w in wires}),128)

    def test_wrong_key(self):
        with self.assertRaises(t.Rejected): self.decode(key=secrets.token_bytes(32))

    def test_all_context_fields(self):
        for name in self.ctx:
            with self.subTest(name=name), self.assertRaises(t.Rejected):
                self.decode(context={**self.ctx,name:"different"})

    def test_header_authenticated(self):
        with self.assertRaises(t.Rejected):
            self.decode(self.mutate(lambda d:d["header"].update(message_id="0"*32)))

    def test_ciphertext_modified(self):
        with self.assertRaises(t.Rejected):
            self.decode(self.mutate(lambda d:d.update(ciphertext=("B" if d["ciphertext"][0]=="A" else "A")+d["ciphertext"][1:])))

    def test_nonce_modified(self):
        with self.assertRaises(t.Rejected):
            self.decode(self.mutate(lambda d:d.update(nonce="AAAAAAAAAAAAAAAA")))

    def test_unknown_field(self):
        with self.assertRaises(t.Rejected): self.decode(self.mutate(lambda d:d.update(extra=True)))

    def test_duplicate_fields(self):
        with self.assertRaises(t.Rejected): self.decode(self.wire[:-1]+b',"nonce":"AAAAAAAAAAAAAAAA"}')

    def test_version(self):
        with self.assertRaises(t.Rejected):
            self.decode(self.mutate(lambda d:d["header"].update(format="wrong")))

    def test_noncanonical(self):
        with self.assertRaises(t.Rejected):
            self.decode(self.mutate(lambda d:d.update(nonce=d["nonce"]+"=")))

    def test_size_limits(self):
        with self.assertRaises(t.Rejected): self.decode(b" "*(t.MAX_WIRE+1))
        with self.assertRaises(t.Rejected): t.seal(b"x"*(t.MAX_PAYLOAD+1),key=self.key,context=self.ctx)

    def test_key_size(self):
        with self.assertRaises(t.Rejected): self.decode(key=b"x"*16)

    def test_ledger_reopen_and_resealed(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"receipts.db"
            t.initialize_receipts(path)
            _,header=self.decode()
            t.record_verified_receipt(path,header,"1"*64)
            with self.assertRaises(t.Rejected): t.record_verified_receipt(path,header,"1"*64)
            _,other=self.decode(t.seal(self.payload,key=self.key,context=self.ctx))
            with self.assertRaises(t.Rejected): t.record_verified_receipt(path,other,"1"*64)
            t.record_verified_receipt(path,other,"2"*64)

    def test_missing_and_corrupt_ledger(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"receipts.db"
            _,header=self.decode()
            with self.assertRaises(t.Rejected): t.record_verified_receipt(path,header,"1"*64)
            self.assertFalse(path.exists())
            path.write_bytes(b"invalid sqlite")
            with self.assertRaises(t.Rejected): t.record_verified_receipt(path,header,"1"*64)

    def test_concurrent_replay(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"receipts.db"
            t.initialize_receipts(path)
            _,header=self.decode()
            def attempt():
                try:
                    t.record_verified_receipt(path,header,"1"*64)
                    return True
                except t.Rejected:
                    return False
            with ThreadPoolExecutor(max_workers=8) as pool:
                self.assertEqual(sum(pool.map(lambda _:attempt(), range(16))),1)


if __name__ == "__main__":
    unittest.main()
