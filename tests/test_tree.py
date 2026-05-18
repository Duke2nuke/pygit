import os
import shutil
import subprocess
import tempfile
import unittest

from pygit import repository, tree


class TreeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        repository.init(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, rel_path, content):
        full = os.path.join(self.tmp, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(content)

    def test_single_file(self):
        self._write("a.txt", "hello\n")
        sha1 = tree.write_tree(self.tmp)
        entries = tree.read_tree_entries(sha1, self.tmp)
        self.assertEqual(len(entries), 1)
        mode, name, _ = entries[0]
        self.assertEqual(name, "a.txt")
        self.assertEqual(mode, "100644")

    def test_nested_directory(self):
        self._write("a.txt", "top level\n")
        self._write("sub/b.txt", "nested\n")
        sha1 = tree.write_tree(self.tmp)
        entries = {name: mode for mode, name, _ in tree.read_tree_entries(sha1, self.tmp)}
        self.assertEqual(entries["a.txt"], "100644")
        self.assertEqual(entries["sub"], "40000")

    def test_matches_real_git_write_tree(self):
        if shutil.which("git") is None:
            self.skipTest("git not available")

        self._write("a.txt", "matching real git\n")
        self._write("sub/b.txt", "still matching\n")

        ours = tree.write_tree(self.tmp)

        # build the same snapshot with real git in a sibling .git dir so we
        # can compare write-tree output directly
        subprocess.run(["git", "init", "-q"], cwd=self.tmp, check=True)
        subprocess.run(
            ["git", "-c", "user.email=t@t.com", "-c", "user.name=t",
             "add", "a.txt", "sub"],
            cwd=self.tmp, check=True,
        )
        theirs = subprocess.run(
            ["git", "write-tree"], cwd=self.tmp, capture_output=True, text=True, check=True
        ).stdout.strip()

        self.assertEqual(ours, theirs)

    def test_entries_sorted_by_name(self):
        self._write("zeta.txt", "z\n")
        self._write("alpha.txt", "a\n")
        sha1 = tree.write_tree(self.tmp)
        names = [name for _, name, _ in tree.read_tree_entries(sha1, self.tmp)]
        self.assertEqual(names, sorted(names))


if __name__ == "__main__":
    unittest.main()
