"""
The object store.

Every git object (blob, tree, commit) is stored the same way:

    sha1("<type> <size>\0<content>") -> zlib(<type> <size>\0<content>)

written to .pygit/objects/<first 2 hex chars>/<remaining 38 hex chars>.

This file only deals with raw bytes in and out of that store. Higher-level
meaning (what a tree entry looks like, what a commit header looks like) is
built on top in tree.py and commit.py.
"""

import hashlib
import os
import zlib

from pygit.repository import git_dir

VALID_TYPES = (b"blob", b"tree", b"commit")


def hash_object(data, obj_type=b"blob", repo_root=".", write=True):
    """Compute the object id for data and optionally write it to the store.

    Returns the 40-char hex sha1, same as `git hash-object`.
    """
    if isinstance(obj_type, str):
        obj_type = obj_type.encode()
    if obj_type not in VALID_TYPES:
        raise ValueError(f"unknown object type: {obj_type!r}")

    header = obj_type + b" " + str(len(data)).encode() + b"\x00"
    full = header + data

    sha1 = hashlib.sha1(full).hexdigest()

    if write:
        _write_raw(repo_root, sha1, full)

    return sha1


def _write_raw(repo_root, sha1, full_content):
    gd = git_dir(repo_root)
    obj_dir = os.path.join(gd, "objects", sha1[:2])
    obj_path = os.path.join(obj_dir, sha1[2:])

    if os.path.exists(obj_path):
        # Object already exists -- content-addressed storage means this is
        # the same content, no need to write again. (This is also why git
        # is naturally deduplicated across commits.)
        return

    os.makedirs(obj_dir, exist_ok=True)
    compressed = zlib.compress(full_content)

    # write to a temp file then rename, so a crash mid-write can't leave a
    # corrupt object behind
    tmp_path = obj_path + ".tmp"
    with open(tmp_path, "wb") as f:
        f.write(compressed)
    os.rename(tmp_path, obj_path)


def read_object(sha1, repo_root="."):
    """Return (type_bytes, content_bytes) for the given object id."""
    gd = git_dir(repo_root)
    obj_path = os.path.join(gd, "objects", sha1[:2], sha1[2:])

    with open(obj_path, "rb") as f:
        raw = zlib.decompress(f.read())

    header_end = raw.index(b"\x00")
    header = raw[:header_end]
    content = raw[header_end + 1:]

    obj_type, _size = header.split(b" ")
    return obj_type, content


def object_exists(sha1, repo_root="."):
    gd = git_dir(repo_root)
    return os.path.exists(os.path.join(gd, "objects", sha1[:2], sha1[2:]))
