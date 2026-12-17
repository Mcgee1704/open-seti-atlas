"""Stage 3. Versioned local measurement memory with deduplicated GBT and ATA records."""

import collections
import csv
import json
import math
import sqlite3

from sky import canonical, require, sha

DDL = """
CREATE TABLE event (id TEXT PRIMARY KEY, field TEXT, scan TEXT, role TEXT, mjd REAL,
 frequency_mhz REAL, slope REAL, seconds REAL, score REAL, marked INTEGER, raw_digest TEXT,
 original TEXT);
CREATE INDEX freq ON event(frequency_mhz);
CREATE TABLE off_library AS SELECT * FROM event WHERE 0;
CREATE TABLE repeat (first_id TEXT, second_id TEXT, separation_hz REAL, seconds_apart REAL, primary key(first_id,second_id));
CREATE TABLE ata (id TEXT, scan TEXT, beam INTEGER, mjd REAL, anchor_mhz REAL, rank INTEGER,
 delta REAL, off_score REAL, ra_hours REAL, dec_deg REAL, spacing_hz REAL, source_hash TEXT,
 primary key(id,scan,beam));
CREATE TABLE model (id TEXT PRIMARY KEY, heldout INTEGER, off_crossing INTEGER, nearby_off INTEGER, predicted REAL);
CREATE TABLE sources (id TEXT PRIMARY KEY, url TEXT);
"""


def read_ata(path, events):
    meta = json.loads((path.parent / "ata-samples.json").read_text())
    bank = collections.defaultdict(dict)
    with path.open(newline="") as f:
        for r in csv.DictReader(f):
            uid, s, beam = r["candidate_id"], r["scan"], r["target_beam"]
            require(
                uid in events and events[uid]["role"] == "ON" and events[uid]["marked"],
                "Unlinked follow-up",
            )
            h = meta[uid][s][beam]
            other = meta[uid][s][str(1 - int(beam))]
            src = events[uid]
            require(
                beam in ("0", "1")
                and int(beam) == h["ibeam"]
                and h["tstart"] == other["tstart"]
                and h["src_dej"] != other["src_dej"]
                and h["source_name"] == "JPLH_ATLAS"
                and h["foff"] > 0,
                "Invalid paired beams",
            )
            require(
                0 <= h["src_raj"] < 24 and -90 <= h["src_dej"] <= 90, "Bad pointing"
            )
            freq = float(r["anchor_mhz"])
            require(
                abs(src["mhz"] - freq) < 1e-8
                and abs(h["center_mhz"] - freq) <= h["foff"]
                and abs(float(r["rate_hz_s"]) - src["rate"]) < 1e-8,
                "Different follow-up frequency or slope",
            )
            margin = float(r["margin"])
            control = float(r["simultaneous_off_score"])
            require(
                math.isfinite(margin)
                and math.isfinite(control)
                and abs(margin - (float(r["on_score"]) - max(0, control))) < 1e-5,
                "Wrong OFF subtraction",
            )
            key = (uid, s, beam)
            offset = int(r["anchor_offset_bins"])
            length = int(r["duration_rows"])
            require((offset, length) not in bank[key], "Repeated control trial")
            bank[key][offset, length] = (margin, control)
    for (uid, s, beam), values in bank.items():
        h = meta[uid][s][beam]
        durations = {d for _, d in values}
        require(
            len(durations) == 2
            and len(values) == 162
            and (uid, s, str(1 - int(beam))) in bank,
            "Incomplete paired control grid",
        )
        best = {
            off: max(values[off, d] for d in durations) for off in range(-480, 481, 12)
        }
        margin, off = best[0]
        rank = sum(v[0] >= margin for v in best.values())
        yield (
            uid,
            s,
            int(beam),
            h["tstart"],
            events[uid]["mhz"],
            rank,
            margin,
            off,
            h["src_raj"],
            h["src_dej"],
            h["foff"] * 1e6,
            h["sha256"],
        )


def remember(groups, ata_paths, dest, guard):
    events = {e["uid"]: e for g in groups.values() for e in g.values()}
    require(len(events) == 6 * len(groups), "Nonunique observations")
    db = sqlite3.connect(dest / "observations.sqlite")
    try:
        db.executescript(DDL)
        db.executemany(
            "INSERT INTO event VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                (
                    k,
                    r["key"],
                    r["scan"],
                    r["role"],
                    r["mid_mjd"],
                    r["mhz"],
                    r["rate"],
                    r["seconds"],
                    r["peak"],
                    r["marked"],
                    r["sha256"],
                    canonical(r["row"]),
                )
                for k, r in events.items()
            ),
        )
        db.executemany(
            "INSERT INTO sources VALUES (?,?)",
            {(r["url"].split("/")[-1], r["url"]) for r in events.values()},
        )
        db.execute(
            "INSERT INTO off_library SELECT * FROM event WHERE role='OFF' AND marked=1"
        )
        with (dest / "off-risk.csv").open() as f:
            db.executemany(
                "INSERT INTO model VALUES (?,?,?,?,?)",
                (tuple(r[:-1] + [r[-1] or None]) for r in list(csv.reader(f))[1:]),
            )
        # Compare distinct GBT visits only, never different reductions of the same visit.
        db.execute("""INSERT INTO repeat SELECT a.id,b.id,abs(a.frequency_mhz-b.frequency_mhz)*1e6,
            (b.mjd-a.mjd)*86400 FROM event a JOIN event b
            ON b.frequency_mhz BETWEEN a.frequency_mhz-0.000010 AND a.frequency_mhz+0.000010
            WHERE a.marked AND b.marked AND a.mjd<b.mjd AND (a.scan!=b.scan OR abs(a.mjd-b.mjd)>0.1)""")
        pairs = {}
        duplicate = 0
        for path in ata_paths:
            guard()
            for r in read_ata(path, events):
                key = r[:3]
                if key in pairs:
                    require(pairs[key] == r, "Conflicting ATA reduction")
                    duplicate += 1
                pairs[key] = r
        db.executemany(
            "INSERT INTO ata VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", pairs.values()
        )
        n, hits = db.execute("SELECT COUNT(*),SUM(marked) FROM event").fetchone()
        require(
            n == len(events) and hits == sum(r["marked"] for r in events.values()),
            "Retention check failed",
        )
        require(
            db.execute("PRAGMA integrity_check").fetchone() == ("ok",),
            "History integrity",
        )
        db.commit()
        return {
            "observations": n,
            "marked": hits,
            "off_library": db.execute("SELECT COUNT(*) FROM off_library").fetchone()[0],
            "same_frequency_pairs": db.execute(
                "SELECT COUNT(*) FROM repeat"
            ).fetchone()[0],
            "on_off_pairs": db.execute(
                "SELECT COUNT(*) FROM repeat r JOIN event a ON r.first_id=a.id JOIN event b ON r.second_id=b.id WHERE a.role!=b.role"
            ).fetchone()[0],
            "ata_followed": len({k[0] for k in pairs}),
            "ata_pairs": len(pairs) // 2,
            "ata_scans": len({k[1] for k in pairs}),
            "ata_repeated_beam_checks": duplicate,
            "ata_nominal_top4": sum(r[2] == 0 and r[5] <= 4 for r in pairs.values()),
            "ata_reverse_top4": sum(r[2] == 1 and r[5] <= 4 for r in pairs.values()),
            "ledger_digest": sha(
                canonical(
                    sorted((k, e["marked"], e["sha256"]) for k, e in events.items())
                ).encode()
            ),
        }
    finally:
        db.close()
