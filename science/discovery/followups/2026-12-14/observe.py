"""Replay the blc26 survey with the frozen blc25 settings."""

from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "2026-12-13"
sys.path.insert(0, str(OLD))
from search import read, write, file_digest
import survey
import recurrence
from summarize import table
from remote import ResilientArchive

EXTRA = "--extend" in sys.argv
THIRD = "--third" in sys.argv
NEXT = "--next" in sys.argv or THIRD
STRIP = "third" if THIRD else "next"
OUT = HERE
if EXTRA:
    OUT = HERE / "extension"
if NEXT:
    OUT = HERE / STRIP
REMAINDER = "--remainder" in sys.argv
if REMAINDER:
    completed = set(read(OUT / "coverage.json")["blocks"])
    OUT = OUT / "remainder"
OUT.mkdir(exist_ok=True)
ROOT = Path(sys.argv[1])
LIBRARY = ROOT / "matched.so"
if NEXT:
    ROOT = ROOT / STRIP
CACHE = ROOT / "c26"
CACHE.mkdir(parents=True, exist_ok=True)
LIMIT = read(OLD / "summary.json")["Ci"]["detectors"]["shape"]["threshold"]
assert LIMIT == 5.359151704977687
plan = read(OLD / "inventory.json")["next_search"]
assert list(survey.BLOCKS) == plan["block_indices"]
assert list(survey.CENTERS) == plan["fine_offsets"]


if EXTRA:
    survey.BLOCKS = tuple(b for b in range(64) if b not in survey.BLOCKS)


if NEXT:
    survey.BLOCKS = tuple(range(64))
    start = 67584 if THIRD else 34816
    survey.CENTERS = tuple(range(start, start + 32768, 1024))


if REMAINDER:
    survey.BLOCKS = tuple(b for b in survey.BLOCKS if b not in completed)
    if THIRD:
        survey.BLOCKS = survey.BLOCKS[:3]


def download(url):
    survey.fetch.ArchiveFile = ResilientArchive
    for attempt in range(3):
        try:
            scan, rec = survey.get((url, CACHE, "C26"))
            write(ROOT / (scan + ("-extra.json" if EXTRA else ".json")), rec)
            return scan, rec
        except OSError as exc:
            print(url, exc, flush=True)
            if attempt == 2:
                raise


def load_scan(band, key, root, wide):
    block, offset = map(int, key.split("-b")[1].split("-f"))
    scans = {}
    for scan, rec in manifest.items():
        data = np.load(CACHE / f"{scan}-{block}.npy", mmap_mode="r")[
            survey.CENTERS.index(offset)
        ]
        meta = rec["windows"][key]
        assert file_digest(data) == meta["sha256"]
        scans[scan] = data, meta["frequency_mhz"], rec["header"]
    return scans


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as pool:
        manifest = dict(pool.map(download, read(HERE / "sources.json")))
        assert sorted(manifest) == plan["scans"]
        write(OUT / "samples.json", manifest)
        jobs = [("C26", b, ROOT, manifest, LIBRARY, LIMIT) for b in survey.BLOCKS]
        events = [row for batch in pool.map(survey.measure, jobs) for row in batch]
    table(OUT / "events.csv", events)
    recurrence.load = load_scan
    table(OUT / "recurrence.csv", list(recurrence.screen(events, ROOT, None)))
