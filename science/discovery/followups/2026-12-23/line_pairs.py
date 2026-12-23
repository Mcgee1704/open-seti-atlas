"""Cross-reference new catalogue pairs against the previous targeted measurements."""
import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent
with (here.parent / "2026-12-22" / "prediction.csv").open() as stream:
    frequencies = sorted({float(r["predicted_mhz"]) for r in csv.DictReader(stream)})
pairs = {}
for match in json.loads((here / "global-pairs.json").read_text())["matches"]:
    if not match["involves_new"]:
        continue
    a, b = match["first"], match["second"]
    key = tuple((row["file"], row["window"], row["scan"]) for row in (a, b))
    line = min(frequencies, key=lambda x: abs(a["mhz"] - x))
    item = pairs.setdefault(key, dict(
        predicted_mhz=line, first_scan=a["scan"], second_scan=b["scan"],
        roles=a["role"] + "/" + b["role"], window=a["window"], second_window=b["window"],
        first_offset_hz=(a["mhz"] - line) * 1e6,
        second_offset_hz=(b["mhz"] - line) * 1e6,
        first_hz_s=a["rate"], second_hz_s=b["rate"], modes=[]))
    item["modes"].append(match["mode"])
with (here / "line-pairs.csv").open("w", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(next(iter(pairs.values()))), lineterminator="\n")
    writer.writeheader()
    for item in pairs.values():
        writer.writerow(dict(item, modes=" ".join(sorted(item["modes"]))))
