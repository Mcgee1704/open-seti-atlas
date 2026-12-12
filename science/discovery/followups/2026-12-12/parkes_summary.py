"""Join archival Parkes pointings and test target recurrence at common frequency offsets."""

from pathlib import Path
import json

HERE = Path(__file__).parent


def summarize(scans):
    ids = sorted({key for s in scans.values() for key in s["candidates"]})
    rows = {}
    for key in ids:
        pointings = sorted(
            (s for s in scans.values() if key in s["candidates"]),
            key=lambda s: s["mjd"],
        )
        if [s["role"] for s in pointings] != ["ON", "OFF"] * 3:
            raise ValueError(f"Incomplete cadence for {key}")
        out = {}
        for hypothesis in ("fixed", "comet"):
            entries = [s["candidates"][key][hypothesis] for s in pointings]
            profiles = [e["profiles"] for e in entries]
            if any(v is None for profile in profiles for v in profile):
                raise ValueError(f"Insufficient positive finite samples for {key}")
            passes = []
            swapped = []
            for role, results in [(0, passes), (1, swapped)]:
                ref = [p for p in profiles[1 - role :: 2]]
                for i in range(3):
                    if all(
                        p[i]["persistent_excess"] for p in profiles[role::2]
                    ) and not any(v["persistent_excess"] for p in ref for v in p):
                        results.append(i - 1)
            out[hypothesis] = dict(
                passing_offsets=passes,
                swapped_passing_offsets=swapped,
                center_fraction_by_scan=[p[1]["fraction_above_6"] for p in profiles],
                valid_samples=[p[1]["valid_samples"] for p in profiles],
                start_frequency_mhz=entries[0]["start_mhz"],
            )
        rows[key] = out
    return rows


if __name__ == "__main__":
    scans = json.loads((HERE / "parkes.json").read_text())
    rows = summarize(scans)
    if len(rows) != 45:
        raise ValueError("Incomplete coverage")
    (HERE / "parkes-summary.json").write_text(
        json.dumps(rows, indent=2, allow_nan=False) + "\n"
    )
