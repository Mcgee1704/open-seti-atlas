"""Additional signal search. A missing result never changes the original survey."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
from bank import DF, DT, FAMILIES, FIELDS, HERE, WIDTHS, Plan, normalize, stitch

sys.path.insert(0, str(HERE.parent))
from batch import checked_tasks, input_check
from daily import digest, write_json
from single.bench import load


def version():
    return hashlib.sha256(
        b"".join(
            (HERE / f).read_bytes() for f in ("bank.py", "search.cl", "device.cpp")
        )
    ).hexdigest()


def verified_strip(cache, task):
    if (task[2], task[3]) != (DT, DF):
        raise ValueError("Only validated blc26 sample geometry is supported")
    raw = load(cache, task)
    for x, (_, sha) in zip(raw, task[-1], strict=True):
        input_check(x, sha)
    return stitch(raw)


def tasks(manifest, blocks=None):
    rows = checked_tasks(manifest, blocks)
    for i in range(0, len(rows), 6):
        group = rows[i : i + 6]
        if (
            len(group) != 6
            or len({x[1] for x in group}) != 1
            or [s[0] for s in group] != [f"{s:04}" for s in range(45, 51)]
        ):
            raise ValueError("Invalid six-scan block")
        yield group


def scan(args):
    t = time.perf_counter()
    meta = json.loads(args.manifest.read_bytes())
    groups = list(tasks(meta, args.blocks))
    engine = Plan(args.mode)
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    spec = {
        "search": engine.summary,
        "engine_sha256": version(),
        "fields": FIELDS,
        "families": FAMILIES,
        "widths": WIDTHS,
    }
    if (out / "grid.json").exists():
        if json.loads((out / "grid.json").read_bytes()) != json.loads(json.dumps(spec)):
            raise ValueError("Search changed. Start with a new output directory")
    else:
        write_json(out / "grid.json", spec)
    engine.open(out)
    info = []
    for group in groups:
        b = group[0][1]
        f = out / f"block-{b}.npy"
        record = out / f"block-{b}.json"
        source = hashlib.sha256(json.dumps(group).encode()).hexdigest()
        if record.exists():
            old = json.loads(record.read_bytes())
            if old["input"] != source or digest(f) != old["sha256"]:
                raise ValueError("Conflicting input or result")
            for task in group:
                verified_strip(args.cache, task)
            info.append(old)
            continue
        start = time.perf_counter()
        values = np.stack(
            [
                engine.search(normalize(verified_strip(args.cache, task)))
                for task in group
            ]
        )
        if values.shape != (6, 32, 15, 4, 6) or not np.isfinite(values).all():
            raise ValueError("Incomplete fits")
        temp = out / f"partial-{b}.npy"
        np.save(temp, values, allow_pickle=False)
        temp.replace(f)
        row = {
            "block": b,
            "input": source,
            "sha256": digest(f),
            "seconds": time.perf_counter() - start,
        }
        write_json(record, row)
        info.append(row)
        print(b, round(row["seconds"], 3), flush=True)
    stats = {
        "seconds": time.perf_counter() - t,
        "manifest_sha256": digest(args.manifest),
        "blocks": [r["block"] for r in info],
        "spectra": len(info) * 192,
        "groups": len(info) * 32,
        "fits": len(info) * 192 * len(FAMILIES) * len(WIDTHS),
        "distinct_track_trials": len(info)
        * 6
        * engine.summary["valid_tracks_per_strip"],
        "unavailable_edge_trials": len(info)
        * 6
        * engine.summary["unavailable_edges_per_strip"],
    }
    write_json(out / ("run.json" if args.blocks is None else "subset.json"), stats)
    print(json.dumps(stats))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("cache", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mode", choices=("adaptive", "dense"), default="dense")
    p.add_argument("--blocks", type=int, nargs="+")
    scan(p.parse_args())
