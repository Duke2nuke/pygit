"""
Ref handling -- HEAD and refs/heads/<branch>.

Kept deliberately simple: no packed-refs, no symbolic refs other than
HEAD itself. Enough to track "what does the current branch point at"
across commits, which is all `pygit log` and `pygit commit-tree
--update-head` need.
"""

import os

from pygit.repository import git_dir


def _head_path(repo_root):
    return os.path.join(git_dir(repo_root), "HEAD")


def current_branch_ref(repo_root="."):
    """Return the ref path HEAD points at, e.g. 'refs/heads/main'."""
    with open(_head_path(repo_root)) as f:
        content = f.read().strip()

    if content.startswith("ref: "):
        return content[len("ref: "):]

    raise ValueError("detached HEAD is not supported")


def read_head(repo_root="."):
    """Return the sha1 the current branch points at, or None if it has no commits yet."""
    ref = current_branch_ref(repo_root)
    ref_path = os.path.join(git_dir(repo_root), ref)

    if not os.path.exists(ref_path):
        return None

    with open(ref_path) as f:
        return f.read().strip() or None


def update_head(sha1, repo_root="."):
    """Point the current branch at sha1."""
    ref = current_branch_ref(repo_root)
    ref_path = os.path.join(git_dir(repo_root), ref)

    os.makedirs(os.path.dirname(ref_path), exist_ok=True)
    with open(ref_path, "w") as f:
        f.write(sha1 + "\n")
