"""
Tree objects.

A tree is a flat-ish list of entries, each one:

    <mode> <name>\0<20 raw bytes of the sha1>

concatenated together with no separators between entries. Subdirectories
are just entries with mode 040000 pointing at another tree object, so
write_tree recurses.

Modes used here:
    100644  regular file
    100755  executable file
    040000  directory (tree)

Symlinks (120000) aren't handled -- out of scope for this project.
"""

import os

from pygit import objects

IGNORED_DIRS = {".pygit", ".git"}


def _mode_for(path):
    if os.path.islink(path):
        raise NotImplementedError("symlinks are not supported")
    if os.access(path, os.X_OK):
        return "100755"
    return "100644"


def write_tree(repo_root=".", start_path=None):
    """Recursively snapshot start_path (default: repo root) into tree objects.

    Returns the sha1 of the top-level tree.
    """
    if start_path is None:
        start_path = repo_root

    entries = []  # (name, mode, sha1) ready to be packed

    for name in sorted(os.listdir(start_path)):
        if name in IGNORED_DIRS:
            continue

        full_path = os.path.join(start_path, name)

        if os.path.isdir(full_path):
            sub_sha1 = write_tree(repo_root, full_path)
            entries.append((name, "40000", sub_sha1))
        else:
            with open(full_path, "rb") as f:
                data = f.read()
            sha1 = objects.hash_object(data, b"blob", repo_root)
            entries.append((name, _mode_for(full_path), sha1))

    return _write_tree_object(entries, repo_root)


def _write_tree_object(entries, repo_root):
    body = b""
    for name, mode, sha1 in entries:
        body += f"{mode} {name}\x00".encode()
        body += bytes.fromhex(sha1)

    return objects.hash_object(body, b"tree", repo_root)


def read_tree_entries(sha1, repo_root="."):
    """Parse a tree object back into a list of (mode, name, sha1) entries."""
    obj_type, content = objects.read_object(sha1, repo_root)
    if obj_type != b"tree":
        raise ValueError(f"object {sha1} is not a tree ({obj_type!r})")

    entries = []
    i = 0
    while i < len(content):
        space = content.index(b" ", i)
        mode = content[i:space].decode()

        null = content.index(b"\x00", space + 1)
        name = content[space + 1:null].decode()

        raw_sha1 = content[null + 1:null + 21]
        entry_sha1 = raw_sha1.hex()

        entries.append((mode, name, entry_sha1))
        i = null + 21

    return entries
