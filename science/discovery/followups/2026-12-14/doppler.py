"""Compare the two fitted GBT anchors with a constant emitted frequency following 3I."""

from observe import HERE, OLD, read, write
from murriyang import C_KM_S, velocity

day = "2025-12-18"
ephemeris = read(OLD.parent / "2026-12-12/ephemeris.json")
manifest = read(HERE / "next/samples.json")
profile = read(HERE / "next/pair-profile.json")
rows = []
for event in profile["fits"]:
    scan = event["scan"]
    h = manifest[scan]["header"]
    t = (event["start_row"] + event["duration_rows"] / 2) * h["tsamp"]
    epoch = h["tstart"] + t / 86400
    freq = (
        event["center_mhz"] * 1e6
        + event["offset_bin_at_scan_midpoint"] * event["df_hz"]
        + event["rate_hz_s"] * (t - h["shape"][0] * h["tsamp"] / 2)
    )
    v = velocity(ephemeris, day, epoch)
    if not rows:
        rest = freq / (1 - v / C_KM_S)
    slope = (
        -rest
        * (
            velocity(ephemeris, day, epoch + 150 / 86400)
            - velocity(ephemeris, day, epoch - 150 / 86400)
        )
        / (300 * C_KM_S)
    )
    rows.append(
        dict(
            scan=scan,
            mjd=epoch,
            fit_hz=freq,
            fit_hz_s=event["rate_hz_s"],
            predicted_hz=rest * (1 - v / C_KM_S),
            predicted_hz_s=slope,
        )
    )
first, second = rows
write(
    HERE / "next/pair-doppler.json",
    dict(
        source=ephemeris[day]["url"],
        model="constant emitted frequency, first-order topocentric radial Doppler factor, anchored on 0047",
        measurements=rows,
        elapsed_s=(second["mjd"] - first["mjd"]) * 86400,
        predicted_change_hz=second["predicted_hz"] - first["predicted_hz"],
        fitted_change_hz=second["fit_hz"] - first["fit_hz"],
    ),
)

import observe
from recurrence import series, forced
from search import MID

assert observe.OUT == HERE / "next", "Run with --next"
observe.manifest = manifest
tests = []
for scan, (power, center, h) in observe.load_scan(
    "C26", "C26-b20-f48128", None, None
).items():
    dt = h["tsamp"]
    epoch = h["tstart"] + len(power) * dt / 2 / 86400
    freq = rest * (1 - velocity(ephemeris, day, epoch) / C_KM_S)
    slope = (
        -rest
        * (
            velocity(ephemeris, day, epoch + 150 / 86400)
            - velocity(ephemeris, day, epoch - 150 / 86400)
        )
        / (300 * C_KM_S)
    )
    df = h["foff"] * 1e6
    origin = MID + (freq - center * 1e6) / df
    for length in (6, 8):
        result = forced(series(power), origin, slope, length, dt, df, True, True)
        tests.append(
            dict(
                scan=scan,
                center_hz=freq,
                rate_hz_s=slope,
                length=length,
                covered=result is not None,
                score=result["score"] if result else None,
                trials=result["valid_trials"] if result else 0,
            )
        )
observe.table(HERE / "next/pair-prediction.csv", tests)
