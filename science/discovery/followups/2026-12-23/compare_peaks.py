"""Descriptive comparison only. The thresholds depend on the selected event."""
import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent
lead = json.loads((here / "selection.json").read_text())
with (here / "contributions.csv").open() as stream:
    rows = list(csv.DictReader(stream))
selected = next(r for r in rows if r["candidate_id"] == lead["candidate_id"])
summary = {}
for role in ["ON", "OFF"]:
    group = [r for r in rows if r["role"] == role]
    same = [r for r in group if r["duration_rows"] == selected["duration_rows"]]
    def count(items, key):
        return sum(float(r[key]) >= float(selected[key]) for r in items)
    summary[role] = dict(crossings=len(group), score_at_least=count(group, "score"),
                         without_peak_at_least=count(group, "without_peak"),
                         same_length=len(same), same_length_score_at_least=count(same, "score"),
                         same_length_without_peak_at_least=count(same, "without_peak"))
result = dict(candidate=lead["candidate_id"], selection_included=True,
              score=lead["score"], without_peak=float(selected["without_peak"]), groups=summary)
(here / "compare-peaks.json").write_text(json.dumps(result, indent=2) + "\n")
