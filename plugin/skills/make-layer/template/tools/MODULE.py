#!/usr/bin/env python3
"""Count the headings and words in a text file. Replace this with what your layer really does.

Exit codes: 0 done, 1 the file could not be read or written, 2 wrong arguments.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def summarise(text: str) -> dict[str, int]:
    """Do the work in a plain function, so that a test can call it."""
    return {"headings": sum(line.startswith("#") for line in text.splitlines()), "words": len(text.split())}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("--go", action="store_true", help="write the result to --output")
    ap.add_argument("--output", type=Path, help="file to write with --go")
    args = ap.parse_args(argv)
    if args.go and not args.output:
        ap.error("--go needs --output")
    try:
        result = json.dumps(summarise(args.file.read_text(encoding="utf-8")), indent=2)
        if args.go:
            args.output.write_text(result + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
