#!/usr/bin/env python3
"""Write the pillow's one-line complaint to OUTPUT_DIR/entry.txt.

Deterministic, standard library only. The output directory (default
/output, overridable via the OUTPUT_DIR environment variable) is created
if needed; only its contents are cleared, never the directory itself,
and symlinks inside it are unlinked rather than followed.
"""

import os
import shutil
import stat
import sys

LINE = (
    "You punch me flat, flip me six times for the cool side, drool "
    "through both, then kick me to the floor \u2014 I'm not a pillow, "
    "I'm a reversible swamp."
)


def validate(line):
    """Check the gate rules: 1-160 chars, non-blank, a single sentence."""
    if not 1 <= len(line) <= 160:
        raise ValueError(f"line length {len(line)} outside 1..160")
    if not line.strip():
        raise ValueError("line is only white space")
    if "\n" in line or "\r" in line:
        raise ValueError("line must be a single line")
    # One sentence: exactly one terminal punctuation mark, at the end.
    terminators = [c for c in line if c in ".!?"]
    if len(terminators) != 1 or line[-1] not in ".!?":
        raise ValueError("line must be exactly one sentence")


def clear_contents(directory):
    """Remove everything inside directory without removing directory.

    Symlinks are unlinked, never followed, so a planted link cannot
    trick the cleanup into deleting files outside the output tree.
    """
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        mode = os.lstat(path).st_mode
        if stat.S_ISDIR(mode) and not stat.S_ISLNK(mode):
            shutil.rmtree(path)
        else:
            os.unlink(path)


def main():
    validate(LINE)
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    clear_contents(out_dir)

    entry_path = os.path.join(out_dir, "entry.txt")
    # Atomic write: stage beside the target, fsync, then rename over it,
    # so a crash mid-write can never leave a truncated entry.txt behind.
    tmp_path = os.path.join(out_dir, ".entry.txt.tmp")
    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(LINE + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, entry_path)
    except BaseException:
        if os.path.lexists(tmp_path):
            os.unlink(tmp_path)
        raise

    with open(entry_path, "r", encoding="utf-8") as fh:
        written = fh.read()
    if written != LINE + "\n":
        raise RuntimeError("read-back check failed: entry.txt mismatch")
    return 0


if __name__ == "__main__":
    sys.exit(main())
