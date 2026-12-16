"""Reanalyse Green Bank blc26 maxima from complete six-scan follow-ups."""

import argparse
import csv
import ctypes as ct
import hashlib
import json
import math
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations, product
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

SCANS = tuple(f"{s:04d}" for s in range(45, 51))
ROLES = ("ON", "OFF") * 3
EVENT = np.dtype(
    [(name, "f8") for name in ("mhz", "sec", "rate", "score")] + [("scan", "i4"), ("recent", "i4")],
    align=True,
)
MATCH = np.dtype(
    [("delta", "f8"), ("first", "i4"), ("second", "i4"), ("linear", "i4"), ("reserved", "i4")],
    align=True,
)
DEFAULT_CUT = 5.359151704977687
GRID = tuple(product([i / 4 for i in range(1, 10)], [i / 20 for i in range(9)]))
FOUR_STRIPS = (
    "2026-12-14",
    "2026-12-14/extension",
    "2026-12-14/next",
    "2026-12-14/next/remainder",
    "2026-12-14/third",
    "2026-12-14/third/remainder",
    "2026-12-15",
    "2026-12-15/fourth",
    "2026-12-16",
)


def load_catalog(root, folders, current):
    """Keep provenance for all peaks so a new score cut can include weaker ones."""
    rows = []
    windows = {}
    headers = {}
    for folder in folders:
        path = root / folder
        meta = json.loads((path / "samples.json").read_bytes())
        if set(meta) != set(SCANS):
            raise ValueError(f"Expected scans 0045 through 0050 in {path}")
        for s in SCANS:
            h = meta[s]["header"]
            if headers.setdefault(s, h) != h:
                raise ValueError(f"Source changed for scan {s} in {path}")
        recent = Path(folder).parts[0] == current
        source = str(Path(folder) / "events.csv")
        with (root / source).open(newline="", encoding="utf-8") as fp:
            count = 0
            for r in csv.DictReader(fp):
                count += 1
                s, key = r["scan"], r["window_id"]
                i = SCANS.index(s)
                h = headers[s]
                flags = windows.get(key, 0)
                if flags & (1 << i):
                    raise ValueError(f"Duplicate {key} in {s}")
                windows[key] = flags | (1 << i)
                dt, df = float(r["dt_s"]), float(r["df_hz"])
                rate, score = float(r["rate_hz_s"]), float(r["score"])
                t = (int(r["start_row"]) + int(r["duration_rows"]) / 2) * dt
                center = float(r["center_mhz"])
                offset = float(r["offset_bin_at_scan_midpoint"])
                hz = (center - 7100) * 1e6 + df * offset + rate * (t - h["shape"][0] * dt / 2)
                sec = (h["tstart"] - 61027) * 86400 + t
                if (
                    r["band"] != "C26"
                    or r["method"] != "shape"
                    or r["role"] != ROLES[i]
                    or df != h["foff"] * 1e6
                    or not df
                    or dt != h["tsamp"]
                    or center != meta[s]["windows"][key]["frequency_mhz"]
                    or float(r["threshold"]) != DEFAULT_CUT
                    or r["exceeds"] != str(score > DEFAULT_CUT)
                    or not all(map(math.isfinite, (hz, sec, rate, score, df)))
                ):
                    raise ValueError(f"Inconsistent event {key} in {s}")
                rows.append(
                    {
                        "window": key,
                        "scan": s,
                        "role": r["role"],
                        "rate": rate,
                        "mhz": 7100 + hz / 1e6,
                        "sec": sec,
                        "score": score,
                        "file": source,
                        "today": recent,
                    }
                )
            if not count:
                raise ValueError(f"No events in {source}")
    if not windows or any(mask != 63 for mask in windows.values()):
        raise ValueError("Incomplete six-scan windows")
    if len({h["foff"] for h in headers.values()}) != 1:
        raise ValueError("Channel spacings differ")
    return rows, abs(df)


def load_engine(path):
    engine = ct.CDLL(str(path.resolve())).coincidences
    ptr = np.ctypeslib.ndpointer
    engine.argtypes = [
        ptr(EVENT, ndim=1, flags="C_CONTIGUOUS"),
        ct.c_int,
        ct.c_double,
        ct.c_double,
        ptr(MATCH, ndim=1, flags="C_CONTIGUOUS"),
        ct.c_int,
        ptr(np.int64, ndim=1, flags="C_CONTIGUOUS"),
    ]
    engine.restype = ct.c_int64
    return engine


class Search:
    """Hold input features in memory. Every call performs a new search."""

    def __init__(self, rows, spacing, engine, cut=DEFAULT_CUT):
        if not math.isfinite(cut) or not math.isfinite(spacing) or spacing <= 0:
            raise ValueError("Invalid score cut or channel spacing")
        self.windows = len(rows) // 6
        self.engine = engine
        self.spacing = spacing
        self.rows = [r for r in rows if r["score"] > cut]
        data = np.array(
            [
                (r["mhz"], r["sec"], r["rate"], r["score"], SCANS.index(r["scan"]), r["today"])
                for r in self.rows
            ],
            dtype=EVENT,
        )
        self.order = np.argsort(data["mhz"], kind="stable")
        self.data = data[self.order]

    @classmethod
    def restore(cls, saved, engine):
        """Reopen the frequency index. Decode provenance only for actual matches."""
        search = cls.__new__(cls)
        search.engine = engine
        search.windows = saved["windows"].item()
        search.spacing = saved["spacing"].item()
        search.data = saved["events"]
        search.order = saved["order"]
        search.names = saved["names"]
        n = len(search.data)
        if (
            search.data.dtype != EVENT
            or search.data.ndim != 1
            or search.order.shape != (n,)
            or search.names.shape != (n, 2)
            or not np.array_equal(np.sort(search.order), np.arange(n))
            or np.any(np.diff(search.data["mhz"]) < 0)
        ):
            raise ValueError("Invalid frequency index")
        search.rows = [None] * n
        return search

    def event(self, position):
        i = int(self.order[position])
        if self.rows[i] is None:
            mhz, sec, rate, score, scan, recent = self.data[position].item()
            key, source = self.names[i].tolist()
            self.rows[i] = {
                "window": key,
                "scan": SCANS[scan],
                "role": ROLES[scan],
                "rate": rate,
                "mhz": mhz,
                "sec": sec,
                "score": score,
                "file": source,
                "today": bool(recent),
            }
        return i, self.rows[i]

    def query(self, bins=1.0, drift=0.1):
        hz = bins * self.spacing
        if not math.isfinite(hz) or not math.isfinite(drift) or min(hz, drift) < 0:
            raise ValueError("Invalid tolerance")
        buffer = np.empty(64, dtype=MATCH)
        while True:
            counts = np.zeros(12, dtype=np.int64)
            # Original protocol uses <= 0.1000001 for the 0.10 Hz/s grid.
            n = self.engine(
                self.data, len(self.data), hz, drift + 1e-7, buffer, len(buffer), counts
            )
            if n < 0 or n > np.iinfo(np.int32).max:
                raise ValueError("Invalid catalogue or too many matches")
            if n <= len(buffer):
                break
            buffer = np.empty(n, dtype=MATCH)
        old = counts[::2].tolist()
        total = (counts[::2] + counts[1::2]).tolist()
        checks = {}
        for i, j in combinations(range(6), 2):
            if total[i] and total[j]:
                key = "".join(sorted((ROLES[i], ROLES[j])))
                prior = old[i] * old[j]
                for label, value in [("-new", total[i] * total[j] - prior), ("-prior", prior)]:
                    checks[key + label] = checks.get(key + label, 0) + value
        hits = []
        for delta, a, b, mode, _ in buffer[:n].tolist():
            i, p = self.event(a)
            j, q = self.event(b)
            hits.append(
                (
                    (p["scan"], q["scan"], i, mode, j),
                    {
                        "mode": ("midpoint", "linear")[mode],
                        "first": p,
                        "second": q,
                        "delta_hz": delta,
                        "across_windows": p["window"] != q["window"],
                        "involves_new": p["today"] or q["today"],
                    },
                )
            )
        return {
            "windows": self.windows,
            "threshold_hz": hz,
            "max_rate_difference_hz_s": drift,
            "comparisons_per_mode": checks,
            "matches": [m for _, m in sorted(hits)],
        }


def fingerprint(root, folders, current, cut):
    def file_digest(path):
        with path.open("rb") as fp:
            return hashlib.file_digest(fp, "sha256").digest()

    digest = hashlib.sha256(json.dumps(["C26-v2", folders, current, cut]).encode())
    paths = [root / folder / name for folder in folders for name in ("samples.json", "events.csv")]
    with ThreadPoolExecutor(4) as pool:
        for value in pool.map(file_digest, paths):
            digest.update(value)
    return digest.hexdigest()


def prepare(root, folders, current, engine, cut=DEFAULT_CUT, cache=None):
    """Cache only measured crossings, keyed by source content, order and cut."""
    if cache is None:
        return Search(*load_catalog(root, folders, current), engine, cut)
    key = fingerprint(root, folders, current, cut)
    path = cache / (key + ".npz")
    if path.exists():
        with np.load(path, allow_pickle=False) as saved:
            if saved["key"].item() != key:
                raise ValueError("Wrong catalogue fingerprint")
            return Search.restore(saved, engine)
    search = Search(*load_catalog(root, folders, current), engine, cut)
    if fingerprint(root, folders, current, cut) != key:
        raise ValueError("Input changed during import")
    cache.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=cache, delete_on_close=False) as tmp:
        np.savez(
            tmp,
            key=key,
            spacing=search.spacing,
            windows=search.windows,
            names=np.asarray([(r["window"], r["file"]) for r in search.rows], dtype=str).reshape(
                -1, 2
            ),
            events=search.data,
            order=search.order,
        )
        tmp.close()
        Path(tmp.name).replace(path)
    return search


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Parent of the follow-up directories")
    parser.add_argument(
        "folders", nargs="*", default=FOUR_STRIPS, help="Relative follow-up folders"
    )
    parser.add_argument(
        "--current", default="2026-12-16", help="Top-level folder for new observations"
    )
    parser.add_argument("--library", type=Path, required=True)
    parser.add_argument("--cache", type=Path, help="Local directory for verified inputs")
    parser.add_argument("--grid", action="store_true", help="Compare 81 tolerance settings")
    parser.add_argument("--cut", type=float, default=DEFAULT_CUT)
    parser.add_argument("--bins", type=float, default=1)
    parser.add_argument("--drift", type=float, default=0.1)
    args = parser.parse_args()
    search = prepare(
        args.root, args.folders, args.current, load_engine(args.library), args.cut, args.cache
    )
    report = search.query(args.bins, args.drift)
    if args.grid:
        report["grid"] = [
            {"bins": b, "drift": d, "matches": len(search.query(b, d)["matches"])} for b, d in GRID
        ]
    print(
        json.dumps(
            dict(
                score_cut=args.cut, peaks=search.windows * 6, crossings=len(search.rows), **report
            ),
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
