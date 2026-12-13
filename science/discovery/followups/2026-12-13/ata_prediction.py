"""Predict the independent ATA comet-frame frequency, including line-center evolution over July scans."""

import argparse, json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
import numpy as np
from search import OLD, HERE, read, write
from murriyang import C_KM_S, velocity
from ata import TARGET


def ephemeris():
    params = dict(
        COMMAND="DES=3I;",
        CENTER="coord@399",
        COORD_TYPE="GEODETIC",
        SITE_COORD="-121.4733333333,40.8175,1.008",
        EPHEM_TYPE="OBSERVER",
        OBJ_DATA="NO",
        MAKE_EPHEM="YES",
        QUANTITIES="20",
        START_TIME="2025-07-08",
        STOP_TIME="2025-07-09",
        STEP_SIZE="1 m",
        CSV_FORMAT="YES",
        CAL_FORMAT="JD",
        EXTRA_PREC="YES",
    )
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urlencode(
        {"format": "json", **{k: "'" + v + "'" for k, v in params.items()}}
    )
    with urlopen(url, timeout=30) as f:
        d = json.load(f)["result"]
    entries = []
    for row in d.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines():
        v = [s.strip() for s in row.split(",")]
        entries.append([float(v[0]) - 2400000.5, float(v[-2])])
    if len(entries) != 1441:
        raise ValueError(len(entries))
    return dict(
        url=url,
        coordinates=params["SITE_COORD"],
        coordinate_source="https://www.seti.org/media/pdgdmhuk/memo96-ata-interface-document-v12.pdf",
        target=next(x.strip() for x in d.splitlines() if "Target body name:" in x),
        mjd_utc_and_range_rate_km_s=entries,
    )


def prediction(mjd, ephem):
    ref = read(OLD / "ephemeris.json")
    h = read(HERE / "samples-ci.json")["0045"]["header"]
    epoch = h["tstart"] + (7 + 6 / 2) * h["tsamp"] / 86400
    vg = velocity(ref, "2025-12-18", epoch)
    ts, rv = np.array(ephem["mjd_utc_and_range_rate_km_s"]).T
    if np.min(mjd) < ts[0] or np.max(mjd) > ts[-1]:
        raise ValueError("outside ephemeris")
    va = np.interp(mjd, ts, rv)
    return TARGET * (1 - va / C_KM_S) / (1 - vg / C_KM_S)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--output", type=Path, required=True)
    o = a.parse_args()
    write(o.output, ephemeris())
