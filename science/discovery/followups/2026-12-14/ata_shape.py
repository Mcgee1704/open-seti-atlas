"""Profile fitted drift at the selected ATA time and all 80 control frequencies."""

from observe import OUT, ROOT, read, table
from search import MID, file_digest
from recurrence import series
from ata import score
import numpy as np

base = OUT / "pair"
event = read(base / "ata-summary.json")["0"]["best_at_lead"]
key = event["candidate_id"]
scan = event["scan"]
beams = read(base / "ata-samples.json")[key][scan]
h = beams["0"]
origin = MID + (event["anchor_mhz"] - h["center_mhz"]) * 1e6 / (h["foff"] * 1e6)
arrays = []
for b in (0, 1):
    a = np.load(ROOT / "ata" / f"{scan}-{b}-{key}.npy")
    assert file_digest(a) == beams[str(b)]["sha256"]
    arrays.append(series(a))
rows = []
for slope in np.arange(-40, 41) / 20:
    v = [
        score(a, origin, h["tsamp"], h["foff"] * 1e6, event["duration_rows"], slope)[
            :, :, event["start_row"]
        ]
        for a in arrays
    ]
    diff = v[0] - np.maximum(0, v[1])
    for j, k in enumerate(range(-480, 481, 12)):
        col = int(diff[j].argmax())
        rows.append(
            dict(
                anchor_offset=k,
                slope=slope,
                adjustment=col - 2,
                on=v[0][j, col],
                off=v[1][j, col],
                margin=diff[j, col],
            )
        )
table(base / "slope-profile.csv", rows)
print(max((r for r in rows if r["anchor_offset"] == 0), key=lambda r: r["margin"]))
