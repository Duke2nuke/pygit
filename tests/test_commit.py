import shutil
import tempfile
import unittest

from pygit import commit, refs, repository, tree


class CommitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        repository.init(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _empty_tree(self):
        return tree.write_tree(self.tmp)

    def test_first_commit_has_no_parent(self):
        tree_sha1 = self._empty_tree()
        sha1 = commit.commit_tree(tree_sha1, "first", repo_root=self.tmp)
        info = commit.read_commit(sha1, self.tmp)
        self.assertIsNone(info["parent"])
        self.assertEqual(info["tree"], tree_sha1)
        self.assertEqual(info["message"], "first")

    def test_second_commit_links_to_parent(self):
        tree_sha1 = self._empty_tree()
        first = commit.commit_tree(tree_sha1, "first", repo_root=self.tmp)
        second = commit.commit_tree(tree_sha1, "second", parent_sha1=first, repo_root=self.tmp)

        info = commit.read_commit(second, self.tmp)
        self.assertEqual(info["parent"], first)

    def test_update_head_moves_branch(self):
        tree_sha1 = self._empty_tree()
        sha1 = commit.commit_tree(tree_sha1, "first", repo_root=self.tmp)
        self.assertIsNone(refs.read_head(self.tmp))  # not updated yet

        refs.update_head(sha1, self.tmp)
        self.assertEqual(refs.read_head(self.tmp), sha1)

    def test_multiline_message_preserved(self):
        tree_sha1 = self._empty_tree()
        message = "summary line\n\nmore detail here"
        sha1 = commit.commit_tree(tree_sha1, message, repo_root=self.tmp)
        info = commit.read_commit(sha1, self.tmp)
        self.assertEqual(info["message"], message)


if __name__ == "__main__":
    unittest.main()
