"""Simultaneous early-epoch beam checks of both above-threshold L target tracks."""

import argparse, math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import h5py
import numpy as np
from search import MID, read, write, file_digest
from remote import ResilientArchive
from ata import Links, score
from recurrence import series
from summarize import table
from ledger import records

DATES = ["2025-07-03-05:10:38", "2025-07-09-05:20:16"]


def capture(task):
    day, s, i, key, f, sub, cache = task
    url = f"https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/{day}/{s}/{sub}/{s}-beam{i:04d}.fbh5"
    name = f"{s}-{i}-{key}"
    dest = cache / (name + ".json")
    file = cache / (name + ".npy")
    if dest.exists() and file.exists():
        hd = read(dest)
        if file_digest(np.load(file, allow_pickle=False)) != hd["sha256"]:
            raise ValueError(name)
        return key, s, i, hd
    with ResilientArchive(url) as remote, h5py.File(remote) as h:
        d = h["data"]
        hd = {
            k: float(d.attrs[k])
            for k in ("tstart", "tsamp", "fch1", "foff", "src_raj", "src_dej")
        }
        hd.update(
            url=url,
            shape=list(d.shape),
            chunk=list(d.chunks),
            ibeam=int(d.attrs["ibeam"]),
            source_name=d.attrs["source_name"].decode(),
            **remote.source,
            day=day,
        )
        c = round((f - hd["fch1"]) / hd["foff"])
        if (
            c < 900
            or c + 901 > d.shape[-1]
            or hd["source_name"] != "JPLH_ATLAS"
            or hd["ibeam"] != i
        ):
            raise ValueError((key, hd))
        arr = np.ascontiguousarray(d[:, 0, c - 900 : c + 901])
        hd.update(center_mhz=hd["fch1"] + c * hd["foff"], sha256=file_digest(arr))
    np.save(file, arr, allow_pickle=False)
    write(dest, hd)
    print(s, i, key, flush=True)
    return key, s, i, hd


def analyze(spectra, params, cache):
    out = []
    for key, scans in spectra.items():
        f, rate, duration = params[key]
        for s, beams in scans.items():
            h = beams["0"]
            r = beams["1"]
            dt = h["tsamp"]
            df = h["foff"] * 1e6
            if (
                h["tstart"] != r["tstart"]
                or h["src_dej"] == r["src_dej"]
                or h["shape"] != r["shape"]
            ):
                raise ValueError(s)
            start = max(1, math.floor(duration / dt))
            stop = max(start + 1, math.ceil(duration / dt))
            origin = MID + (f - h["center_mhz"]) * 1e6 / df
            arr = [
                series(np.load(cache / f"{s}-{i}-{key}.npy", allow_pickle=False))
                for i in (0, 1)
            ]
            for dur in (start, stop):
                values = [score(z, origin, dt, df, dur, rate) for z in arr]
                for i in (0, 1):
                    diff = values[i] - np.maximum(0, values[1 - i])
                    for j, off in enumerate(range(-480, 481, 12)):
                        k, t = np.unravel_index(diff[j].argmax(), diff[j].shape)
                        out.append(
                            dict(
                                candidate_id=key,
                                day=h["day"][:10],
                                scan=s,
                                target_beam=i,
                                anchor_mhz=f,
                                rate_hz_s=rate,
                                anchor_offset_bins=off,
                                duration_rows=dur,
                                start_row=int(t),
                                adjustment_bin=int(k) - 2,
                                on_score=values[i][j, k, t],
                                simultaneous_off_score=values[1 - i][j, k, t],
                                margin=diff[j, k, t],
                            )
                        )
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    a.add_argument("--workers", type=int, default=5)
    o = a.parse_args()
    o.cache.mkdir(exist_ok=True, parents=True)
    params = {}
    for e in records(o.dir / "recurrence.csv"):
        if (
            e["band"] == "L"
            and e["method"] == "shape"
            and e["source_scan"] == e["test_scan"]
            and e["hypothesis"] == "fixed_event_midpoint"
        ):
            params[e["window_id"]] = (
                float(e["anchor_mhz"]),
                float(e["rate_hz_s"]),
                int(e["duration_rows"]) * 6.084537002666661,
            )
    jobs = []
    spectra = {}
    for day in DATES:
        u = "https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/" + day + "/"
        with urlopen(u, timeout=25) as fp:
            links = Links()
            links.feed(fp.read().decode())
        names = sorted(set(links.scans))
        for s in [names[0], names[len(names) // 2], names[-1]]:
            for key, (f, rate, dur) in params.items():
                sub = "LoB.C0928" if f > 1984 else "LoB.C0736"
                jobs.extend((day, s, i, key, f, sub, o.cache) for i in (0, 1))
    with ProcessPoolExecutor(o.workers) as pool:
        for key, s, i, h in pool.map(capture, jobs):
            spectra.setdefault(key, {}).setdefault(s, {})[str(i)] = h
    rows = analyze(spectra, params, o.cache)
    table(o.dir / "ata-low-events.csv", rows)
    summary = {}
    for key in params:
        for day in ("all", "2025-07-03", "2025-07-09"):
            for i in (0, 1):
                subset = [
                    r
                    for r in rows
                    if r["candidate_id"] == key
                    and r["target_beam"] == i
                    and (day == "all" or r["day"] == day)
                ]
                best = {
                    off: max(
                        (r for r in subset if r["anchor_offset_bins"] == off),
                        key=lambda r: r["margin"],
                    )
                    for off in range(-480, 481, 12)
                }
                chosen = best[0]
                summary.setdefault(key, {}).setdefault(day, {})[i] = dict(
                    best_at_lead=chosen,
                    rank_of_81=sum(
                        bool(x["margin"] >= chosen["margin"]) for x in best.values()
                    ),
                    scans=len({r["scan"] for r in subset}),
                )
    write(o.dir / "ata-low-summary.json", summary)
    write(o.dir / "ata-low-samples.json", spectra)
