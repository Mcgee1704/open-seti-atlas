"""Revisit the October fixed-frequency lead in a different Murriyang observing epoch."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import h5py, hdf5plugin
import numpy as np
from search import MID, OLD, read, write, file_digest
from sparse_reads import GROUP_FLOATS, get_windows
from remote import ResilientArchive
from recurrence import load, forced, series
from recorder_phase import centered, peak
from summarize import table

ANCHOR = 1983.392898
KEY = "GBT-61027-blc21-0013-0002-ch28162"


def get(args):
    i, url, cache = args
    name = f"sep-{i}"
    file = cache / (name + ".npy")
    meta = cache / (name + ".json")
    if meta.exists() and file.exists():
        h = read(meta)
        arr = np.load(file, allow_pickle=False)
        if file_digest(arr) != h["sha256"]:
            raise ValueError(name)
        return str(i), h
    with ResilientArchive(url) as f, h5py.File(f) as h, h5py.File.in_memory() as mem:
        d = h["data"]
        hd = {k: float(d.attrs[k]) for k in ("tstart", "tsamp", "fch1", "foff")}
        hd.update(
            url=url,
            shape=list(d.shape),
            chunk=list(d.chunks),
            **f.source,
            role={"3IATLAS_S": "ON", "3IATLAS_R": "OFF"}[d.attrs["source_name"]],
        )
        if hd["role"] != ("ON" if i % 2 else "OFF"):
            raise ValueError(name)
        channel = round((ANCHOR - hd["fch1"]) / hd["foff"])
        w = d.chunks[-1]
        b, c = divmod(channel, w)
        if (
            channel >= d.shape[-1]
            or c - 900 < 0
            or c + 901 > w
            or d._filters.get("32008", ())[-1:] != (2,)
        ):
            raise ValueError(name)
        arr = np.empty((d.shape[0], 1801), dtype="<f4")
        scratch = mem.create_dataset(
            "group",
            (GROUP_FLOATS,),
            chunks=(GROUP_FLOATS,),
            dtype="<f4",
            **hdf5plugin.Bitshuffle(nelems=GROUP_FLOATS, cname="lz4"),
        )
        for t in range(len(arr)):
            v = d.id.get_chunk_info_by_coord((t, 0, b * w))
            if v.filter_mask:
                raise ValueError((name, t))
            vals, _ = get_windows(
                f.conn,
                f.path,
                hd,
                v.byte_offset,
                v.size,
                w,
                [(c - 900, c + 901)],
                scratch,
            )
            arr[t] = vals[0]
        hd.update(sha256=file_digest(arr), center_mhz=hd["fch1"] + channel * hd["foff"])
    np.save(file, arr, allow_pickle=False)
    write(meta, hd)
    return str(i), hd


def analyze(data):
    out = []
    for epoch, obs in data.items():
        for s, (arr, c, h) in sorted(obs.items()):
            dt = h["tsamp"]
            df = h["foff"] * 1e6
            j0 = MID + (ANCHOR - c) * 1e6 / df
            n = max(1, round(45 / dt))
            ref = series(arr)
            profile = centered(arr)
            comparison = (MID + np.arange(-480, 481, 12)).tolist()
            comparison.remove(min(comparison, key=lambda j: abs(j - j0)))
            cols = [j0] + comparison
            vals = [forced(ref, j, 0.0, n, dt, df, True, False) for j in cols]
            spectra = [peak(profile, round(j)) for j in cols]
            f = vals[0]
            out.append(
                dict(
                    epoch=epoch,
                    scan=s,
                    role="ON" if int(s) % 2 else "OFF",
                    anchor_mhz=ANCHOR,
                    duration_s=n * dt,
                    score=f["score"],
                    onset_row=f["start_row"],
                    adjust_bin=f["adjustment_bin"],
                    temporal_rank_of_81=sum(
                        bool(x["score"] >= f["score"]) for x in vals
                    ),
                    carrier_peak=spectra[0],
                    carrier_rank_of_81=sum(v >= spectra[0] for v in spectra),
                )
            )
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    a.add_argument("--workers", type=int, default=6)
    o = a.parse_args()
    d = o.dir
    cache = o.root / "pks-september"
    cache.mkdir(exist_ok=True, parents=True)
    urls = next(
        r["urls"]
        for r in read(OLD / "parkes-september-sources.json")
        if r["bank"] == "blc11"
    )
    with ProcessPoolExecutor(o.workers) as pool:
        hd = dict(
            pool.map(
                get,
                [
                    (i, u.replace("0002.h5", "0000.h5"), cache)
                    for i, u in enumerate(urls, 1)
                ],
            )
        )
    obs = {
        s: (np.load(cache / f"sep-{s}.npy", allow_pickle=False), h["center_mhz"], h)
        for s, h in hd.items()
    }
    rows = analyze({"2025-09-12": obs, "2025-10-05": load("Pf", KEY, o.root, None)})
    table(d / "september-check.csv", rows)
    write(d / "september-samples.json", hd)
