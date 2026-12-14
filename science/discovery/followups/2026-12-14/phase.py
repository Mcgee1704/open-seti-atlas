"""Look for similar residuals at the same recorder position in other blocks."""

from observe import OUT, read, table, load_scan
import observe
from search import MID
from recurrence import series, forced

observe.manifest = read(OUT / "samples.json")
profile = read(OUT / "pair-profile.json")
rows = []
for key in sorted(observe.manifest["0045"]["windows"]):
    if not key.endswith("-f48128"):
        continue
    for scan, (power, center, h) in load_scan("C26", key, None, None).items():
        z = series(power)
        for e in profile["fits"]:
            dt = e["dt_s"]
            df = e["df_hz"]
            slope = e["rate_hz_s"]
            origin = (
                MID
                + e["offset_bin_at_scan_midpoint"]
                + slope
                * (e["start_row"] + e["duration_rows"] / 2 - len(z) / 2)
                * dt
                / df
            )
            result = forced(z, origin, slope, e["duration_rows"], dt, df, True, False)
            rows.append(
                dict(
                    window_id=key,
                    source=e["scan"],
                    test=scan,
                    center_mhz=center,
                    **result,
                )
            )
table(OUT / "pair-recorder.csv", rows)
