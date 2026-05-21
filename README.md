# merkle-diff-interview

Test fixtures for the Merkle-tree directory-diff coding interview.

Each test case under `tests/` is a pair of directories (`left/` and `right/`)
representing two checkouts, plus an `expected.json` listing the diff that a
correct implementation should produce.

## Layout

```
tests/
  01-identical/
    left/
    right/
    expected.json
  02-modified-root/
  ...
  13-mixed-everything/
scripts/
  generate.py
```

## `expected.json` format

An array of diff entries, sorted ascending by `(path, kind)`:

```json
[
  { "path": "src/util/strings.ts", "kind": "modified" },
  { "path": "src/util/arrays.ts",  "kind": "added" }
]
```

Where `kind` is one of: `"added" | "removed" | "modified" | "type_changed"`.

Paths are POSIX-style and relative to the test's `left/` or `right/` root.

For directories that exist on only one side, every regular file inside is
reported individually (the doc's preferred semantics). For a path that is a
file on one side and a directory on the other, a single `type_changed` entry
is reported at the diverging path.

`.git/` directories must be ignored by candidate implementations.

Symlinks are modeled as their own node type, separate from files and
directories. A symlink's hash is computed over its **target string** (the
link contents), not the resolved target. Consequences:

- Two symlinks with the same target string are equal.
- Two symlinks with different target strings produce `modified`.
- A symlink on one side and a regular file (or directory) on the other
  produces `type_changed`.

The implementation should not follow symlinks during traversal.

## Generating the fixtures

Most cases are committed verbatim. Three cannot live in git and are produced
locally:

- `tests/10-git-ignored` (contains nested `.git/` directories)
- `tests/12-large-file-changed` (contains a ~5 MiB binary)
- `tests/14-symlinks` (contains symlinks; cross-platform git handling is unreliable)

Run the generator any time to (re)build all cases from scratch:

```bash
python3 scripts/generate.py
```

The script is idempotent: it wipes `tests/<case>/{left,right}` for every case
and rewrites them.

## Test cases

| #  | Name                  | What it exercises                                              |
| -- | --------------------- | -------------------------------------------------------------- |
| 01 | identical             | Equal trees -> empty diff; subtree-hash pruning at every level |
| 02 | modified-root         | Single modified file at the root                               |
| 03 | modified-nested       | Single deeply nested modification with unchanged siblings      |
| 04 | added-file            | One file added on the right                                    |
| 05 | removed-file          | One file removed on the right                                  |
| 06 | added-nested-dir      | New subtree -> every leaf reported as `added`                  |
| 07 | renamed-file          | Same bytes, new name -> `removed` + `added` (no rename magic)  |
| 08 | file-to-dir           | Path is a file on the left, directory on the right             |
| 09 | dir-to-file           | Path is a directory on the left, file on the right             |
| 10 | git-ignored           | `.git/` contents differ wildly, working tree is identical      |
| 11 | empty-dir             | Subdirectory present only on one side                          |
| 12 | large-file-changed    | 5 MiB blob with a single byte flipped                          |
| 13 | mixed-everything      | Combo: modified + added + removed + nested-add + type-change   |
| 14 | symlinks              | Symlink-as-own-type: unchanged, retargeted, symlink->file      |

## Adding a new case

1. Add a `gen_NN_name()` function to `scripts/generate.py` and append it to
   `GENERATORS`.
2. Run `python3 scripts/generate.py`.
3. Add a row to the table above.
4. If the case can't be committed (binaries, nested `.git`, etc.), extend
   `.gitignore` accordingly.
