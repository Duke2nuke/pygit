# pygit

A small re-implementation of git's plumbing layer in Python. I built this to
actually understand what's going on under `.git/` instead of just trusting
that it works -- objects, trees, commits, how the hashing ties it all
together.

It uses its own `.pygit/` directory so it never gets confused with the real
`.git/` of whatever repo you're working in.

## What it actually does

- `pygit init` - sets up `.pygit/objects`, `.pygit/refs/heads`, `.pygit/HEAD`
- `pygit hash-object <file>` - hashes + stores a file as a blob, prints the sha1
- `pygit cat-file -t/-s/-p <sha1>` - inspect an object (type, size, or contents)
- `pygit write-tree` - snapshots the current directory into tree objects
- `pygit ls-tree <sha1>` - list a tree's entries
- `pygit commit-tree <tree_sha1> -m "msg" [-p parent_sha1] [--update-head]`
- `pygit commit -m "msg"` - the convenience version: write-tree + commit-tree + move HEAD
- `pygit log` - walk commit history from HEAD back through parents

That's it. No staging area, no branching/merging, no diff, no remotes. This
is the plumbing, not the porcelain. I might come back and add an index +
`status`/`diff` later but for now this covers the object model, which was
the part I actually wanted to understand.

## How objects are stored

Same scheme as real git: take the object type and content, prefix with a
header (`"<type> <size>\0"`), sha1 the whole thing, zlib-compress it, and
write it to `.pygit/objects/<first 2 chars>/<remaining 38 chars>`. Because
the path is derived from the content hash, identical content is
automatically deduplicated -- you never store the same blob twice, even
across commits.

I checked this against real git while building it -- `pygit hash-object`
on a file produces the exact same sha1 as `git hash-object` on the same
file, since the hashing scheme is identical. Tree and commit object formats
are also byte-compatible with git's, though I haven't tried mixing a
`.pygit` and a `.git` directory (no reason to, they're independent).

## Trying it out

```
git clone <this repo>
cd pygit
pip install -e .

mkdir /tmp/playground && cd /tmp/playground
pygit init
echo "hello" > a.txt
pygit hash-object a.txt
TREE=$(pygit write-tree)
COMMIT=$(pygit commit-tree $TREE -m "first commit" --update-head)
pygit log
```

or skip straight to the convenience command:

```
pygit init
echo "hello" > a.txt
pygit commit -m "first commit"
pygit log
```

## Layout

```
pygit/
    repository.py   finding/creating the .pygit directory
    objects.py      the actual object store (hash, zlib, read/write)
    tree.py         tree objects (directory snapshots)
    commit.py       commit objects + parsing
    refs.py         HEAD / refs/heads/<branch>
    cli.py          argparse wiring for all of the above
tests/
    ...             unit tests, some compare output against real git
```

## Notes / things I know are missing

- No index/staging area -- `commit` always snapshots the entire working
  directory, there's no way to stage a subset of changes.
- No branching beyond whatever `refs/heads/<name>` already exists on disk --
  there's no `branch` or `checkout` command yet.
- Symlinks aren't handled in `write-tree` (raises `NotImplementedError`).
- No packfiles, no `gc`, no remotes. Single-machine, uncompressed-history use
  only.

## License

MIT, see `LICENSE`.
