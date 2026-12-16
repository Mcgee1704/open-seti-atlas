"""Replay a four-process blc26 search in a clean directory, including process startup."""

import argparse
import json
import multiprocessing
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parents[1] / "discovery/followups/2026-12-13"))
import survey

BLOCKS = (19, 20, 21, 22)
survey.CENTERS = tuple(range(100352, 133120, 1024))


def replay(manifest, source, library, work):
    with tempfile.TemporaryDirectory(dir=work) as temporary:
        root = Path(temporary)
        (root / "c26").symlink_to((source / "c26").resolve(), target_is_directory=True)
        args = [("C26", b, root, manifest, library, 5.359151704977687) for b in BLOCKS]
        start = time.perf_counter()
        with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("spawn")) as pool:
            result = list(pool.map(survey.measure, args))
        elapsed = time.perf_counter() - start
        for b, rows in zip(BLOCKS, result, strict=True):
            if len(rows) != 192 or rows != json.loads((source / f"C26-{b}.json").read_bytes()):
                raise ValueError(f"Different or incomplete results for block {b}")
        return elapsed


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("source", type=Path, help="Local 16 December NPY cache and original results")
    p.add_argument("work", type=Path, help="Directory holding the daily worker")
    p.add_argument("baseline", type=Path)
    args = p.parse_args()
    manifest = json.loads(args.manifest.read_bytes())
    summary = {"blocks": BLOCKS, "spectra": 768, "processes": 4}
    for key, lib in [("reference_s", args.baseline), ("daily_s", args.work / "matched.so")]:
        summary[key] = replay(manifest, args.source, lib, args.work)
    print(json.dumps({**summary, "all_fields_exact": True}))
