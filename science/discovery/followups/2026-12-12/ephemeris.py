"""Retrieve observer range rates for a constant-emitted-frequency follow-up."""

import argparse
from datetime import date, timedelta
from pathlib import Path
import json
from urllib.parse import urlencode
from urllib.request import urlopen


def fetch(day, site):
    coords = {
        "GBT": "-79.839835,38.433121,0.807",
        "Parkes": "148.263514,-32.998403,0.415",
    }[site]
    params = dict(
        COMMAND="DES=3I;",
        CENTER="coord@399",
        COORD_TYPE="GEODETIC",
        SITE_COORD=coords,
        EPHEM_TYPE="OBSERVER",
        OBJ_DATA="NO",
        MAKE_EPHEM="YES",
        QUANTITIES="20",
        START_TIME=day,
        STOP_TIME=str(date.fromisoformat(day) + timedelta(days=1)),
        STEP_SIZE="5 m",
        CSV_FORMAT="YES",
        CAL_FORMAT="JD",
        EXTRA_PREC="YES",
    )
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urlencode(
        {"format": "json", **{k: "'" + v + "'" for k, v in params.items()}}
    )
    result = json.loads(urlopen(url, timeout=45).read())["result"]
    if "$$SOE" not in result:
        raise ValueError(result[:1200])
    rows = result.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    output = []
    for row in rows:
        fields = [s.strip() for s in row.split(",")]
        output.append([float(fields[0]) - 2400000.5, float(fields[-2])])
    if len(output) != 289:
        raise ValueError("Incomplete 24-hour ephemeris")
    description = next(
        s.strip() for s in result.splitlines() if "Target body name:" in s
    )
    return dict(
        site=site,
        coordinates=coords,
        target=description,
        url=url,
        mjd_utc_and_range_rate_km_s=output,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    opt = parser.parse_args()
    pairs = [
        ("2025-12-18", "GBT"),
        ("2025-10-05", "Parkes"),
        ("2025-09-12", "Parkes"),
    ]
    rows = {day: fetch(day, site) for day, site in pairs}
    opt.output.write_text(json.dumps(rows, indent=2, allow_nan=False) + "\n")
