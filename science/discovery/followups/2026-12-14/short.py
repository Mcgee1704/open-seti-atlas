"""Measure sensitivity to one through three integrations on paired injections."""

from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
import observe
from observe import ROOT, HERE, read, write, recurrence, table, load_scan
from matched import detect_shape
from search import inject, match

observe.manifest = read(HERE / "samples.json")
recurrence.load = load_scan
events = recurrence.csv_events(HERE / "events.csv")
original = {(e["window_id"], e["scan"]): e for e in events}
keys = sorted({e["window_id"] for e in events})


def test(key):
    scans = load_scan("C26", key, None, None)
    detections = []
    trials = []
    for scan, (data, center, header) in scans.items():
        e = original[key, scan]
        df, dt = e["df_hz"], e["dt_s"]
        fit = detect_shape(data, df, dt, ROOT / "short.so")
        detections.append({**e, **fit})
        if scan != "0048":
            continue
        for n in (1, 2, 3):
            seed = 20261214000 + keys.index(key) * 10 + n
            for amp in (8, 16):
                power, truth = inject(data, df, dt, seed, n, amp)
                for method in ("matched", "short"):
                    fit = detect_shape(power, df, dt, ROOT / (method + ".so"))
                    quality = match(fit, truth, len(data), dt, df)
                    trials.append(
                        dict(
                            window_id=key,
                            method=method,
                            seed=seed,
                            length=n,
                            amplitude=amp,
                            **fit,
                            **quality,
                        )
                    )
    return detections, trials


if __name__ == "__main__":
    detections = []
    trials = []
    with ProcessPoolExecutor(4) as pool:
        for det, inj in pool.map(test, keys):
            detections.extend(det)
            trials.extend(inj)
    results = {}
    for method, rows in [("matched", events), ("short", detections)]:
        gate = sorted([r["score"] for r in rows if r["scan"] == "0046"], reverse=True)[
            25
        ]
        for r in rows:
            r["threshold"] = gate
            r["exceeds"] = bool(r["score"] > gate)
            r["calibration"] = r["scan"] == "0046"
        counts = defaultdict(int)
        for t in trials:
            if t["method"] == method:
                t["recovered"] = bool(t["localizes"] and t["score"] > gate)
                counts[f"{t['length']}x{t['amplitude']}"] += int(t["recovered"])
        results[method] = dict(
            threshold=gate,
            recovered_of_512=dict(counts),
            background_of_1024=sum(
                r["exceeds"] for r in rows if r["scan"] in ("0048", "0050")
            ),
            targets_of_1536=sum(r["exceeds"] for r in rows if r["role"] == "ON"),
        )
    write(HERE / "short-summary.json", results)
    table(HERE / "short-injections.csv", trials)
    table(HERE / "short-events.csv", detections)
    table(
        HERE / "short-recurrence.csv", list(recurrence.screen(detections, ROOT, None))
    )
