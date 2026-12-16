"""Append an independently checked weak-line list for a new strip of scans 45–50."""

import argparse
import hashlib
import json
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from pilot import digest
from recheck import audit
from refine import scan_section
from stack import Engine, checked_tasks, geometry

# The only scan geometry tested with these simulated controls.
HEADERS = "9eba92fa3f6ad900ab0e6375aa92f3d7fcc2a322892da202e6e13e3224aaa1dc"
CUTOFF = 3.5504697383066306
FILES = ("review.csv", "off.json")


def validate(meta):
    geom = geometry(meta)
    values = {k: v["header"] for k, v in meta.items()}
    if (
        hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
        != HEADERS
    ):
        raise ValueError("Uncalibrated scan headers. Keep this section pending.")
    checked_tasks(meta)
    return geom


def run(manifest, cache, dest):
    start = time.monotonic()
    key = digest(manifest)
    meta = json.loads(manifest.read_bytes())
    geom = validate(meta)
    if dest.exists():
        record = json.loads((dest / "complete.json").read_bytes())
        if (
            record["manifest"] != key
            or record["cutoff"] != CUTOFF
            or record["sha256"] != {f: digest(dest / f) for f in FILES}
        ):
            raise ValueError("Changed inputs or review files")
        return dict(record, reused=True)

    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp)
        stage = folder / "result"
        stage.mkdir()
        engine = Engine(geom, folder, repeat=True)
        rows = scan_section(meta, cache, geom, engine, CUTOFF, stage / FILES[0], {})
        audit(
            SimpleNamespace(
                manifest=manifest,
                cache=cache,
                list=stage / FILES[0],
                output=stage / FILES[1],
            )
        )
        if digest(manifest) != key:
            raise ValueError("Manifest changed during processing")
        record = {
            "manifest": key,
            "windows": len(rows),
            "cutoff": CUTOFF,
            "flags": sum(bool(row[5]) for row in rows),
            "seconds": time.monotonic() - start,
            "sha256": {f: digest(stage / f) for f in FILES},
        }
        (stage / "complete.json").write_text(
            json.dumps(record, indent=2, allow_nan=False) + "\n"
        )
        stage.rename(dest)
        return dict(record, reused=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "cache", "output"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    print(json.dumps(run(opt.manifest, opt.cache, opt.output)))
