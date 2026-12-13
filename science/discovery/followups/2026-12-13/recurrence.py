"""Re-score the same event frequency and drift in the other five pointings."""

import argparse
from functools import lru_cache
from pathlib import Path
import numpy as np
from search import HERE, OLD, MID, read, file_digest, normalize
from summarize import table


@lru_cache(maxsize=64)
def metadata(path):
    return read(path)


def load(band, key, root, wide):
    if band == "L":
        m = metadata(OLD / "lines.json")
        md = m["candidates"][key]
        src = m["archive"]
        from archive_windows import fetch_cube

        addr = wide / (key + ".npy") if wide else None
        cube = (
            np.load(addr, mmap_mode="r", allow_pickle=False)[:, :, 1404:3205]
            if addr and addr.is_file()
            else fetch_cube(src, md, 900)
        )
        if file_digest(cube) != md["slice_sha256"]:
            raise ValueError(key)
        return {
            s: (arr, md["frequency_mhz"], src[s]) for s, arr in zip(sorted(src), cube)
        }
    if band in ("Cs", "Xs"):
        import survey

        m = metadata(HERE / f"survey-{band.lower()}-samples.json")
        b, c = map(int, key.replace(band + "-b", "").split("-f"))
        ans = {}
        for s, rec in m.items():
            arr = np.load(
                root / "survey" / band.lower() / f"{s}-{b}.npy",
                allow_pickle=False,
                mmap_mode="r",
            )[survey.CENTERS.index(c)]
            if file_digest(arr) != rec["windows"][key]["sha256"]:
                raise ValueError(key)
            ans[s] = (arr, rec["windows"][key]["frequency_mhz"], rec["header"])
        return ans
    if band in ("S", "Pf", "Pc"):
        s = band == "S"
        manifest = metadata(
            HERE / ("s-evidence.json" if s else "murriyang-evidence.json")
        )
        ans = {}
        name = key if s else key + ("_fixed" if band == "Pf" else "_comet")
        for label, record in sorted(manifest.items()):
            if name not in record["windows"]:
                continue
            bank, scan = label.split("-")
            val = record["windows"][name]
            file = (
                root / "s-cubes" / (scan + "-" + key + ".npy")
                if s
                else root / "pks" / (label + "-" + name + ".npy")
            )
            arr = np.load(file, allow_pickle=False, mmap_mode="r")
            if file_digest(arr) != val["sha256"]:
                raise ValueError(key)
            ans[scan] = (arr, val["center_mhz"], record["header"])
        return ans
    m = metadata(
        HERE / ("samples.json" if band == "C" else f"samples-{band.lower()}.json")
    )
    b, c = map(int, key.replace(band + "-b", "").split("-f"))
    cache = root / ("data" if band == "C" else f"data-{band.lower()}")
    ans = {}
    for s, rec in m.items():
        arr = np.load(cache / f"{s}-{b}.npy", allow_pickle=False, mmap_mode="r")[
            c // 4096 - 1
        ]
        if file_digest(arr) != rec["windows"][key]["sha256"]:
            raise ValueError(key)
        ans[s] = (arr, rec["windows"][key]["frequency_mhz"], rec["header"])
    return ans


def series(arr):
    z = normalize(arr)
    return z - np.median(z, axis=0, keepdims=True)


def forced(z, origin, rate, length, dt, df, shape, continuous):
    """Match within ±2 bins and all allowed start rows. Ignore trials outside stored samples."""
    start = np.arange(len(z) - length + 1)[:, None, None]
    rel = np.arange(length)[None, None, :]
    rows = np.broadcast_to(start + rel, (len(start), 5, length))
    times = rows - (len(z) - 1) / 2 if continuous else rel - (length - 1) / 2
    cen = origin + np.arange(-2, 3)[None, :, None] + rate * times * dt / df
    idx = np.rint(cen).astype(int)
    valid = np.all((idx >= 7) & (idx < z.shape[1] - 7), axis=-1)
    if not valid.any():
        return None
    idx = np.clip(idx, 7, z.shape[1] - 8)
    if shape:
        j = np.arange(-7, 8)
        d = idx[:, :, :, None] + j - cen[:, :, :, None]
        sub = (np.arange(9) + 0.5) / 9 - 0.5
        weights = np.mean(
            np.sinc(d[:, :, :, :, None] - (rate * dt / df) * sub) ** 2, axis=-1
        )
        weights /= np.linalg.norm(weights, axis=-1, keepdims=True)
        value = (z[rows[:, :, :, None], idx[:, :, :, None] + j] * weights).sum(axis=-1)
    else:
        value = z[rows, idx]
    scores = value.sum(axis=-1) / np.sqrt(length)
    valid = np.broadcast_to(valid, scores.shape)
    scores[~valid] = -np.inf
    i, j = np.unravel_index(scores.argmax(), scores.shape)
    return dict(
        score=float(scores[i, j]),
        start_row=int(i),
        adjustment_bin=int(j) - 2,
        valid_trials=int(valid.sum()),
    )


def screen(events, root, wide):
    import itertools

    for (band, key), chunk in itertools.groupby(
        sorted(events, key=lambda e: (e["band"], e["window_id"])),
        key=lambda e: (e["band"], e["window_id"]),
    ):
        leads = [e for e in chunk if e["role"] == "ON" and e["exceeds"]]
        if not leads:
            continue
        scans = load(band, key, root, wide)
        arrays = {s: series(a) for s, (a, _, _) in scans.items()}
        for e in leads:
            src = e["scan"]
            rate = e["rate_hz_s"]
            length = e["duration_rows"]
            arr, center, head = scans[src]
            dt = head["tsamp"]
            df = head["foff"] * 1e6
            epoch_sec = head["tstart"] * 86400 + (e["start_row"] + length / 2) * dt
            mid = (len(arr) * 0.5) * dt
            offset = e["offset_bin_at_scan_midpoint"] * df + rate * (
                (e["start_row"] + length / 2) * dt - mid
            )
            anchor = center + offset / 1e6
            for sc, (ar, fc, h) in scans.items():
                dest_mjd = h["tstart"] + len(ar) * 0.5 * h["tsamp"] / 86400
                for frame in ("fixed_event_midpoint", "continuous_drift"):
                    continuous = frame == "continuous_drift"
                    # For comet-frame searches use each pointing's separately predicted center.
                    anchor_dest = fc + offset / 1e6 if band == "Pc" else anchor
                    origin = MID + (
                        (anchor_dest - fc) * 1e6
                        + (rate * (dest_mjd * 86400 - epoch_sec) if continuous else 0)
                    ) / (h["foff"] * 1e6)
                    res = forced(
                        arrays[sc],
                        origin,
                        rate,
                        length,
                        h["tsamp"],
                        h["foff"] * 1e6,
                        e["method"] == "shape",
                        continuous,
                    )
                    yield dict(
                        band=band,
                        window_id=key,
                        method=e["method"],
                        source_scan=src,
                        source_score=e["score"],
                        threshold=e["threshold"],
                        anchor_mhz=anchor,
                        rate_hz_s=rate,
                        duration_rows=length,
                        test_scan=sc,
                        role="ON" if int(sc) % 2 == 1 else "OFF",
                        hypothesis=frame,
                        in_coverage=res is not None,
                        score=None if res is None else res["score"],
                        start_row=None if res is None else res["start_row"],
                        adjustment_bin=None if res is None else res["adjustment_bin"],
                        valid_trials=0 if res is None else res["valid_trials"],
                    )


def csv_events(path):
    import csv

    rows = list(csv.DictReader(path.open()))
    for r in rows:
        for field in (
            "center_mhz",
            "score",
            "threshold",
            "offset_bin_at_scan_midpoint",
            "rate_hz_s",
            "dt_s",
            "df_hz",
        ):
            r[field] = float(r[field])
        for field in ("duration_rows", "start_row"):
            r[field] = int(r[field])
        r["exceeds"] = r["exceeds"] == "True"
    return rows


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--wide", type=Path)
    a.add_argument("--events", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    o = a.parse_args()
    table(o.output, list(screen(csv_events(o.events), o.root, o.wide)))
