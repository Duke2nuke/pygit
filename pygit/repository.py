"""
Repository handling: finding the .pygit directory, laying out the initial
folders, and resolving paths inside it.

This intentionally mirrors git's own directory layout (objects/, refs/heads,
HEAD) but lives under .pygit instead of .git so it never collides with the
real repo this project is developed in.
"""

import os

GIT_DIR_NAME = ".pygit"


class NotARepositoryError(Exception):
    pass


def repo_path_from(start_dir):
    """Walk upward from start_dir looking for a .pygit directory.

    Returns the absolute path to the repo root, or raises if none is found.
    This is the same "search upward" behaviour real git uses so the CLI
    works from any subdirectory of the project.
    """
    current = os.path.abspath(start_dir)
    while True:
        candidate = os.path.join(current, GIT_DIR_NAME)
        if os.path.isdir(candidate):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            raise NotARepositoryError(
                "not a pygit repository (or any parent up to root)"
            )
        current = parent


def git_dir(repo_root):
    return os.path.join(repo_root, GIT_DIR_NAME)


def init(target_dir="."):
    """Create a fresh .pygit directory structure in target_dir.

    Layout:
        .pygit/
            objects/
            refs/
                heads/
            HEAD          -> points at refs/heads/main
    """
    target_dir = os.path.abspath(target_dir)
    gd = os.path.join(target_dir, GIT_DIR_NAME)

    if os.path.isdir(gd):
        raise FileExistsError(f"{GIT_DIR_NAME} already exists in {target_dir}")

    os.makedirs(os.path.join(gd, "objects"))
    os.makedirs(os.path.join(gd, "refs", "heads"))

    with open(os.path.join(gd, "HEAD"), "w") as f:
        f.write("ref: refs/heads/main\n")

    return gd
