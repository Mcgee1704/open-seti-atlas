"""Measure the original four-process survey against the same archived records."""

import argparse
import csv
import json
from pathlib import Path

from bench import CACHE, DAY
from raw import replay


def verify_events(source, manifest, events):
    """Compare every field in a full batch replay against the archived fourth strip."""
    blocks = sorted({int(k.split("-")[1][1:]) for k in manifest["0045"]["windows"]})
    if blocks != list(range(13, 64)):
        raise ValueError("Expected the complete fourth strip")
    with events.open(newline="") as stream:
        reader = csv.DictReader(stream)
        for b in blocks:
            rows = json.loads((source / f"C26-{b}.json").read_bytes())
            if len(rows) != 192:
                raise ValueError(f"Incomplete block {b}")
            for i, row in enumerate(rows):
                if {k: str(v) for k, v in row.items()} != next(reader, None):
                    raise ValueError(f"Different or missing event in block {b}, row {i}")
        if next(reader, None) is not None:
            raise ValueError("Unmatched archived events")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--source", type=Path, default=CACHE.parent, help="Contains c26/ and block JSON")
    p.add_argument("--verify-events", action="store_true", help="Check all archived CSV rows first")
    p.add_argument("--blocks", type=int, nargs="+", required=True)
    args = p.parse_args()
    replay.BLOCKS = tuple(args.blocks)
    manifest = json.loads((DAY / "samples.json").read_bytes())
    if args.verify_events:
        verify_events(args.source, manifest, DAY / "events.csv")
    sec = replay.replay(manifest, args.source, args.baseline, args.work)
    print(
        json.dumps({"reference_s": sec, "blocks": args.blocks, "spectra": 192 * len(args.blocks)})
    )
