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

Standard library only; deterministic; no network, no randomness, no
clock, so repeated runs produce identical bytes.

Run ``python3 main.py`` to write the line, or add ``--check`` to only
validate it and print its size. ``--out-dir DIR`` picks where the file
lands; without it the program looks at ``MAKEFUN_OUTPUT_DIR``, then at
``/output`` when that directory exists, and otherwise writes to
``./output`` next to where it was launched from.
"""

# Standard library only: filesystem paths and the interpreter interface.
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


def _utf8_ok(text):
    """True when *text* encodes as UTF-8; False for surrogates and the like."""
    try:
        text.encode("utf-8")
    except (UnicodeEncodeError, AttributeError, TypeError):
        return False
    return True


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
    if not _utf8_ok(text):
        found.append("entry is not valid UTF-8 text")
    return found


def describe(text):
    """Counts about the entry line, for --check output: chars, bytes, words."""
    raw = text.encode("utf-8")
    return (len(text), len(raw), len(text.split()))


def output_dir(flag):
    """Work out where entry.txt goes: flag wins, then env, then /output, else ./output."""
    for candidate in (flag, os.environ.get("MAKEFUN_OUTPUT_DIR"), "/output"):
        if not candidate:
            continue
        if candidate == "/output" and not os.path.isdir(candidate):
            continue
        return candidate
    return os.path.join(os.getcwd(), "output")


def write_line(out_dir):
    """Write the entry line to ``entry.txt`` inside *out_dir*; return its path.

    A path that exists as a plain file is refused instead of failing
    silently or overwriting something that is not a directory.
    """
    if os.path.isfile(out_dir):
        raise ValueError("output path %r is a file, not a directory" % out_dir)
    path = os.path.join(out_dir, "entry.txt")
    os.makedirs(out_dir, exist_ok=True)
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
        chars, nbytes, words = describe(SENTENCE)
        print("CHECK OK: %d characters, %d bytes, %d words, 1 line"
              % (chars, nbytes, words))
        print("LINE: " + SENTENCE)
        return 0
    path = write_line(output_dir(out_dir))
    bad = confirm(path)
    if bad:
        for item in bad:
            print("INVALID: " + item, file=sys.stderr)
        return 1
    print("WROTE %s (%d characters, verified on read-back)"
          % (path, len(SENTENCE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
