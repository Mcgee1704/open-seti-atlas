"""Test the December C lead in simultaneous July Allen Telescope Array beams."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen
import numpy as np
import h5py
from search import MID, write, read, file_digest
from recurrence import series
from remote import ResilientArchive as ArchiveFile
from summarize import table

INDEX = "https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/2025-07-08-04:52:40/"
TARGET = 7466.285543000646
RATE = -0.2


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scans = []

    def handle_starttag(self, tag, attributes):
        href = dict(attributes).get("href", "")
        if (
            tag == "a"
            and href.startswith("fil_")
            and href.endswith("_JPLH_ATLAS_0001/")
        ):
            self.scans.append(href.rstrip("/"))


def beam(task):
    scan, i, cache = task
    url = f"{INDEX}{scan}/LoB.C1120/{scan}-beam{i:04d}.fbh5"
    label = f"{scan}-{i}"
    file = cache / (label + ".npy")
    meta = cache / (label + ".json")
    if file.exists() and meta.exists():
        info = read(meta)
        arr = np.load(file, allow_pickle=False)
        if file_digest(arr) != info["sha256"]:
            raise ValueError(label)
        return scan, i, info
    with ArchiveFile(url) as remote, h5py.File(remote) as h:
        d = h["data"]
        head = {
            k: float(d.attrs[k])
            for k in ("tstart", "tsamp", "fch1", "foff", "src_raj", "src_dej")
        }
        head.update(
            ibeam=int(d.attrs["ibeam"]),
            source_name=d.attrs["source_name"].decode(),
            shape=list(d.shape),
            chunk=list(d.chunks),
            **remote.source,
            url=url,
        )
        idx = round((TARGET - head["fch1"]) / head["foff"])
        if (
            head["ibeam"] != i
            or head["source_name"] != "JPLH_ATLAS"
            or idx - 900 < 0
            or idx + 901 > d.shape[-1]
        ):
            raise ValueError(head)
        arr = np.ascontiguousarray(d[:, 0, idx - 900 : idx + 901])
        head.update(
            center_mhz=head["fch1"] + idx * head["foff"], sha256=file_digest(arr)
        )
    np.save(file, arr, allow_pickle=False)
    write(meta, head)
    print(scan, i, flush=True)
    return scan, i, head


def score(z, origin, dt, df, dur, rate=RATE):
    # For each event start, frequency adjustment and comparison anchor, compute a shape fit.
    anchor = (
        origin
        + np.arange(-480, 481, 12)[:, None, None]
        + np.arange(-2, 3)[None, :, None]
    )
    rel = np.arange(dur)
    x = anchor + rate * (rel - (dur - 1) / 2) * dt / df
    near = np.rint(x).astype(int)
    bins = near[:, :, :, None] + np.arange(-7, 8)
    delta = bins - x[:, :, :, None]
    sub = (np.arange(9) + 0.5) / 9 - 0.5
    weights = np.mean(
        np.sinc(delta[:, :, :, :, None] - rate * dt / df * sub) ** 2, axis=-1
    )
    weights /= np.linalg.norm(weights, axis=-1, keepdims=True)
    return np.stack(
        [
            (z[r + rel[None, None, :, None], bins] * weights).sum(axis=(-1, -2))
            / np.sqrt(dur)
            for r in range(len(z) - dur + 1)
        ],
        axis=-1,
    )


def compare(scans, cache):
    result = []
    for scan, beams in sorted(scans.items()):
        h = beams["0"]
        ref = beams["1"]
        for k in ("tstart", "tsamp", "foff", "fch1", "shape", "src_raj"):
            if h[k] != ref[k]:
                raise ValueError((scan, k))
        if h["src_dej"] == ref["src_dej"]:
            raise ValueError("Offset beam has same coordinates")
        dt = h["tsamp"]
        df = h["foff"] * 1e6
        origin = MID + (TARGET - h["center_mhz"]) * 1e6 / df
        arrays = [
            series(np.load(cache / f"{scan}-{i}.npy", allow_pickle=False))
            for i in (0, 1)
        ]
        for dur in (2, 3):
            values = [score(z, origin, dt, df, dur) for z in arrays]
            for i in (0, 1):
                diff = values[i] - np.maximum(0, values[1 - i])
                for n, off in enumerate(range(-480, 481, 12)):
                    col, t = np.unravel_index(diff[n].argmax(), diff[n].shape)
                    result.append(
                        dict(
                            scan=scan,
                            target_beam=i,
                            anchor_offset_bins=off,
                            duration_rows=dur,
                            start_row=int(t),
                            adjustment_bin=int(col) - 2,
                            on_score=values[i][n, col, t],
                            simultaneous_off_score=values[1 - i][n, col, t],
                            margin=diff[n, col, t],
                        )
                    )
    return result


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--output-dir", type=Path, required=True)
    a.add_argument("--workers", type=int, default=5)
    o = a.parse_args()
    o.cache.mkdir(exist_ok=True, parents=True)
    parser = Links()
    with urlopen(INDEX, timeout=25) as f:
        parser.feed(f.read().decode())
    if not parser.scans:
        raise ValueError("No scans listed")
    scans = {}
    jobs = [(s, i, o.cache) for s in sorted(set(parser.scans)) for i in (0, 1)]
    with ProcessPoolExecutor(o.workers) as pool:
        for s, i, h in pool.map(beam, jobs):
            scans.setdefault(s, {})[str(i)] = h
    write(o.output_dir / "ata-samples.json", scans)
    rows = compare(scans, o.cache)
    table(o.output_dir / "ata-events.csv", rows)
    summary = {}
    for i in (0, 1):
        best = {
            off: max(
                (
                    r
                    for r in rows
                    if r["target_beam"] == i and r["anchor_offset_bins"] == off
                ),
                key=lambda r: r["margin"],
            )
            for off in range(-480, 481, 12)
        }
        chosen = best[0]
        summary[i] = dict(
            best_at_lead=chosen,
            rank_of_81=sum(
                bool(x["margin"] >= chosen["margin"]) for x in best.values()
            ),
            scans=len(scans),
            beam_seconds=sum(
                s["0"]["tsamp"] * s["0"]["shape"][0] for s in scans.values()
            ),
        )
    write(o.output_dir / "ata-summary.json", summary)
