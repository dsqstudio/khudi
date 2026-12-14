#!/usr/bin/env python3
"""Count the headings and words in a text file. Replace this with what your layer really does.

Exit codes: 0 done, 1 the file could not be read or written, 2 wrong arguments.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path


def summarise(text: str) -> dict[str, int]:
    """Do the work in a plain function, so that a test can call it."""
    return {"headings": sum(line.startswith("#") for line in text.splitlines()), "words": len(re.findall(r"\w[\w'’-]*", text))}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("--go", action="store_true", help="save the result")
    ap.add_argument("--output", type=Path, help="where to save it (default: this layer's private folder)")
    args = ap.parse_args(argv)
    # `khudi run` sets KHUDI_LAYER_DATA to a folder in the user's brain. Results go there, never into the layer.
    output = args.output or Path(os.environ.get("KHUDI_LAYER_DATA", ".")) / f"{args.file.stem}.json"
    try:
        result = json.dumps(summarise(args.file.read_text(encoding="utf-8")), indent=2)
        if args.go:
            output.write_text(result + "\n", encoding="utf-8")
            print(f"saved {output}", file=sys.stderr)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
