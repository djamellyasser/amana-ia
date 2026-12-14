"""Local terminal interface. Only approved UTF-8 text is written, exclusively."""

import argparse
import json
import os
import sys
from pathlib import Path

from .replay import detector, fixtures
from .review import LABELS, Review, Span, masks

HELP = """This fictional fixture has stored illustrative predictions, not E15 results.
Offsets count Unicode code points from zero, end excluded. Rows start at 1.
add START END LABEL [GROUP]    edit ROW START END LABEL [GROUP]
remove ROW    find STRING    show    hints    labels    preview
policy full|complaint|financial    APPROVE    export    quit
Use the same positive GROUP within a label only for confirmed repeats.
Omit GROUP for distinct entities. Edits replace the entire row.
Full and complaint hide all spans. Financial keeps validated monetary fields.
Inspect the whole original, including any text outside proposed spans."""


def span(args):
    a, b, l, *rest = args
    if len(rest) > 1:
        raise ValueError
    return Span(int(a), int(b), l, int(rest[0]) if rest else None)


def write(review, path):
    payload = review.export().encode("utf-8")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as out:
        out.write(payload)


def show(r):
    print("\nORIGINAL •", len(r.text), "code points\n", r.text, sep="")
    print("\n", r.policy, "APPROVED" if r.approved else "UNAPPROVED")
    for i, s in enumerate(r.spans, 1):
        print(
            i,
            s.start,
            s.end,
            s.label,
            "group",
            s.group,
            "MASK" if masks(r.text, s, r.policy) else "KEEP",
            repr(r.text[s.start : s.end]),
        )


def interact(r, hints, path):
    print(HELP)
    show(r)
    while True:
        line = input("review> ")
        cmd, _, tail = line.partition(" ")
        args = tail.split()
        try:
            if cmd == "quit":
                return
            if cmd == "add":
                r.add(span(args))
            elif cmd == "edit":
                r.edit(int(args[0]) - 1, span(args[1:]))
            elif cmd == "remove" and len(args) == 1:
                r.remove(int(args[0]) - 1)
            elif cmd == "policy":
                r.set_policy(tail)
            elif cmd == "labels":
                print(*sorted(LABELS))
                continue
            elif cmd == "hints":
                for e in hints:
                    print(e["start"], e["end"], e["label"], e["reason"])
                continue
            elif cmd == "find" and tail:
                print(
                    [
                        (i, i + len(tail))
                        for i in range(len(r.text))
                        if r.text.startswith(tail, i)
                    ]
                )
                continue
            elif cmd == "preview":
                print("DRAFT • inspect for leaks")
                # A draft never authorizes the export command.
                print(r.preview())
                continue
            elif line == "APPROVE":
                show(r)
                print("Review this proposed output\n" + r.preview())
                if (
                    input("Checked the entire original and all spans? Type YES > ")
                    == "YES"
                ):
                    r.approve()
            elif line == "export":
                write(r, path)
                print("Protected text saved.")
                return
            elif cmd != "show":
                print(HELP)
                continue
            show(r)
        except (ValueError, IndexError, PermissionError, OSError):
            print(
                "Blocked. Check approval, offsets, overlaps, command and unused output path."
            )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, help="Local JSON with text and predictions")
    p.add_argument("--cohort", choices=["demo", "challenge"], default="demo")
    p.add_argument("--index", type=int, default=0, help="Only index 0 is included")
    p.add_argument("--out", type=Path, default=Path("protected.txt"))
    p.add_argument(
        "--simulate",
        action="store_true",
        help="Fixed fictional smoke test, no file written",
    )
    opt = p.parse_args()
    if opt.simulate and opt.input:
        p.error("Simulation uses only the built-in fixture")
    if not opt.simulate and not (sys.stdin.isatty() and sys.stdout.isatty()):
        p.error("Use a private interactive terminal")
    if opt.input:
        doc = json.loads(opt.input.read_bytes())
        r = Review(doc["text"], doc["predictions"])
        hints = []
        print("Supplied predictions • provenance unverified")
    else:
        if opt.index != 0:
            p.error("Only fictional demo index 0 is included")
        print("Cached fictional fixture predictions • illustrative, not E15 results")
        row, n = fixtures("demo")[0]
        d = detector()
        r = Review(row["text"], d.detect_from_candidates(row["text"], n))
        hints = d.review_queue
        if opt.simulate:
            from .evaluate import simulate

            before = len(r.spans)
            simulate(r)
            r.approve()
            if len(r.spans) <= before or "[CARD_1]" not in r.export():
                raise RuntimeError("Fixture drift")
            print("SIMULATION • missed card added and masked • no file written")
            return
        print(len(hints), "rejected candidate hints available")
    if any(
        ord(c) < 32
        and c not in "\n\t"
        or 127 <= ord(c) <= 159
        or 0x202A <= ord(c) <= 0x202E
        or 0x2066 <= ord(c) <= 0x2069
        for c in r.text
    ):
        raise ValueError("Unsafe terminal control characters")
    interact(r, hints, opt.out)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("Review cancelled.")
    except (KeyError, ValueError, IndexError, TypeError, OSError):
        sys.exit("Unable to open review. Check the input, offsets and document index.")
