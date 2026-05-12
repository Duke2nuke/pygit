"""
Command-line entry point.

Subcommands mirror real git's plumbing commands so the behaviour is easy
to sanity-check (`pygit hash-object foo.txt` should print the same sha1
as `git hash-object foo.txt`, etc). Porcelain stuff like `add`/`status`
isn't implemented -- this is the plumbing layer, not a full replacement.
"""

import argparse
import os
import sys

from pygit import commit as commit_mod
from pygit import objects, refs, repository, tree


def cmd_init(args):
    target = args.directory
    try:
        gd = repository.init(target)
    except FileExistsError as e:
        print(str(e), file=sys.stderr)
        return 1
    print(f"initialized empty pygit repository in {gd}")
    return 0


def cmd_hash_object(args):
    repo_root = repository.repo_path_from(".")
    with open(args.file, "rb") as f:
        data = f.read()
    sha1 = objects.hash_object(data, b"blob", repo_root, write=not args.dry_run)
    print(sha1)
    return 0


def cmd_cat_file(args):
    repo_root = repository.repo_path_from(".")
    obj_type, content = objects.read_object(args.sha1, repo_root)

    if args.show_type:
        print(obj_type.decode())
    elif args.show_size:
        print(len(content))
    elif args.pretty:
        if obj_type == b"tree":
            for mode, name, entry_sha1 in tree.read_tree_entries(args.sha1, repo_root):
                kind = "tree" if mode == "40000" else "blob"
                print(f"{mode.zfill(6)} {kind} {entry_sha1}\t{name}")
        else:
            sys.stdout.write(content.decode(errors="replace"))
    else:
        sys.stdout.buffer.write(content)

    return 0


def cmd_write_tree(args):
    repo_root = repository.repo_path_from(".")
    sha1 = tree.write_tree(repo_root)
    print(sha1)
    return 0


def cmd_ls_tree(args):
    repo_root = repository.repo_path_from(".")
    for mode, name, entry_sha1 in tree.read_tree_entries(args.sha1, repo_root):
        kind = "tree" if mode == "40000" else "blob"
        print(f"{mode.zfill(6)} {kind} {entry_sha1}\t{name}")
    return 0


def cmd_commit_tree(args):
    repo_root = repository.repo_path_from(".")
    parent = args.parent or refs.read_head(repo_root)

    sha1 = commit_mod.commit_tree(
        args.tree_sha1,
        args.message,
        parent_sha1=parent,
        repo_root=repo_root,
    )
    print(sha1)

    if args.update_head:
        refs.update_head(sha1, repo_root)

    return 0


def cmd_commit(args):
    """Convenience wrapper: write-tree + commit-tree + move HEAD, in one go."""
    repo_root = repository.repo_path_from(".")

    tree_sha1 = tree.write_tree(repo_root)
    parent = refs.read_head(repo_root)

    sha1 = commit_mod.commit_tree(
        tree_sha1,
        args.message,
        parent_sha1=parent,
        repo_root=repo_root,
    )
    refs.update_head(sha1, repo_root)

    short = sha1[:7]
    branch = refs.current_branch_ref(repo_root).rsplit("/", 1)[-1]
    root_marker = " (root-commit)" if parent is None else ""
    print(f"[{branch}{root_marker} {short}] {args.message}")
    return 0


def cmd_log(args):
    repo_root = repository.repo_path_from(".")
    sha1 = refs.read_head(repo_root)

    if sha1 is None:
        print("fatal: your current branch does not have any commits yet", file=sys.stderr)
        return 1

    while sha1:
        info = commit_mod.read_commit(sha1, repo_root)
        print(f"commit {sha1}")
        print(f"Author: {info.get('author', 'unknown')}")
        print()
        for line in info["message"].splitlines():
            print(f"    {line}")
        print()
        sha1 = info["parent"]

    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="pygit", description="A small, educational git implementation.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create an empty repository")
    p.add_argument("directory", nargs="?", default=".")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("hash-object", help="compute object id for a file (and store it)")
    p.add_argument("file")
    p.add_argument("--dry-run", action="store_true", help="compute the hash without writing to the store")
    p.set_defaults(func=cmd_hash_object)

    p = sub.add_parser("cat-file", help="inspect an object by sha1")
    p.add_argument("sha1")
    group = p.add_mutually_exclusive_group()
    group.add_argument("-t", dest="show_type", action="store_true", help="show object type")
    group.add_argument("-s", dest="show_size", action="store_true", help="show object size")
    group.add_argument("-p", dest="pretty", action="store_true", help="pretty-print contents")
    p.set_defaults(func=cmd_cat_file)

    p = sub.add_parser("write-tree", help="snapshot the working directory into a tree object")
    p.set_defaults(func=cmd_write_tree)

    p = sub.add_parser("ls-tree", help="list the contents of a tree object")
    p.add_argument("sha1")
    p.set_defaults(func=cmd_ls_tree)

    p = sub.add_parser("commit-tree", help="create a commit object from a tree")
    p.add_argument("tree_sha1")
    p.add_argument("-m", dest="message", required=True)
    p.add_argument("-p", dest="parent", default=None, help="parent commit sha1")
    p.add_argument("--update-head", action="store_true", help="move the current branch to the new commit")
    p.set_defaults(func=cmd_commit_tree)

    p = sub.add_parser("commit", help="write-tree + commit-tree + update HEAD")
    p.add_argument("-m", dest="message", required=True)
    p.set_defaults(func=cmd_commit)

    p = sub.add_parser("log", help="show commit history from HEAD")
    p.set_defaults(func=cmd_log)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return args.func(args)
    except repository.NotARepositoryError as e:
        print(f"fatal: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f"fatal: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
