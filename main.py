#!/usr/bin/env python3
"""One sentence that fixes coding agents.

The program writes exactly one line to ``entry.txt``: a system prompt
instruction for AI coding agents, under 200 characters, aimed at the
broken verification loop -- the agent that declares a fix done from
memory, without ever showing the failure it claims to have fixed.

The line defines "done" as an evidence gate, not a feeling: paste the
output that failed before the fix and passed after it, or the work is
not done. No output, no done. A fix with no before-and-after output
behind it is a claim, however confident it sounds.

Pure Python standard library, deterministic, no network, no randomness,
no clock: every run writes byte-identical output.

Usage:
    python3 main.py [--check] [--out-dir DIR]

    --check    check the line against the competition gate and print its
               size instead of writing a file.
    --out-dir  directory that receives ``entry.txt``. Defaults to the
               ``MAKEFUN_OUTPUT_DIR`` environment variable, else ``/output``
               when it exists, else ``./output``.
"""

import os
import sys

USAGE = "usage: main.py [--check] [--out-dir DIR]"

# The entry: one sentence, one arc. The first half states the evidence
# gate (paste the output that failed before the fix and passed after
# it); the second half states the gate as a rule with no exception
# (no output, no done).
SENTENCE = (
    "Done means pasting the output that failed before your fix and "
    "passed after it \u2014 no output, no done."
)

MAX_LEN = 200


def gate_problems(text):
    """List every way *text* breaks the competition gate ([] means it passes)."""
    if not isinstance(text, str):
        return ["entry is not text"]
    found = []
    if not text.strip():
        found.append("entry is empty or only whitespace")
    if text.strip() != text:
        found.append("entry has leading or trailing whitespace")
    if "\n" in text or "\r" in text:
        found.append("entry spans more than one line")
    if len(text) > MAX_LEN:
        found.append("entry is %d characters, over the %d limit"
                     % (len(text), MAX_LEN))
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        found.append("entry is not valid UTF-8 text")
    return found


def describe(text):
    """Counts about the entry line, for --check output."""
    return {
        "characters": len(text),
        "bytes": len(text.encode("utf-8")),
        "words": len(text.split()),
        "lines": text.count("\n") + 1,
    }


def pick_out_dir(flag):
    """Resolve the output directory: flag, then env, then /output, else ./output."""
    if flag:
        return flag
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        return env_dir
    if os.path.isdir("/output"):
        return "/output"
    return os.path.join(os.getcwd(), "output")


def emit(out_dir):
    """Write the entry line to ``entry.txt`` inside *out_dir*; return its path.

    A path that exists as a plain file is refused instead of failing
    silently or overwriting something that is not a directory.
    """
    if os.path.exists(out_dir) and not os.path.isdir(out_dir):
        raise ValueError("output path %r is a file, not a directory" % out_dir)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(SENTENCE + "\n")
    return path


def confirm(path):
    """Read *path* back and check it holds exactly the validated line.

    A partial write or a stray byte must fail loudly instead of shipping
    a different entry from the one checked above.
    """
    with open(path, "r", encoding="utf-8", newline="") as handle:
        written = handle.read()
    if written != SENTENCE + "\n":
        return ["entry.txt on disk does not match the entry line"]
    return gate_problems(written.rstrip("\n"))


def parse_args(argv):
    """Pick --check / --out-dir out of *argv* by hand; unknown flags error out."""
    check = False
    out_dir = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--check":
            check = True
        elif arg == "--out-dir":
            i += 1
            if i >= len(argv):
                raise SystemExit("error: --out-dir needs a directory")
            out_dir = argv[i]
        elif arg.startswith("--out-dir="):
            out_dir = arg.split("=", 1)[1]
        elif arg in ("-h", "--help"):
            print(USAGE)
            raise SystemExit(0)
        else:
            raise SystemExit("error: unknown argument %r" % arg)
        i += 1
    return check, out_dir


def main(argv=None):
    """Entry point: validate the line, then check it or write it out."""
    check, out_dir = parse_args(
        list(sys.argv[1:] if argv is None else argv))
    bad = gate_problems(SENTENCE)
    if bad:
        for item in bad:
            print("INVALID: " + item, file=sys.stderr)
        return 1
    if check:
        info = describe(SENTENCE)
        print("CHECK OK: %(characters)d characters, %(bytes)d bytes, "
              "%(words)d words, %(lines)d line" % info)
        print("LINE: " + SENTENCE)
        return 0
    path = emit(pick_out_dir(out_dir))
    bad = confirm(path)
    if bad:
        for item in bad:
            print("INVALID: " + item, file=sys.stderr)
        return 1
    print("WROTE %s (%d characters, verified on read-back)"
          % (path, len(SENTENCE)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
