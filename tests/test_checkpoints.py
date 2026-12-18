import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.checkpoints import ModelError, verify


class VerifyTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "model.pth"
        self.path.write_bytes(b"weights")
        self.entry = {"size": 7, "sha256": hashlib.sha256(b"weights").hexdigest()}

    def refused(self, code, path, entry):
        with self.assertRaises(ModelError) as caught:
            verify(path, entry)
        self.assertEqual(caught.exception.code, code)

    def test_matching_file_passes(self):
        verify(self.path, self.entry)

    def test_missing_file(self):
        self.refused("missing_model", self.path.with_name("absent.pth"), self.entry)

    def test_wrong_size(self):
        self.refused("wrong_model", self.path, {**self.entry, "size": 8})

    def test_same_size_wrong_hash(self):
        self.path.write_bytes(b"changed")
        self.refused("wrong_model", self.path, self.entry)

    def test_unpinned_pickle(self):
        self.refused("unpinned_model", self.path, {"size": 7})


if __name__ == "__main__":
    unittest.main()
