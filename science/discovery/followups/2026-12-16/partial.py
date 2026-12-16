"""Reconstruct complete six-scan blocks from the observed prefix of each strip."""

import sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import observe
from observe import (
    OUT,
    HERE,
    ROOT,
    CACHE,
    LIBRARY,
    read,
    write,
    survey,
    LIMIT,
    file_digest,
    recurrence,
    table,
)

if "--replay" in sys.argv:
    survey.BLOCKS = tuple(read(OUT / "coverage.json")["blocks"])

if __name__ == "__main__":
    man = read(HERE.parent / "2026-12-14" / "third" / "samples.json")
    if "--replay" in sys.argv:
        blocks = survey.BLOCKS
        with ProcessPoolExecutor(6, mp_context=get_context("spawn")) as pool:
            man = dict(pool.map(observe.download, read(HERE / "sources.json")))
        if man != read(OUT / "samples.json"):
            raise ValueError("Slice or source mismatch")
    else:
        available = {
            s: [b for b in survey.BLOCKS if (CACHE / f"{s}-{b}.npy").exists()]
            for s in man
        }
        blocks = [b for b in survey.BLOCKS if all(b in v for v in available.values())]
        write(
            OUT / "coverage.json",
            dict(
                blocks=blocks,
                downloaded_per_scan=available,
                incomplete={
                    s: [b for b in survey.BLOCKS if b not in v]
                    for s, v in available.items()
                },
                fine_offsets=survey.CENTERS,
            ),
        )
        for scan, m in man.items():
            h = m["header"]
            m["windows"] = {}
            for b in blocks:
                arr = np.load(CACHE / f"{scan}-{b}.npy", mmap_mode="r")
                assert arr.shape == (len(survey.CENTERS), h["shape"][0], 1801)
                for c, z in zip(survey.CENTERS, arr):
                    m["windows"][f"C26-b{b}-f{c}"] = dict(
                        sha256=file_digest(z),
                        frequency_mhz=h["fch1"] + (b * h["chunk"][-1] + c) * h["foff"],
                    )
        write(OUT / "samples.json", man)
    observe.manifest = man
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        batches = pool.map(
            survey.measure, [("C26", b, ROOT, man, LIBRARY, LIMIT) for b in blocks]
        )
        events = [e for batch in batches for e in batch]
    table(OUT / "events.csv", events)
    recurrence.load = observe.load_scan
    table(OUT / "recurrence.csv", list(recurrence.screen(events, ROOT, None)))
