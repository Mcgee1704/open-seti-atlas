"""Rebuild the measurement and follow-up inventory from the dated tables."""

from pathlib import Path
import csv, json

root = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def rows(path):
    with path.open() as fp:
        return list(csv.DictReader(fp))


sets = [".", "extension", "next", "next/remainder", "third", "third/remainder"]
results = {}
ids = set()
all_windows = set()
for name in sets:
    d = root / name
    events = rows(d / "events.csv")
    leads = rows(d / "leads.csv")
    tests = rows(d / "recurrence.csv")
    windows = {e["window_id"] for e in events}
    assert not windows & all_windows
    all_windows.update(windows)
    assert (
        len({(e["scan"], e["window_id"]) for e in events})
        == len(events)
        == len(windows) * 6
    )
    assert len(tests) == len(leads) * 12
    assert all(r["candidate_id"] not in ids for r in leads)
    ids.update(r["candidate_id"] for r in leads)
    label = read(d / "labels.json")
    results[name] = dict(
        windows=len(windows),
        scans=sorted(set(e["scan"] for e in events)),
        center_mhz_range=[
            min(float(e["center_mhz"]) for e in events),
            max(float(e["center_mhz"]) for e in events),
        ],
        target_crossings=len(leads),
        control_crossings=sum(
            e["role"] == "OFF" and e["exceeds"] == "True" for e in events
        ),
        repeats=sum(
            int(r["fixed_ON_above"]) + int(r["drift_ON_above"]) > 0 for r in leads
        ),
        incomplete_drift_target_tests=sum(
            int(r["drift_ON_covered"]) < 2 for r in leads
        ),
        repeated_reference_lines=sum(int(r["reference_lines"]) >= 2 for r in leads),
        rank_of_20=label["rank_of_20"],
        rank_of_8=label["rank_of_8_paired"],
        selection=read(d / "selection.json")["candidate_id"],
    )
ata = {}
for name in sets + ["next/pair"]:
    f = root / name / "ata-summary.json"
    if f.exists():
        a = read(f)
        ata[name] = dict(
            candidate=a["0"]["best_at_lead"]["candidate_id"],
            pairs=a["0"]["scans"],
            rank=a["0"]["rank_of_81"],
            reverse_rank=a["1"]["rank_of_81"],
            top4=a["0"]["scans_top4"],
        )
s = rows(root / "s-check.csv")
missing = {
    (x["candidate_id"], sc)
    for x in read(root.parent / "2026-12-13/inventory.json")["incomplete"]
    for sc in x["missing_pointings"]
}
assert missing == {
    (r["candidate_id"], r["test_scan"]) for r in s if r["previously_missing"] == "True"
}
assert len(missing) == 14 and all(r["in_coverage"] == "True" for r in s)
summary = dict(
    date="2026-12-14",
    observation_date="2025-12-18",
    target="3I/ATLAS",
    receiver="Green Bank blc26 C",
    S=dict(
        added=14,
        complete=270,
        planned=270,
        ids=sorted(set(r["candidate_id"] for r in s)),
        table="s-check.csv",
        new_forced_crossings=sum(
            r["exceeds"] == "True" and r["previously_missing"] == "True" for r in s
        ),
    ),
    coverage=results,
    total_windows=len(all_windows),
    origins_per_scan=len(all_windows) * 1024,
    threshold=5.359151704977687,
    counts={
        k: sum(r[k] for r in results.values())
        for k in (
            "target_crossings",
            "control_crossings",
            "repeats",
            "incomplete_drift_target_tests",
            "repeated_reference_lines",
        )
    },
    pair_screen_windows=4384,
    supplemental_windows=96,
    ATA=ata,
    next_search=dict(
        scans=results["third"]["scans"],
        source="sources.json",
        blocks=list(range(12, 64)),
        fine_offsets=list(range(67584, 99329, 1024)),
        drift_hz_s=[-2, 2, 0.05],
        prior_snapshot="third/coverage.json",
    ),
    historical_seti_at_home=dict(
        interface="https://setiathome.berkeley.edu/nebula/",
        observed_status="Nebula is offline",
        ingested=0,
    ),
)
(root / "inventory.json").write_text(json.dumps(summary, indent=2) + "\n")
