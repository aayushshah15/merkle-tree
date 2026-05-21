#!/usr/bin/env python3
"""Generate all test fixture directories for the merkle-diff interview.

Each test case lives under tests/<NN-name>/ and contains:
  - left/         the "before" checkout
  - right/        the "after" checkout
  - expected.json the diff entries a correct implementation should return,
                  sorted ascending by path.

Most fixtures are committed to the repo verbatim, but two are regenerated
locally because they don't play nicely with git:

  - 10-git-ignored has nested `.git/` directories
  - 12-large-file-changed contains a ~5 MiB binary
  - 14-symlinks contains symlinks (cross-platform git handling is unreliable)

Run this script any time you want to (re)create everything from scratch.
It is idempotent: it wipes and rebuilds tests/ in place.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"


def write(path: Path, content: bytes | str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        path.write_text(content)
    else:
        path.write_bytes(content)


def write_expected(case_dir: Path, diffs: list[dict]) -> None:
    diffs_sorted = sorted(diffs, key=lambda d: (d["path"], d["kind"]))
    (case_dir / "expected.json").write_text(
        json.dumps(diffs_sorted, indent=2) + "\n"
    )


def case(name: str) -> Path:
    d = TESTS / name
    if d.exists():
        shutil.rmtree(d)
    (d / "left").mkdir(parents=True)
    (d / "right").mkdir(parents=True)
    return d


# ---------------------------------------------------------------------------
# 01 - identical
# ---------------------------------------------------------------------------
def gen_01_identical() -> None:
    d = case("01-identical")
    for side in ("left", "right"):
        write(d / side / "README.md", "hello\n")
        write(d / side / "src" / "a.txt", "alpha\n")
        write(d / side / "src" / "b.txt", "beta\n")
        write(d / side / "docs" / "intro.md", "intro\n")
    write_expected(d, [])


# ---------------------------------------------------------------------------
# 02 - modified file at root
# ---------------------------------------------------------------------------
def gen_02_modified_root() -> None:
    d = case("02-modified-root")
    write(d / "left" / "README.md", "v1\n")
    write(d / "right" / "README.md", "v2\n")
    for side in ("left", "right"):
        write(d / side / "src" / "a.txt", "same\n")
    write_expected(d, [{"path": "README.md", "kind": "modified"}])


# ---------------------------------------------------------------------------
# 03 - modified file deeply nested
# ---------------------------------------------------------------------------
def gen_03_modified_nested() -> None:
    d = case("03-modified-nested")
    for side in ("left", "right"):
        write(d / side / "src" / "index.ts", "export {};\n")
        write(d / side / "src" / "util" / "math" / "add.ts", "export const add = (a,b)=>a+b;\n")
        write(d / side / "docs" / "intro.md", "intro\n")
        write(d / side / "docs" / "guide.md", "guide\n")
    write(d / "left" / "src" / "util" / "strings" / "case.ts",
          "export const upper = (s: string) => s.toUpperCase();\n")
    write(d / "right" / "src" / "util" / "strings" / "case.ts",
          "export const upper = (s: string) => s.toUpperCase(); // tweak\n")
    write_expected(d, [{"path": "src/util/strings/case.ts", "kind": "modified"}])


# ---------------------------------------------------------------------------
# 04 - added file
# ---------------------------------------------------------------------------
def gen_04_added_file() -> None:
    d = case("04-added-file")
    for side in ("left", "right"):
        write(d / side / "src" / "a.txt", "a\n")
        write(d / side / "src" / "b.txt", "b\n")
    write(d / "right" / "src" / "c.txt", "new\n")
    write_expected(d, [{"path": "src/c.txt", "kind": "added"}])


# ---------------------------------------------------------------------------
# 05 - removed file
# ---------------------------------------------------------------------------
def gen_05_removed_file() -> None:
    d = case("05-removed-file")
    for side in ("left", "right"):
        write(d / side / "src" / "a.txt", "a\n")
        write(d / side / "src" / "b.txt", "b\n")
    write(d / "left" / "src" / "c.txt", "gone\n")
    write_expected(d, [{"path": "src/c.txt", "kind": "removed"}])


# ---------------------------------------------------------------------------
# 06 - added nested directory
# ---------------------------------------------------------------------------
def gen_06_added_nested_dir() -> None:
    d = case("06-added-nested-dir")
    for side in ("left", "right"):
        write(d / side / "pkg" / "existing" / "index.ts", "export {};\n")
    write(d / "right" / "pkg" / "new-mod" / "index.ts", "export {};\n")
    write(d / "right" / "pkg" / "new-mod" / "helpers" / "util.ts", "x\n")
    write(d / "right" / "pkg" / "new-mod" / "helpers" / "util.test.ts", "t\n")
    write_expected(d, [
        {"path": "pkg/new-mod/helpers/util.test.ts", "kind": "added"},
        {"path": "pkg/new-mod/helpers/util.ts", "kind": "added"},
        {"path": "pkg/new-mod/index.ts", "kind": "added"},
    ])


# ---------------------------------------------------------------------------
# 07 - renamed file (same content, different name)
# ---------------------------------------------------------------------------
def gen_07_renamed_file() -> None:
    d = case("07-renamed-file")
    same = "same content\n"
    for side in ("left", "right"):
        write(d / side / "README.md", "readme\n")
    write(d / "left" / "notes" / "old-name.md", same)
    write(d / "right" / "notes" / "new-name.md", same)
    write_expected(d, [
        {"path": "notes/new-name.md", "kind": "added"},
        {"path": "notes/old-name.md", "kind": "removed"},
    ])


# ---------------------------------------------------------------------------
# 08 - file changed into directory
# ---------------------------------------------------------------------------
def gen_08_file_to_dir() -> None:
    d = case("08-file-to-dir")
    for side in ("left", "right"):
        write(d / side / "README.md", "readme\n")
    write(d / "left" / "config", "host=localhost\n")
    write(d / "right" / "config" / "host.txt", "localhost\n")
    write(d / "right" / "config" / "port.txt", "5432\n")
    write_expected(d, [{"path": "config", "kind": "type_changed"}])


# ---------------------------------------------------------------------------
# 09 - directory changed into file
# ---------------------------------------------------------------------------
def gen_09_dir_to_file() -> None:
    d = case("09-dir-to-file")
    for side in ("left", "right"):
        write(d / side / "README.md", "readme\n")
    write(d / "left" / "config" / "host.txt", "localhost\n")
    write(d / "left" / "config" / "port.txt", "5432\n")
    write(d / "right" / "config", "host=localhost\n")
    write_expected(d, [{"path": "config", "kind": "type_changed"}])


# ---------------------------------------------------------------------------
# 10 - .git differs, working tree identical
#      NOT committed (nested .git dirs); generated locally.
# ---------------------------------------------------------------------------
def gen_10_git_ignored() -> None:
    d = case("10-git-ignored")
    for side in ("left", "right"):
        write(d / side / "src" / "main.ts", "console.log('same');\n")
        write(d / side / "README.md", "same\n")
    write(d / "left" / ".git" / "HEAD", "ref: refs/heads/main\n")
    write(d / "left" / ".git" / "config", "[core]\n\trepositoryformatversion = 0\n")
    write(d / "left" / ".git" / "objects" / "ab" / "cdef", b"\x00\x01\x02 left blob\n")
    write(d / "right" / ".git" / "HEAD", "ref: refs/heads/feature\n")
    write(d / "right" / ".git" / "config", "[core]\n\trepositoryformatversion = 0\n[remote \"origin\"]\n\turl = git@example.com:x/y.git\n")
    write(d / "right" / ".git" / "objects" / "12" / "3456", b"\xff\xee\xdd right blob\n")
    write_expected(d, [])


# ---------------------------------------------------------------------------
# 11 - empty directory present in one side
#      We include one keepfile so the empty-dir story is deterministic
#      regardless of git's handling of empty dirs.
# ---------------------------------------------------------------------------
def gen_11_empty_dir() -> None:
    d = case("11-empty-dir")
    for side in ("left", "right"):
        write(d / side / "src" / "main.ts", "same\n")
    # right has an extra "build/" dir containing one tiny file so the case
    # behaves identically whether or not git preserves empty dirs.
    write(d / "right" / "build" / "output.txt", "compiled\n")
    write_expected(d, [{"path": "build/output.txt", "kind": "added"}])


# ---------------------------------------------------------------------------
# 12 - large file changed (single byte flip in ~5 MiB blob)
#      NOT committed (binary); generated locally.
# ---------------------------------------------------------------------------
def gen_12_large_file_changed() -> None:
    d = case("12-large-file-changed")
    size = 5 * 1024 * 1024
    for side in ("left", "right"):
        write(d / side / "README.md", "blob test\n")
    blob = bytearray(size)
    write(d / "left" / "blob.bin", bytes(blob))
    blob[size // 2] = 0x01
    write(d / "right" / "blob.bin", bytes(blob))
    write_expected(d, [{"path": "blob.bin", "kind": "modified"}])


# ---------------------------------------------------------------------------
# 13 - mixed: modified + added + removed + nested-add + type-change
# ---------------------------------------------------------------------------
def gen_13_mixed_everything() -> None:
    d = case("13-mixed-everything")
    for side in ("left", "right"):
        write(d / side / "README.md", "shared\n")
        write(d / side / "src" / "index.ts", "export {};\n")
        write(d / side / "src" / "util" / "math.ts", "export const pi = 3.14;\n")
        write(d / side / "docs" / "intro.md", "intro\n")

    write(d / "left" / "src" / "util" / "strings.ts", "export const upper = (s)=>s.toUpperCase();\n")
    write(d / "right" / "src" / "util" / "strings.ts", "export const upper = (s)=>s.toUpperCase(); // v2\n")

    write(d / "right" / "src" / "util" / "arrays.ts", "export const last = (a)=>a[a.length-1];\n")

    write(d / "left" / "src" / "legacy" / "old.ts", "deprecated\n")

    write(d / "right" / "pkg" / "new-mod" / "index.ts", "export {};\n")
    write(d / "right" / "pkg" / "new-mod" / "inner.ts", "inner\n")

    write(d / "left" / "config", "host=localhost\n")
    write(d / "right" / "config" / "host.txt", "localhost\n")
    write(d / "right" / "config" / "port.txt", "5432\n")

    write_expected(d, [
        {"path": "config", "kind": "type_changed"},
        {"path": "pkg/new-mod/index.ts", "kind": "added"},
        {"path": "pkg/new-mod/inner.ts", "kind": "added"},
        {"path": "src/legacy/old.ts", "kind": "removed"},
        {"path": "src/util/arrays.ts", "kind": "added"},
        {"path": "src/util/strings.ts", "kind": "modified"},
    ])


# ---------------------------------------------------------------------------
# 14 - symlinks (option A: symlink is its own node type, hash is over the
#      link target string). NOT committed; generated locally because git's
#      cross-platform symlink handling is unreliable.
#
#      Sub-cases covered in one fixture:
#        - links/same-link    unchanged symlink            -> pruned
#        - links/retargeted   symlink target string differs -> modified
#        - links/was-link     symlink on left, file on right -> type_changed
# ---------------------------------------------------------------------------
def gen_14_symlinks() -> None:
    d = case("14-symlinks")
    for side in ("left", "right"):
        write(d / side / "README.md", "readme\n")
        write(d / side / "a.txt", "alpha\n")
        write(d / side / "b.txt", "beta\n")
        (d / side / "links").mkdir(parents=True, exist_ok=True)
        os.symlink("../README.md", d / side / "links" / "same-link")

    os.symlink("../a.txt", d / "left" / "links" / "retargeted")
    os.symlink("../b.txt", d / "right" / "links" / "retargeted")

    os.symlink("../README.md", d / "left" / "links" / "was-link")
    write(d / "right" / "links" / "was-link", "actual file content\n")

    write_expected(d, [
        {"path": "links/retargeted", "kind": "modified"},
        {"path": "links/was-link", "kind": "type_changed"},
    ])


GENERATORS = [
    gen_01_identical,
    gen_02_modified_root,
    gen_03_modified_nested,
    gen_04_added_file,
    gen_05_removed_file,
    gen_06_added_nested_dir,
    gen_07_renamed_file,
    gen_08_file_to_dir,
    gen_09_dir_to_file,
    gen_10_git_ignored,
    gen_11_empty_dir,
    gen_12_large_file_changed,
    gen_13_mixed_everything,
    gen_14_symlinks,
]


def main() -> None:
    TESTS.mkdir(exist_ok=True)
    for gen in GENERATORS:
        gen()
        print(f"  ok  {gen.__name__}")
    print(f"\nGenerated {len(GENERATORS)} test cases under {TESTS}")


if __name__ == "__main__":
    main()
