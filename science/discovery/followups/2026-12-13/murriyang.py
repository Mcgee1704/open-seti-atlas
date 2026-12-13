"""Extract and score fixed and comet-frame windows from the six October high-resolution pointings."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import h5py
import hdf5plugin
import numpy as np
from search import OLD, read, write, file_digest, detect
from matched import detect_shape
from parkes import C_KM_S
from remote import ResilientArchive as ArchiveFile
from sparse_reads import get_windows, GROUP_FLOATS


def velocity(ephem, day, mjd):
    ts, vs = np.array(ephem[day]["mjd_utc_and_range_rate_km_s"]).T
    if not ts[0] <= mjd <= ts[-1]:
        raise ValueError(mjd)
    return np.interp(mjd, ts, vs)


def scan(task):
    bank, url, index, cache, lib = task
    label = f"{bank}-{index}"
    dest = cache / (label + ".json")
    lines = read(OLD / "lines.json")
    ephem = read(OLD / "ephemeris.json")
    vg = velocity(ephem, "2025-12-18", lines["frequency_epoch_mjd"])
    with (
        ArchiveFile(url) as remote,
        h5py.File(remote) as h,
        h5py.File.in_memory() as mem,
    ):
        d = h["data"]
        n, planes, width = d.shape
        hd = {k: float(d.attrs[k]) for k in ("tstart", "tsamp", "fch1", "foff")}
        hd.update(
            url=url,
            etag=remote.source["etag"],
            size=remote.source["size"],
            shape=list(d.shape),
            role={"3IATLAS_S": "ON", "3IATLAS_R": "OFF"}[d.attrs["source_name"]],
        )
        if hd["role"] != ("ON" if index % 2 == 1 else "OFF") or planes != 1 or n != 20:
            raise ValueError(hd)
        vp = velocity(ephem, "2025-10-05", hd["tstart"] + n * 0.5 * hd["tsamp"] / 86400)
        if dest.exists() and read(dest)["header"] != hd:
            raise ValueError("Archive identity changed")
        if d._filters.get("32008", ())[-1:] != (2,) or d.chunks[:2] != (1, 1):
            raise ValueError("Unexpected Parkes encoding")
        scratch = mem.create_dataset(
            "group",
            (GROUP_FLOATS,),
            chunks=(GROUP_FLOATS,),
            dtype="<f4",
            **hdf5plugin.Bitshuffle(nelems=GROUP_FLOATS, cname="lz4"),
        )
        groups = {}
        out = read(dest)["windows"] if dest.exists() else {}
        for key, info in lines["candidates"].items():
            f = info["frequency_mhz"]
            for frame, mhz in [
                ("fixed", f),
                ("comet", f * (1 - vp / C_KM_S) / (1 - vg / C_KM_S)),
            ]:
                channel = round((mhz - hd["fch1"]) / hd["foff"])
                if channel - 900 < 0 or channel + 901 > width:
                    continue
                name = key + "_" + frame
                if name in out:
                    continue
                groups.setdefault(channel // d.chunks[-1], []).append(
                    (name, channel, mhz)
                )
        chunk_width = d.chunks[-1]

        def byte_cost(item):
            block, items = item
            within = [channel - block * chunk_width for _, channel, _ in items]
            return min(max(within) + 901, chunk_width - min(within) + 900)

        for b, entries in sorted(groups.items(), key=byte_cost):
            loc = [
                (ch - b * chunk_width - 900, ch - b * chunk_width + 901)
                for _, ch, _ in entries
            ]
            if any(lo < 0 or hi > chunk_width for lo, hi in loc):
                arrays = [
                    np.ascontiguousarray(d[:, 0, ch - 900 : ch + 901])
                    for _, ch, _ in entries
                ]
            else:
                arrays = [np.empty((n, 1801), dtype="<f4") for _ in entries]
                for t in range(n):
                    ix = d.id.get_chunk_info_by_coord((t, 0, b * chunk_width))
                    if ix.filter_mask:
                        raise ValueError((b, t))
                    batch, _ = get_windows(
                        remote.conn,
                        remote.path,
                        hd,
                        ix.byte_offset,
                        ix.size,
                        chunk_width,
                        loc,
                        scratch,
                    )
                    for arr, row in zip(arrays, batch):
                        arr[t] = row
            for (name, channel, mhz), arr in zip(entries, arrays):
                np.save(cache / (label + "-" + name + ".npy"), arr, allow_pickle=False)
                dt = hd["tsamp"]
                df = hd["foff"] * 1e6
                fits = detect(arr, df, dt)
                fits["shape"] = detect_shape(arr, df, dt, lib)
                out[name] = dict(
                    fine_channel=channel,
                    predicted_mhz=mhz,
                    center_mhz=hd["fch1"] + channel * hd["foff"],
                    sha256=file_digest(arr),
                    fits=fits,
                )
            write(dest, dict(header=hd, windows=out))
            print(label, len(out), flush=True)
    return label, dict(header=hd, windows=out)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--library", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    a.add_argument("--workers", type=int, default=6)
    o = a.parse_args()
    o.cache.mkdir(exist_ok=True, parents=True)
    tasks = [
        (r["bank"], u.replace("0002.h5", "0000.h5"), i, o.cache, o.library)
        for r in read(OLD / "parkes-sources.json")
        for i, u in enumerate(r["urls"], 1)
    ]
    with ProcessPoolExecutor(o.workers) as pool:
        out = dict(pool.map(scan, tasks))
    write(o.output, out)
