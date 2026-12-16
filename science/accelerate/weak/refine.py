"""Refine continuous frequency estimates, keeping all original flags."""

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
from pilot import digest, line
from stack import Engine, geometry, normalize, read


def refine(x, geom, fit):
    _, rate, offset = fit
    t, df, dt = geom
    on = np.arange(294).reshape(6, 49)[::2].ravel()
    z = normalize(x)[on]
    r = rate + np.linspace(-0.0016, 0.0016, 17)
    off = offset + np.linspace(-0.4, 0.4, 17)
    centers = 900 + off[None, :, None] + r[:, None, None] * t[on] / df
    rounded = np.rint(centers).astype(int)
    cols = rounded[:, :, :, None] + np.arange(-3, 4)
    if cols.min() < 0 or cols.max() >= 1801:
        raise ValueError("Incomplete fit")
    distance = np.arange(-3, 4) - (centers - rounded)[:, :, :, None]
    profile = np.zeros_like(distance)
    for sub in (np.arange(9) + 0.5) / 9 - 0.5:
        profile += np.sinc(distance - r[:, None, None, None] * dt / df * sub) ** 2
    data = z[np.arange(len(on))[None, None, :, None], cols]
    score = (data * profile).sum(axis=(2, 3)) / np.sqrt((profile**2).sum(axis=(2, 3)))
    i, j = np.unravel_index(score.argmax(), score.shape)
    return r[i], off[j]


def trial(a):
    t0 = time.perf_counter()
    meta = json.loads(a.manifest.read_bytes())
    stats = json.loads((a.trial / "results.json").read_bytes())
    geom = geometry(meta)
    t, df, _ = geom
    if stats["manifest_sha256"] != digest(a.manifest):
        raise ValueError("Changed inputs")
    for name, value in json.loads((a.trial / "frozen.json").read_bytes()).items():
        if digest(a.trial / name) != value:
            raise ValueError("Changed pilot output")
    truth = np.load(a.trial / "truth.npy")
    ids = np.load(a.trial / "ids.npy")
    fits = np.load(a.trial / "fits.npy")[:, 1]
    cutoff = stats["cautious"]["recovery"]["repeat"]["threshold"]
    select = fits[:, 0] > cutoff
    actual = []
    for i, (_, key, x) in enumerate(read(meta, a.cache, stats["blocks"])):
        if key != ids[i]:
            raise ValueError("Unexpected window")
        if not select[i]:
            continue
        amp, rate, off = truth[i]
        y = x.copy()
        line(y, geom, rate, off, amp, True)
        actual.append(refine(y, geom, fits[i]))
    if i + 1 != len(ids) or len(actual) != int(select.sum()):
        raise ValueError("Incomplete refinement")
    observed = np.array(actual)
    first = fits[select, 1:]
    reference = truth[select, 1:]

    def errors(values):
        r, b = (values - reference).T
        return np.abs(b * df), np.max(
            abs((b * df)[:, None] + r[:, None] * t[[0, -1]]), axis=1
        )

    m0, e0 = errors(first)
    m1, e1 = errors(observed)
    ok = e0 <= abs(df)

    def summary(v):
        return {
            "median_hz": float(np.median(v[ok])),
            "p90_hz": float(np.quantile(v[ok], 0.9)),
        }

    result = {
        "all_refined": len(actual),
        "localized_before": int(ok.sum()),
        "before_mid": summary(m0),
        "after_mid": summary(m1),
        "before_end": summary(e0),
        "after_end": summary(e1),
        "mid_worse": int(((m1 > m0) & ok).sum()),
        "mid_better": int(((m1 < m0) & ok).sum()),
        "would_lose_if_replaced": int(((e1 > abs(df)) & ok).sum()),
        "seconds": time.perf_counter() - t0,
    }
    print(json.dumps(result))
    with a.output.open("x") as out:
        json.dump(result, out, indent=2)


def scan(a):
    t0 = time.perf_counter()
    meta = json.loads(a.manifest.read_bytes())
    geom = geometry(meta)
    stats = json.loads((a.trial / "results.json").read_bytes())
    if stats["manifest_sha256"] != digest(a.manifest):
        raise ValueError("Pilot thresholds only for the verified fourth strip")
    cutoff = stats["cautious"]["recovery"]["repeat"]["threshold"]
    if "repeat" not in stats["recovery"]:
        raise ValueError("This scan requires the repeat statistic")
    engine = Engine(geom, a.output.parent, repeat=True)
    frozen = json.loads((a.trial / "frozen.json").read_bytes())
    for name in ("ids.npy", "original.npy"):
        if digest(a.trial / name) != frozen[name]:
            raise ValueError("Changed original pilot scores")
    expected = dict(
        zip(
            np.load(a.trial / "ids.npy"),
            np.load(a.trial / "original.npy")[:, 1],
            strict=True,
        )
    )
    if len(expected) != 512:
        raise ValueError("Missing pilot fits")
    rows = scan_section(meta, a.cache, geom, engine, cutoff, a.output, expected)
    checked = len(expected)
    print(
        json.dumps(
            {
                "windows": len(rows),
                "original_pilot_checks": checked,
                "flags": sum(bool(v[5]) for v in rows),
                "seconds": time.perf_counter() - t0,
            }
        )
    )


def scan_section(meta, cache, geom, engine, cutoff, output, expected):
    """Retain every fit. Frozen replay windows also require exact pilot fits."""
    checked = 0
    rows = []
    for b, key, x in read(meta, cache, None):
        fit = engine.fit(x)[1]
        if key in expected:
            if not np.array_equal(fit, expected[key]):
                raise ValueError(f"Original pilot fit mismatch in {key}")
            checked += 1
        higher = fit[0] > cutoff
        r, c = refine(x, geom, fit) if higher else (None, None)
        mid = meta["0045"]["windows"][key]["frequency_mhz"]
        rows.append(
            [
                key,
                b,
                *fit,
                higher,
                r,
                c,
                mid + fit[2] * geom[1] / 1e6,
                mid + c * geom[1] / 1e6 if higher else None,
            ]
        )
    if checked != len(expected):
        raise ValueError("Incomplete pilot check")
    if len(rows) != len(meta["0045"]["windows"]) or {v[0] for v in rows} != set(
        meta["0045"]["windows"]
    ):
        raise ValueError("Window coverage changed")
    with output.open("x", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(
            [
                "window_id",
                "block",
                "repeat_score",
                "slope_hz_s",
                "offset_bins",
                "flag",
                "fit_slope_hz_s",
                "fit_offset_bins",
                "frequency_mhz",
                "fit_frequency_mhz",
            ]
        )
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("trial", "scan"))
    for name in ("manifest", "cache", "trial", "output"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    (trial if opt.stage == "trial" else scan)(opt)
