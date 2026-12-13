"""Preserve original 45 candidate IDs, tested hypotheses and eligible new C/X event leads."""

import argparse, csv
from collections import defaultdict
from pathlib import Path
from search import OLD, read, write
from recurrence import csv_events
from summarize import table


def records(path):
    return list(csv.DictReader(path.open()))


def candidates(d):
    masks = {r["candidate_id"]: r for r in records(d / "ata-mask-crossmatch.csv")}
    cross = records(d / "cross-observatory.csv")
    coverage = read(d / "repeat-coverage.json")
    main = csv_events(d / "events.csv")
    ldata = read(OLD / "lines.json")["candidates"]
    results = []
    for key, v in sorted(ldata.items(), key=lambda x: x[1]["frequency_mhz"]):
        e = [r for r in main if r["window_id"] == key and r["method"] == "shape"]
        best = max((r for r in e if r["role"] == "ON"), key=lambda r: r["score"])
        rec = dict(
            candidate_id=key,
            frequency_mhz=v["frequency_mhz"],
            L_shape_on_above=sum(r["role"] == "ON" and r["exceeds"] for r in e),
            L_shape_off_above=sum(r["role"] == "OFF" and r["exceeds"] for r in e),
            L_best_scan=best["scan"],
            L_best_score=best["score"],
            L_best_rate_hz_s=best["rate_hz_s"],
            L_best_duration_s=best["duration_rows"] * best["dt_s"],
            ATA_mask_overlap=masks[key]["inside_published_ATA_mask"] == "True",
            ATA_mask_low_mhz=masks[key]["interval_low_mhz"],
            ATA_mask_high_mhz=masks[key]["interval_high_mhz"],
        )
        qualified = []
        missing = []
        for band in ("S", "Pf", "Pc"):
            seen = coverage[band]["coverage"].get(key, [])
            r = [x for x in cross if x["candidate_id"] == key and x["band"] == band]
            if r and len(r) != 6:
                raise ValueError((key, band))
            rec[band + "_available_scans"] = ",".join(seen)
            for role in ("ON", "OFF"):
                sub = [x for x in r if x["role"] == role and x["in_coverage"] == "True"]
                rec[f"{band}_{role}_forced_above"] = (
                    sum(x["exceeds"] == "True" for x in sub) if sub else None
                )
                rec[f"{band}_{role}_forced_max"] = max(
                    (float(x["score"]) for x in sub), default=None
                )
            if len(seen) != 6:
                missing.append(band)
            if (
                r
                and rec[f"{band}_ON_forced_above"]
                and rec[f"{band}_OFF_forced_above"] == 0
            ):
                qualified.append(band)
        rec["compatible_other_data_above_threshold"] = ",".join(qualified)
        rec["incomplete_frames"] = ",".join(missing)
        if best["exceeds"] and qualified:
            status = "retain_for_independent_repeat"
        elif missing:
            status = "followup_incomplete"
        elif qualified:
            status = "external_excursion_below_original_L_gate"
        else:
            status = "no_target_only_repeat_above_gate"
        rec["assessment"] = status
        results.append(rec)
    return results


def clusters(events):
    # Connected components share telescope, scan and overlapping time-frequency path.
    parent = list(range(len(events)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, e in enumerate(events):
        for j in range(i):
            f = events[j]
            if (e["band"], e["scan"]) != (f["band"], f["scan"]):
                continue
            if abs(e["center_mhz"] - f["center_mhz"]) * 1e6 > 5000:
                continue
            lo = max(e["start_row"], f["start_row"])
            hi = min(
                e["start_row"] + e["duration_rows"], f["start_row"] + f["duration_rows"]
            )
            if hi - lo < min(e["duration_rows"], f["duration_rows"]) / 2:
                continue

            def freq(v, t):
                return (
                    v["anchor_mhz"] * 1e6
                    + v["rate_hz_s"]
                    * (t + 0.5 - v["start_row"] - v["duration_rows"] / 2)
                    * v["dt_s"]
                )

            if max(abs(freq(e, t) - freq(f, t)) for t in (lo, hi - 1)) <= 2 * abs(
                e["df_hz"]
            ):
                parent[find(i)] = find(j)
    ids = defaultdict(list)
    for i, e in enumerate(events):
        ids[find(i)].append(e["event_id"])
    for i, e in enumerate(events):
        e["cluster_id"] = min(ids[find(i)])
        e["cluster_members"] = len(ids[find(i)])
    return events


def leads(d):
    events = csv_events(d / "events.csv")
    rec = records(d / "recurrence.csv")
    if (d / "survey-recurrence.csv").exists():
        events += csv_events(d / "survey-events.csv")
        rec += records(d / "survey-recurrence.csv")
    results = []
    for e in events:
        if (
            e["band"] not in ("Ci", "Xi", "Cs", "Xs")
            or e["method"] != "shape"
            or e["role"] != "ON"
            or not e["exceeds"]
        ):
            continue
        band = e["band"]
        scan = e["scan"]
        window = e["window_id"]
        th = e["threshold"]
        forced = [
            r
            for r in rec
            if r["band"] == band
            and r["source_scan"] == scan
            and r["window_id"] == window
            and r["method"] == "shape"
            and r["hypothesis"] == "fixed_event_midpoint"
            and r["in_coverage"] == "True"
        ]
        if len(forced) != 6:
            raise ValueError((band, window, scan))
        on = max(
            float(r["score"])
            for r in forced
            if r["role"] == "ON" and r["test_scan"] != scan
        )
        off = max(float(r["score"]) for r in forced if r["role"] == "OFF")
        if off > th:
            status = "reference_counterpart"
        elif on > th:
            status = "repeat_lead_requires_independent_observation"
        else:
            status = "single_pointing_unconfirmed"
        tag = window.split("-", 1)[1]
        results.append(
            dict(
                event_id=f"OSA-GBT-61027-blc25-{scan}-{tag}-shape",
                band=band,
                window_id=window,
                scan=scan,
                center_mhz=e["center_mhz"],
                anchor_mhz=float(forced[0]["anchor_mhz"]),
                score=e["score"],
                threshold=th,
                other_target_max=on,
                reference_max=off,
                start_row=e["start_row"],
                duration_rows=e["duration_rows"],
                duration_s=e["duration_rows"] * e["dt_s"],
                rate_hz_s=e["rate_hz_s"],
                dt_s=e["dt_s"],
                df_hz=e["df_hz"],
                assessment=status,
            )
        )
    controls = read(d / "x-controls.json") if (d / "x-controls.json").exists() else {}
    for row in results:
        ctx = (
            controls.get(row["window_id"])
            if row["assessment"] == "repeat_lead_requires_independent_observation"
            else None
        )
        row["time_median_reference_check"] = (
            ctx["status"] if ctx else "not_selected_for_persistent_carrier_check"
        )
        row["final_assessment"] = (
            "shared_reference_carrier_low_priority"
            if ctx and ctx["status"].startswith("persistent_feature_in_")
            else row["assessment"]
        )
    return clusters(results)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    d = o.dir
    cand = candidates(d)
    ev = leads(d)
    table(d / "candidate-review.csv", cand)
    table(d / "new-leads.csv", ev)
    write(
        d / "decisions.json",
        dict(
            schema_version=1,
            date="2026-12-13",
            target="3I/ATLAS",
            independently_confirmed_extraterrestrial_signal=False,
            original_window_assessments={
                s: sum(r["assessment"] == s for r in cand)
                for s in sorted({r["assessment"] for r in cand})
            },
            eligible_target_crossings=len(ev),
            eligible_event_clusters=len({r["cluster_id"] for r in ev}),
            new_lead_assessments={
                s: sum(r["assessment"] == s for r in ev)
                for s in sorted({r["assessment"] for r in ev})
            },
            post_carrier_assessments={
                s: sum(r["final_assessment"] == s for r in ev)
                for s in sorted({r["final_assessment"] for r in ev})
            },
            candidate_table="candidate-review.csv",
            new_event_table="new-leads.csv",
            rules={
                "retain_for_independent_repeat": "Original L shape maximum and an external target forced fit exceed their corresponding full-window thresholds; external references stay below. Repeatability is not an origin identification.",
                "followup_incomplete": "Some planned complete six-pointing comparisons are pending. Empty fields denote missing tests.",
                "single_pointing_unconfirmed": "Other two targets and three references do not exceed the blind threshold at the fitted event frequency and drift.",
            },
        ),
    )
