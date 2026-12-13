"""Aggregate completed six-pointing follow-ups without treating missing data as non-detections."""

import argparse
from collections import defaultdict
from pathlib import Path
from search import HERE, OLD, read, write
from summarize import summarize, table
from recurrence import csv_events, load, series, forced, MID


from functools import lru_cache

read_frozen = lru_cache(maxsize=10)(read)


def snapshot(root):
    output = {}
    subsets = {}
    for band in ("S", "Pf", "Pc"):
        s = band == "S"
        dirname = "s-cubes" if s else "pks"
        fields = {}
        for path in sorted((root / dirname).glob("*.json")):
            label = path.stem
            if s:
                hd = read(HERE / "s-headers.json")[label]
                entries = read(path)
            else:
                r = read(path)
                hd = r["header"]
                entries = r["windows"]
            fields[label] = dict(header=hd, windows=entries)
        groups = defaultdict(dict)
        for label, rec in fields.items():
            bank, scan = label.split("-")
            for name, val in rec["windows"].items():
                if s:
                    key = name
                else:
                    key, frame = name.rsplit("_", 1)
                    if frame != ("fixed" if band == "Pf" else "comet"):
                        continue
                g = groups[key]
                h = rec["header"]
                if scan in g:
                    raise ValueError((label, key))
                g[scan] = (val, h)
        complete = []
        for key, scans in sorted(groups.items()):
            if len(scans) != 6:
                continue
            val, h = scans[sorted(scans)[0]]
            complete.append(
                dict(
                    band=band,
                    window_id=key,
                    dt_s=h["tsamp"],
                    df_hz=h["foff"] * 1e6,
                    center_mhz=val["center_mhz"],
                    pointings={sc: v["fits"] for sc, (v, _) in scans.items()},
                    injections=[],
                )
            )
        if complete:
            output[band] = complete
        subsets[band] = dict(
            complete_cadences=len(complete),
            available_pointing_windows=sum(map(len, groups.values())),
            planned_pointing_windows=270,
            planned_channels=45,
            coverage={k: sorted(v) for k, v in sorted(groups.items())},
        )
        if s or band == "Pf":
            write(
                HERE / ("s-evidence.json" if s else "murriyang-evidence.json"), fields
            )
    return output, subsets


def compare(groups, root, wide, main_events, stats):
    selected = {}
    for r in main_events:
        if r["band"] == "L" and r["method"] == "shape" and r["role"] == "ON":
            k = r["window_id"]
            if k not in selected or selected[k]["score"] < r["score"]:
                selected[k] = r
    out = []
    for band, items in groups.items():
        for item in items:
            key = item["window_id"]
            e = selected[key]
            # L follow-up has the rows stored in the signed original register.
            md = read_frozen(OLD / "lines.json")["candidates"][key]
            n = len(md["rows"])
            dt = e["dt_s"]
            df = e["df_hz"]
            shift = (
                e["offset_bin_at_scan_midpoint"] * df
                + e["rate_hz_s"]
                * (e["start_row"] + e["duration_rows"] / 2 - n / 2)
                * dt
            )
            anchor = e["center_mhz"] + shift / 1e6
            obs = load(band, key, root, wide)
            for sc, (a, c, hd) in sorted(obs.items()):
                if band == "Pc":
                    ev = read_frozen(HERE / "murriyang-evidence.json")
                    predicted = next(
                        rec["windows"][key + "_comet"]["predicted_mhz"]
                        for lab, rec in ev.items()
                        if lab.endswith("-" + sc) and key + "_comet" in rec["windows"]
                    )
                    target = predicted * anchor / e["center_mhz"]
                else:
                    target = anchor
                d = min(
                    (2, 3, 4, 6, 8, 12, 16),
                    key=lambda d: abs(d * hd["tsamp"] - e["duration_rows"] * dt),
                )
                origin = MID + (target - c) * 1e6 / (hd["foff"] * 1e6)
                f = forced(
                    series(a),
                    origin,
                    e["rate_hz_s"],
                    d,
                    hd["tsamp"],
                    hd["foff"] * 1e6,
                    True,
                    False,
                )
                threshold = stats[band]["detectors"]["shape"]["threshold"]
                out.append(
                    dict(
                        candidate_id=key,
                        band=band,
                        source_scan=e["scan"],
                        source_score=e["score"],
                        source_above_own_threshold=e["exceeds"],
                        source_anchor_mhz=anchor,
                        source_rate_hz_s=e["rate_hz_s"],
                        source_duration_s=e["duration_rows"] * dt,
                        test_scan=sc,
                        role="ON" if int(sc) % 2 == 1 else "OFF",
                        test_anchor_mhz=target,
                        test_duration_s=d * hd["tsamp"],
                        score=f["score"] if f else None,
                        threshold=threshold,
                        exceeds=f["score"] > threshold if f else None,
                        in_coverage=f is not None,
                    )
                )
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--wide", type=Path)
    o = a.parse_args()
    groups, coverage = snapshot(o.root)
    write(HERE / "repeat-coverage.json", coverage)
    stats, events, _ = summarize(groups)
    # The comet-frame search center changes between pointings; save its actual value per row.
    for e in events:
        if e["band"] == "Pc":
            name = e["window_id"] + "_comet"
            e["center_mhz"] = next(
                rec["windows"][name]["center_mhz"]
                for label, rec in read_frozen(HERE / "murriyang-evidence.json").items()
                if label.endswith("-" + e["scan"]) and name in rec["windows"]
            )
    write(HERE / "repeat-summary.json", stats)
    table(HERE / "repeat-events.csv", events)
    table(
        HERE / "cross-observatory.csv",
        compare(groups, o.root, o.wide, csv_events(HERE / "events.csv"), stats),
    )
