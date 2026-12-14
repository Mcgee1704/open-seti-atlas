"""Recheck the four incomplete S sequences against the original L anchors."""

from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "2026-12-13"
sys.path.insert(0, str(OLD))
import repeat_tables
from search import read, write, file_digest
from summarize import table
from recurrence import csv_events

cache = Path(sys.argv[1])
missing = {
    m["candidate_id"]: m["missing_pointings"]
    for m in read(OLD / "inventory.json")["incomplete"]
}
records = {}
measurements = []
for path in sorted(cache.glob("blc*-*.json")):
    scan = path.stem.split("-")[1]
    header = read(OLD / "s-headers.json")[path.stem]
    for key, rec in read(path).items():
        if key not in missing:
            continue
        data = np.load(cache / f"{scan}-{key}.npy", allow_pickle=False)
        assert file_digest(data) == rec["sha256"]
        records.setdefault(key, {})[scan] = data, rec["center_mhz"], header
        measurements.append(
            dict(
                candidate_id=key,
                scan=scan,
                role="ON" if int(scan) % 2 else "OFF",
                previously_missing=scan in missing[key],
                url=header["url"],
                **rec,
            )
        )
write(HERE / "s-samples.json", measurements)


def load(band, key, root, wide):
    return records.get(key, {})


repeat_tables.load = load
rows = repeat_tables.compare(
    {"S": [dict(window_id=k) for k in missing]},
    None,
    None,
    csv_events(OLD / "events.csv"),
    read(OLD / "repeat-summary.json"),
)
for row in rows:
    row["previously_missing"] = row["test_scan"] in missing[row["candidate_id"]]
table(HERE / "s-check.csv", rows)
print(len(rows), sum(r["previously_missing"] for r in rows))
