"""Explore a disjoint slope interval on the first strip of blc26."""

from concurrent.futures import ProcessPoolExecutor
import numpy as np
import observe
from observe import OUT, HERE, ROOT, LIBRARY, read, write, recurrence, table, load_scan
import matched

matched.RATES = np.r_[np.arange(-80, -40), np.arange(41, 81)] / 20
matched.kernel.cache_clear()
observe.manifest = read(OUT / "samples.json")
recurrence.load = load_scan
events = recurrence.csv_events(OUT / "events.csv")
by_key = {}
for event in events:
    by_key.setdefault(event["window_id"], {})[event["scan"]] = event


def fit(key):
    result = []
    for scan, (data, f, h) in load_scan("C26", key, None, None).items():
        e = by_key[key][scan]
        result.append(
            {**e, **matched.detect_shape(data, e["df_hz"], e["dt_s"], LIBRARY)}
        )
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as pool:
        rows = [r for group in pool.map(fit, sorted(by_key)) for r in group]
    gate = (
        read(HERE / "fast-summary.json")["threshold"]
        if observe.EXTRA
        else sorted([r["score"] for r in rows if r["scan"] == "0046"], reverse=True)[25]
    )
    for e in rows:
        e["threshold"] = gate
        e["exceeds"] = bool(e["score"] > gate)
        e["calibration"] = not observe.EXTRA and e["scan"] == "0046"
    table(OUT / "fast-events.csv", rows)
    checks = list(recurrence.screen(rows, ROOT, None))
    table(OUT / "fast-recurrence.csv", checks)
    summary = dict(threshold=gate, windows=len(rows) // 6)
    for scan in sorted(observe.manifest):
        summary[scan] = sum(r["exceeds"] for r in rows if r["scan"] == scan)
    write(OUT / "fast-summary.json", summary)
