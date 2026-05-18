import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest

from pygit import objects, repository


class ObjectStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        repository.init(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_hash_matches_manual_sha1(self):
        data = b"hello world\n"
        expected = hashlib.sha1(b"blob 12\x00" + data).hexdigest()
        actual = objects.hash_object(data, b"blob", self.tmp)
        self.assertEqual(actual, expected)

    def test_round_trip(self):
        data = b"some file contents\n"
        sha1 = objects.hash_object(data, b"blob", self.tmp)
        obj_type, content = objects.read_object(sha1, self.tmp)
        self.assertEqual(obj_type, b"blob")
        self.assertEqual(content, data)

    def test_identical_content_dedupes(self):
        sha1_a = objects.hash_object(b"same", b"blob", self.tmp)
        sha1_b = objects.hash_object(b"same", b"blob", self.tmp)
        self.assertEqual(sha1_a, sha1_b)

    def test_matches_real_git_hash_object(self):
        # skip quietly if git isn't on PATH in whatever environment runs this
        if shutil.which("git") is None:
            self.skipTest("git not available")

        path = os.path.join(self.tmp, "sample.txt")
        with open(path, "w") as f:
            f.write("matching git's hash-object\n")

        with open(path, "rb") as f:
            data = f.read()
        ours = objects.hash_object(data, b"blob", self.tmp, write=False)

        theirs = subprocess.run(
            ["git", "hash-object", path], capture_output=True, text=True, check=True
        ).stdout.strip()

        self.assertEqual(ours, theirs)

    def test_dry_run_does_not_write(self):
        data = b"not actually stored"
        sha1 = objects.hash_object(data, b"blob", self.tmp, write=False)
        self.assertFalse(objects.object_exists(sha1, self.tmp))


if __name__ == "__main__":
    unittest.main()
