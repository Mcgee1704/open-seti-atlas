"""Stage 6. Build a deterministic public atlas from aggregate fields only."""

import csv
import datetime as dt
import itertools
import json
import re
import sqlite3
import tempfile
from pathlib import Path

from sky import FAMILIES, LEVELS, SCANS, canonical, digest, require, sha

HERE = Path(__file__).resolve().parent
PUBLIC = ("index.html", "summary.json", "preview.svg")


def night(mjd):
    return str(dt.date(1858, 11, 17) + dt.timedelta(days=int(mjd)))


def pointing_table(db, root, files):
    pts = {p["scan"]: p for p in json.loads((HERE / "pointings.json").read_text())}
    require(set(pts) == set(SCANS), "Missing pointing")
    for f in files:
        if Path(f).name != "samples.json":
            continue
        scans = json.loads((root / f).read_bytes())
        for s, p in pts.items():
            h = scans[s]["header"]
            require(
                h["url"] == p["url"]
                and h["etag"] == p["etag"]
                and h["tstart"] == p["mjd"],
                "Unverified scan direction",
            )
    rows = []
    for s in SCANS:
        p = pts[s]
        num, marks = db.execute(
            "SELECT count(*),sum(marked) FROM event WHERE scan=?", (s,)
        ).fetchone()
        require(num >= 32, "Insufficient aggregation")
        rows.append(
            {
                "site": "GBT",
                "day": night(p["mjd"]),
                "role": "Target" if int(s) % 2 else "Control",
                "label": "Scan " + s,
                "ra": round(15 * p["ra_hours"], 5),
                "dec": round(p["dec_deg"], 5),
                "count": num,
                "marks": marks,
                "visits": 1,
            }
        )
    sql = """WITH sky AS (SELECT scan,beam,CAST(mjd AS INTEGER) AS night,ra_hours,dec_deg,
        count(*) AS n,sum(rank<=4) AS flags FROM ata GROUP BY scan,beam,night,ra_hours,dec_deg)
        SELECT night,beam,avg(ra_hours)*15,avg(dec_deg),sum(n),sum(flags),count(*),
        max(ra_hours)-min(ra_hours),max(dec_deg)-min(dec_deg)
        FROM sky GROUP BY night,beam ORDER BY night,beam"""
    for day, beam, ra, dec, num, marks, visits, dx, dy in db.execute(sql):
        require(
            dx * 15 < 1 and dy < 1 and num >= 8,
            "Split new ATA region or withhold small aggregates",
        )
        rows.append(
            {
                "site": "ATA",
                "day": night(day),
                "role": "Control" if beam else "Target",
                "label": "Beam " + str(beam),
                "ra": round(ra, 5),
                "dec": round(dec, 5),
                "count": num,
                "marks": marks,
                "visits": visits,
            }
        )
    require(
        all(
            0 <= r["ra"] < 360
            and -90 <= r["dec"] <= 90
            and 0 <= r["marks"] <= r["count"]
            for r in rows
        ),
        "Bad sky aggregate",
    )
    return rows


def numeric(d, names):
    data = {name: d[name] for name in names.split() if name in d}
    require(
        all(type(v) in (float, int) for v in data.values()), "Numeric aggregates only"
    )
    return data


def outcomes(d):
    result = numeric(d, "correct trials control_marks")
    for k, labels in [("by_shape", FAMILIES), ("by_strength", map(str, LEVELS))]:
        result[k] = {label: d[k][label] for label in labels}
        require(
            all(
                len(x) == 2 and all(type(v) == int for v in x) and 0 <= x[0] <= x[1]
                for x in result[k].values()
            ),
            "Invalid recovery counts",
        )
    return result


def review_counts(snapshot):
    def flags(name):
        with (snapshot / name).open(newline="") as stream:
            return {
                r["id"]
                for r in csv.DictReader(stream)
                if r["primary"] == "0" and r["auxiliary"] == "1"
            }

    first = flags("patterns.csv")
    second = flags("shadow.csv") if (snapshot / "shadow.csv").exists() else set()
    return {
        "distinct_additions": len(first | second),
        "overlap": len(first & second),
        "generated_only": len(second - first),
    }


def aggregate(snapshot, root):
    m = json.loads((snapshot / "measurements.json").read_text())
    meta = json.loads((snapshot / "manifest.json").read_text())["meta"]
    db = sqlite3.connect(
        (snapshot / "observations.sqlite").as_uri() + "?mode=ro", uri=True
    )
    try:
        rows = pointing_table(db, root, meta["inputs"])
    finally:
        db.close()
    for name in meta["inputs"]:
        dt.date.fromisoformat(name.split("/")[0])
    h = numeric(
        m["history"],
        "observations marked off_library same_frequency_pairs on_off_pairs ata_followed ata_pairs ata_scans ata_repeated_beam_checks ata_nominal_top4 ata_reverse_top4",
    )
    require(
        sum(r["count"] for r in rows if r["site"] == "GBT") == h["observations"]
        and sum(r["marks"] for r in rows if r["site"] == "GBT") == h["marked"]
        and sum(r["count"] for r in rows if r["site"] == "ATA") == 2 * h["ata_pairs"],
        "Sky totals disagree",
    )
    risk = numeric(
        m["risk"],
        "groups train test off_positive off_near_on brier constant_brier heldout_off",
    )
    day = dt.date.fromisoformat(meta["section"].split("/")[0])
    measured = "windows primary_kept extra_windows additional_only new_on new_off"
    ref = m["reference"]
    fixed = m["fixed"]
    adaptive = m["adaptive"]
    trials = []
    if ref["status"] == "checked":
        trials.append(dict(name="Straight", **outcomes(ref)))
        for title, entry in [
            ("Pooled", fixed["pooled"]),
            ("Separate shapes", fixed),
            ("Generated", adaptive),
        ]:
            ci = entry["gain_ci"]
            require(
                ci is None
                or (
                    len(ci) == 2
                    and all(type(v) in (int, float) and 0 <= v <= 1 for v in ci)
                ),
                "Invalid interval",
            )
            trials.append(
                dict(
                    name=title,
                    gain_ci=ci,
                    **outcomes(entry["union"]),
                    **numeric(entry, "gain more_controls variants"),
                )
            )
        require(
            all(
                a["correct"] <= b["correct"]
                and a["control_marks"] <= b["control_marks"]
                for a, b in itertools.pairwise(trials)
            ),
            "Lost reference flags",
        )
    splits = "development calibration evaluation"
    return {
        "schema": 1,
        "section_day": str(day),
        "archive_through": max(k.split("/")[0] for k in meta["inputs"]),
        "sky": rows,
        "history": h,
        "risk": risk,
        "review": review_counts(snapshot),
        "patterns": numeric(fixed["measured"], measured),
        "shadow": numeric(adaptive.get("measured", {}), measured),
        "splits": numeric(m["splits"], splits),
        "blocks": numeric(m["blocks"], splits),
        "trial": trials,
    }


def preview(data):
    h = data["history"]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="420" viewBox="0 0 1000 420" font-family="sans-serif" fill="#e1eff8" role="img" aria-label="GBT and ATA pointing groups on a right ascension and declination grid">',
        '<rect width="1000" height="420" rx="14" fill="#081826"/>',
        '<text x="54" y="52" font-size="26">Open SETI Atlas   /   Observing fields</text>',
        f'<text x="54" y="84" font-size="17" fill="#aec6d6">{h["observations"]:,} GBT windows   ·   {h["marked"]:,} primary marks   ·   {h["ata_pairs"]:,} ATA paired checks</text>',
    ]
    for i in range(9):
        x = 72 + i * 107
        parts.extend(
            [
                f'<path d="M{x} 112v230" stroke="#294153"/>',
                f'<text x="{x}" y="369" text-anchor="middle">{24 - 3 * i}h</text>',
            ]
        )
    for i in range(5):
        y = 112 + i * 57.5
        parts.extend(
            [
                f'<path d="M72 {y}h856" stroke="#294153"/>',
                f'<text x="60" y="{y + 5}" text-anchor="end">{90 - i * 45}°</text>',
            ]
        )
    for r in data["sky"]:
        x = 928 - r["ra"] * 856 / 360
        y = 227 - r["dec"] * 230 / 180
        color = "#59e4c2" if r["site"] == "GBT" else "#ffc076"
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6" fill="{color}"/>')
    parts.append(
        '<text x="570" y="209" fill="#59e4c2">Green Bank</text><text x="310" y="281" fill="#ffc076">Allen Telescope Array</text><text x="500" y="402" text-anchor="middle" fill="#aec6d6">Right ascension   ·   Markers show pointings, not signal locations</text></svg>'
    )
    return "".join(parts)


def render(snapshot, state, root):
    data = aggregate(snapshot, root)
    payload = canonical(data)
    require(
        not re.search(r"[/\\<>]|GBT-\d|C26-b|[a-f0-9]{32}", payload),
        "Unexpected data in export",
    )
    html = (HERE / "atlas_template.html").read_text().replace("__DATA__", payload)
    files = {
        "summary.json": json.dumps(data, indent=2, sort_keys=True) + "\n",
        "index.html": html,
        "preview.svg": preview(data),
    }
    directory = state / "reports"
    directory.mkdir(exist_ok=True)
    target = directory / sha(canonical(files).encode())
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=state) as d:
            for name, text in files.items():
                (Path(d) / name).write_text(text)
            Path(d).rename(target)
    require(
        {p.name for p in target.iterdir()} == set(PUBLIC)
        and all(digest(target / n) == sha(v.encode()) for n, v in files.items()),
        "Corrupt export",
    )
    return target
