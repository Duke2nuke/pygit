import os
import shutil
import subprocess
import sys
import tempfile
import unittest


def run(args, cwd):
    return subprocess.run(
        [sys.executable, "-m", "pygit.cli", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        # tests run against the package on PYTHONPATH, not an installed copy
        repo_src = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.env = dict(os.environ, PYTHONPATH=repo_src)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, args):
        return subprocess.run(
            [sys.executable, "-m", "pygit.cli", *args],
            cwd=self.tmp,
            capture_output=True,
            text=True,
            env=self.env,
        )

    def test_init_creates_pygit_dir(self):
        result = self._run(["init"])
        self.assertEqual(result.returncode, 0)
        self.assertTrue(os.path.isdir(os.path.join(self.tmp, ".pygit")))

    def test_init_twice_fails(self):
        self._run(["init"])
        result = self._run(["init"])
        self.assertNotEqual(result.returncode, 0)

    def test_full_workflow(self):
        self._run(["init"])
        with open(os.path.join(self.tmp, "a.txt"), "w") as f:
            f.write("workflow test\n")

        commit_result = self._run(["commit", "-m", "test commit"])
        self.assertEqual(commit_result.returncode, 0)
        self.assertIn("root-commit", commit_result.stdout)

        log_result = self._run(["log"])
        self.assertIn("test commit", log_result.stdout)
        self.assertIn("commit ", log_result.stdout)

    def test_log_with_no_commits_fails_cleanly(self):
        self._run(["init"])
        result = self._run(["log"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not have any commits", result.stderr)

    def test_outside_repo_fails_cleanly(self):
        result = self._run(["write-tree"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a pygit repository", result.stderr)


if __name__ == "__main__":
    unittest.main()
