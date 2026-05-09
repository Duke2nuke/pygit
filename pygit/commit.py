"""
Commit objects.

A commit is a plain text object (still stored through the same
hash/zlib pipeline as everything else) shaped like:

    tree <sha1>
    parent <sha1>        (zero or more, omitted for the first commit)
    author <name> <email> <unix ts> <tz offset>
    committer <name> <email> <unix ts> <tz offset>

    <message>

This module builds that text and also knows how to read it back, which
is what `pygit log` uses to walk parent links.
"""

import time

from pygit import objects

DEFAULT_TZ_OFFSET = "+0000"


def _format_signature(name, email):
    ts = int(time.time())
    return f"{name} <{email}> {ts} {DEFAULT_TZ_OFFSET}"


def commit_tree(tree_sha1, message, parent_sha1=None, author=None, repo_root="."):
    """Create a commit object pointing at tree_sha1.

    author: (name, email) tuple. Falls back to a generic identity if not
    given, since this layer doesn't read any config file.
    """
    if author is None:
        author = ("pygit user", "pygit@example.com")

    name, email = author
    sig = _format_signature(name, email)

    lines = [f"tree {tree_sha1}"]
    if parent_sha1:
        lines.append(f"parent {parent_sha1}")
    lines.append(f"author {sig}")
    lines.append(f"committer {sig}")
    lines.append("")
    lines.append(message)
    lines.append("")  # trailing newline, matches real git's output

    body = "\n".join(lines).encode()
    return objects.hash_object(body, b"commit", repo_root)


def read_commit(sha1, repo_root="."):
    """Parse a commit object into a dict: tree, parent, author, committer, message."""
    obj_type, content = objects.read_object(sha1, repo_root)
    if obj_type != b"commit":
        raise ValueError(f"object {sha1} is not a commit ({obj_type!r})")

    text = content.decode()
    header_text, _, message = text.partition("\n\n")

    result = {"parent": None, "message": message.rstrip("\n")}
    for line in header_text.split("\n"):
        key, _, value = line.partition(" ")
        if key == "tree":
            result["tree"] = value
        elif key == "parent":
            result["parent"] = value
        elif key == "author":
            result["author"] = value
        elif key == "committer":
            result["committer"] = value

    return result
