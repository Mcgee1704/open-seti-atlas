"""Indexed archive search for repeat detections in independent observations."""

import csv
import math
import sqlite3
from contextlib import closing
from dataclasses import dataclass

COLUMNS = ("candidate_id", "observation_id", "site", "ra_deg", "dec_deg", "mjd",
           "frequency_hz", "frequency_frame", "snr", "rfi")
SCHEMA = """
CREATE TABLE IF NOT EXISTS detections (
    row_id INTEGER PRIMARY KEY,
    candidate_id TEXT NOT NULL UNIQUE,
    observation_id TEXT NOT NULL,
    site TEXT NOT NULL,
    ra_deg REAL NOT NULL,
    dec_deg REAL NOT NULL,
    mjd REAL NOT NULL,
    frequency_hz REAL NOT NULL,
    frequency_frame TEXT NOT NULL,
    snr REAL NOT NULL,
    rfi INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS frequency_index ON detections(frequency_frame, frequency_hz, mjd);
CREATE VIRTUAL TABLE IF NOT EXISTS sky USING rtree(row_id, x_min, x_max, y_min, y_max, z_min, z_max);
"""


@dataclass(frozen=True)
class Detection:
    candidate_id: str
    observation_id: str
    site: str
    ra_deg: float
    dec_deg: float
    mjd: float
    frequency_hz: float
    frequency_frame: str
    snr: float
    rfi: int

    @classmethod
    def from_csv(cls, row):
        for key in ("candidate_id", "observation_id", "site"):
            if not row[key] or not row[key].strip():
                raise ValueError(f"{key} must be nonempty.")
        ra, dec, mjd, freq, snr = (float(row[key]) for key in ("ra_deg", "dec_deg", "mjd", "frequency_hz", "snr"))
        if not (all(map(math.isfinite, (ra, dec, mjd, freq, snr))) and 0 <= ra < 360 and -90 <= dec <= 90
                and mjd > 0 and freq > 0 and snr >= 0):
            raise ValueError("Invalid sky coordinates, epoch, frequency, or S/N.")
        frame = row["frequency_frame"]
        if frame not in ("barycentric", "topocentric") or row["rfi"] not in ("0", "1"):
            raise ValueError("Expected barycentric/topocentric frequency_frame and rfi=0/1.")
        return cls(row["candidate_id"], row["observation_id"], row["site"], ra, dec, mjd, freq,
                   frame, snr, int(row["rfi"]))

    @property
    def sky_vector(self):
        ra, dec = map(math.radians, (self.ra_deg, self.dec_deg))
        return math.cos(dec) * math.cos(ra), math.cos(dec) * math.sin(ra), math.sin(dec)


def ingest(database, source):
    database.parent.mkdir(parents=True, exist_ok=True)
    total = added = 0
    with closing(sqlite3.connect(database)) as conn, source.open(newline="", encoding="utf-8-sig") as file:
        conn.executescript(SCHEMA)
        rows = csv.DictReader(file)
        if not set(COLUMNS) <= set(rows.fieldnames or []):
            raise ValueError(f"CSV must contain: {', '.join(COLUMNS)}")
        insert = ("INSERT INTO detections(" + ",".join(COLUMNS) + ") VALUES (?,?,?,?,?,?,?,?,?,?) "
                  "ON CONFLICT(candidate_id) DO NOTHING RETURNING row_id")
        with conn:
            for row in rows:
                try:
                    detection = Detection.from_csv(row)
                except (TypeError, ValueError) as error:
                    raise ValueError(f"CSV row {rows.line_num}: {error}") from error
                fields = tuple(getattr(detection, column) for column in COLUMNS)
                saved = conn.execute(insert, fields).fetchone()
                if saved is not None:
                    coords = tuple(v for coordinate in detection.sky_vector for v in (coordinate, coordinate))
                    conn.execute("INSERT INTO sky VALUES (?,?,?,?,?,?,?)", (*saved, *coords))
                    added += 1
                else:
                    existing = conn.execute("SELECT " + ",".join(COLUMNS) + " FROM detections WHERE candidate_id=?",
                                            (detection.candidate_id,)).fetchone()
                    if existing != fields:
                        raise ValueError(f"Conflicting archived candidate ID: {detection.candidate_id}")
                total += 1
    return {"read": total, "added": added, "already_present": total - added}


def correlate(database, candidate_id, radius_deg, tolerance_hz, min_gap_days, window_days):
    limits = radius_deg, tolerance_hz, min_gap_days, window_days
    if not all(map(math.isfinite, limits)) or not (0 < radius_deg <= 180 and tolerance_hz > 0
                                                    and 0 < min_gap_days <= window_days):
        raise ValueError("Invalid sky, frequency or time window.")
    if not database.is_file():
        raise ValueError(f"Archive database does not exist: {database}")
    with closing(sqlite3.connect(database)) as conn:
        conn.row_factory = sqlite3.Row
        raw = conn.execute("SELECT * FROM detections WHERE candidate_id=?", (candidate_id,)).fetchone()
        if raw is None:
            raise ValueError(f"No candidate in archive: {candidate_id}")
        anchor = Detection(*(raw[k] for k in COLUMNS))
        # Unit-vector distance handles wraparound at RA=0 and the poles.
        vector = anchor.sky_vector
        chord = 2 * math.sin(math.radians(radius_deg) / 2)
        box = tuple(v for value in vector for v in (value + chord, value - chord))
        query = """
            SELECT d.* FROM sky JOIN detections AS d USING (row_id)
            WHERE x_min <= ? AND x_max >= ? AND y_min <= ? AND y_max >= ? AND z_min <= ? AND z_max >= ?
              AND frequency_frame = ? AND frequency_hz BETWEEN ? AND ?
              AND mjd BETWEEN ? AND ? AND abs(mjd - ?) >= ? AND observation_id <> ?
              AND (frequency_frame = 'barycentric' OR site = ?)
        """
        matches = {}
        excluded = 0
        for row in conn.execute(query, (*box, anchor.frequency_frame, anchor.frequency_hz - tolerance_hz,
                                       anchor.frequency_hz + tolerance_hz, anchor.mjd - window_days,
                                       anchor.mjd + window_days, anchor.mjd, min_gap_days,
                                       anchor.observation_id, anchor.site)):
            record = Detection(*(row[k] for k in COLUMNS))
            distance = math.dist(vector, record.sky_vector)
            if distance > chord:
                continue
            if record.rfi:
                excluded += 1
                continue
            separation = math.degrees(2 * math.asin(min(1, distance / 2)))
            prior = matches.get(record.observation_id)
            if prior is None or (-record.snr, record.candidate_id) < (-prior["snr"], prior["candidate_id"]):
                matches[record.observation_id] = {**vars(record), "separation_deg": separation,
                                                   "delta_days": record.mjd - anchor.mjd,
                                                   "delta_hz": record.frequency_hz - anchor.frequency_hz}
    # Keep one representative per separated epoch, in chronological order.
    result = []
    for row in sorted(matches.values(), key=lambda row: (row["mjd"], -row["snr"], row["candidate_id"])):
        if not result or row["mjd"] - result[-1]["mjd"] >= min_gap_days:
            result.append(row)
    strengths = [anchor.snr, *(row["snr"] for row in result)]
    ranking_score = math.hypot(*strengths) if not anchor.rfi else None
    return {"anchor": vars(anchor), "matching_observations": len(matches),
            "independent_recurrences": len(result), "excluded_rfi_detections": excluded,
            "ranking_score": ranking_score, "matches": result,
            "search": {"radius_deg": radius_deg, "tolerance_hz": tolerance_hz,
                       "min_gap_days": min_gap_days, "window_days": window_days}}
