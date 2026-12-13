"""Simultaneous ATA beam experiment tracking the expected 3I/ATLAS Doppler shift within each pointing."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import h5py
import numpy as np
from search import MID, HERE, OLD, read, write, file_digest
from remote import ResilientArchive
from ata import Links, INDEX, TARGET
from ata_prediction import prediction, velocity, C_KM_S
from recurrence import series
from summarize import table


def capture(task):
    scan, i, cache = task
    url = f"{INDEX}{scan}/LoB.C1120/{scan}-beam{i:04d}.fbh5"
    name = f"{scan}-{i}"
    dest = cache / (name + ".json")
    spec = cache / (name + ".npy")
    if dest.exists() and spec.exists():
        hd = read(dest)
        if file_digest(np.load(spec, allow_pickle=False)) != hd["sha256"]:
            raise ValueError(scan)
        return scan, i, hd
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
        )
        if hd["ibeam"] != i or hd["source_name"] != "JPLH_ATLAS":
            raise ValueError(hd)
        dates = hd["tstart"] + (np.arange(d.shape[0]) + 0.5) * hd["tsamp"] / 86400
        ep = read(HERE / "ata-ephemeris.json")
        freqs = prediction(dates, ep)
        rate = (
            prediction(dates + 1 / 86400, ep) - prediction(dates - 1 / 86400, ep)
        ) * 5e5
        mid = np.interp(np.mean(dates), dates, freqs)
        idx = round((mid - hd["fch1"]) / hd["foff"])
        if idx - 900 < 0 or idx + 901 > d.shape[-1]:
            raise ValueError(idx)
        arr = np.ascontiguousarray(d[:, 0, idx - 900 : idx + 901])
        hd.update(
            predicted_mhz=freqs.tolist(),
            predicted_hz_s=rate.tolist(),
            center_mhz=hd["fch1"] + idx * hd["foff"],
            sha256=file_digest(arr),
        )
    np.save(spec, arr, allow_pickle=False)
    write(dest, hd)
    print(scan, i, flush=True)
    return scan, i, hd


def aligned(arr, h):
    z = series(arr)
    dt = h["tsamp"]
    df = h["foff"] * 1e6
    origins = MID + (np.array(h["predicted_mhz"]) - h["center_mhz"]) * 1e6 / df
    x = (
        origins[:, None, None]
        + np.arange(-480, 481, 12)[None, :, None]
        + np.arange(-2, 3)[None, None, :]
    )
    bins = np.rint(x).astype(int)[:, :, :, None] + np.arange(-7, 8)
    if bins.min() < 0 or bins.max() >= z.shape[-1]:
        raise ValueError("incomplete frequency footprint")
    sub = (np.arange(9) + 0.5) / 9 - 0.5
    delta = (
        bins[:, :, :, :, None]
        - x[:, :, :, None, None]
        - np.array(h["predicted_hz_s"])[:, None, None, None, None] * dt / df * sub
    )
    weights = np.mean(np.sinc(delta) ** 2, axis=-1)
    weights /= np.linalg.norm(weights, axis=-1, keepdims=True)
    return np.sum(z[np.arange(len(z))[:, None, None, None], bins] * weights, axis=-1)


def compare(scans, cache):
    out = []
    for scan, beams in scans.items():
        h, off = beams["0"], beams["1"]
        if (
            h["tstart"] != off["tstart"]
            or h["src_dej"] == off["src_dej"]
            or h["shape"] != off["shape"]
        ):
            raise ValueError(scan)
        arrays = [
            aligned(
                np.load(cache / f"{scan}-{i}.npy", allow_pickle=False), beams[str(i)]
            )
            for i in (0, 1)
        ]
        for dur in (2, 3):
            values = [
                np.lib.stride_tricks.sliding_window_view(a, dur, axis=0).sum(axis=-1)
                / np.sqrt(dur)
                for a in arrays
            ]
            for i in (0, 1):
                diff = values[i] - np.maximum(0, values[1 - i])
                for n, offset in enumerate(range(-480, 481, 12)):
                    t, c = np.unravel_index(diff[:, n, :].argmax(), diff[:, n, :].shape)
                    out.append(
                        dict(
                            scan=scan,
                            target_beam=i,
                            anchor_offset_bins=offset,
                            duration_rows=dur,
                            start_row=int(t),
                            adjustment_bin=int(c) - 2,
                            on_score=values[i][t, n, c],
                            simultaneous_off_score=values[1 - i][t, n, c],
                            margin=diff[t, n, c],
                        )
                    )
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cache", type=Path, required=True)
    a.add_argument("--output-dir", type=Path, required=True)
    a.add_argument("--workers", type=int, default=3)
    o = a.parse_args()
    o.cache.mkdir(exist_ok=True, parents=True)
    with urlopen(INDEX, timeout=25) as f:
        parser = Links()
        parser.feed(f.read().decode())
    names = sorted(set(parser.scans))
    if len(names) != 41:
        raise ValueError("Archive scan list changed")
    jobs = [(s, i, o.cache) for s in names[::8] for i in (0, 1)]
    scans = {}
    with ProcessPoolExecutor(o.workers) as pool:
        for s, i, h in pool.map(capture, jobs):
            scans.setdefault(s, {})[str(i)] = h
    rows = compare(scans, o.cache)
    table(o.output_dir / "ata-comet-events.csv", rows)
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
        )
    va = np.array(read(HERE / "ata-ephemeris.json")["mjd_utc_and_range_rate_km_s"]).T
    g = read(HERE / "samples-ci.json")["0045"]["header"]
    epoch = g["tstart"] + 10 * g["tsamp"] / 86400
    vg = velocity(read(OLD / "ephemeris.json"), "2025-12-18", epoch) / C_KM_S
    delta = []
    for s in scans.values():
        h = s["0"]
        dates = h["tstart"] + (np.arange(h["shape"][0]) + 0.5) * h["tsamp"] / 86400
        beta = np.interp(dates, *va) / C_KM_S
        radial = TARGET * np.sqrt(((1 - beta) / (1 + beta)) / ((1 - vg) / (1 + vg)))
        delta.extend(((radial - np.array(h["predicted_mhz"])) * 1e6).tolist())
    write(
        o.output_dir / "ata-comet-summary.json",
        dict(
            beam_results=summary,
            radial_relativistic_minus_first_order_hz=[min(delta), max(delta)],
            note="The comparison changes only the longitudinal radial Doppler factor; both predictions omit transverse and gravitational shifts.",
        ),
    )
    write(o.output_dir / "ata-comet-samples.json", scans)
