"""Minimal entry point for the standalone Linux BOINC payload."""

import argparse
from pathlib import Path

from atlas.pipeline import analyze


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        analyze(args.input, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"SETI Atlas worker: {error}\n")


if __name__ == "__main__":
    main()
