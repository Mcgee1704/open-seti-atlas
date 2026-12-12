"""Stack all six Green Bank pointings along the drift predicted for 3I/ATLAS."""

import argparse
from itertools import combinations
import json
from pathlib import Path
import numpy as np
from lines import OFFSETS, file_digest, normalize, template_scores
from archive_windows import fetch_cube

HERE = Path(__file__).parent
C = 299792.458


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wide-cache", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    opt = parser.parse_args()
    base = json.loads((HERE / "lines.json").read_text())
    e = json.loads((HERE / "ephemeris.json").read_text())["2025-12-18"]
    dates, v = np.array(e["mjd_utc_and_range_rate_km_s"]).T
    v0 = np.interp(base["frequency_epoch_mjd"], dates, v)
    archive = base["archive"]
    out = {}
    best = {}
    for key, r in base["candidates"].items():
        if opt.wide_cache:
            power = np.load(opt.wide_cache / (key + ".npy"), allow_pickle=False)[
                :, :, 1404:3205
            ]
        else:
            power = fetch_cube(archive, r, 900)
        if file_digest(power) != r["slice_sha256"]:
            raise ValueError(f"Spectral digest mismatch for {key}")
        times = np.array(
            [
                s["tstart"] + (np.array(r["rows"]) + 0.5) * s["tsamp"] / 86400
                for s in archive.values()
            ]
        )
        velocities = np.interp(times, dates, v)
        freq = r["frequency_mhz"]
        hz = freq * 1e6 * (v0 - velocities) / (C - v0)
        df = archive["0013"]["foff"] * 1e6
        scores = template_scores(normalize(power), np.rint(hz / df).astype(int))[
            :, 1:-1
        ]
        roles = {}
        for on in combinations(range(6), 3):
            off = sorted(set(range(6)) - set(on))
            z = scores[list(on)].mean(axis=0) - scores[off].mean(axis=0)
            i = int(np.argmax(z))
            role = "".join(str(n + 1) for n in on)
            roles[role] = dict(
                mean_target_minus_reference=float(z[i]),
                offset_bin=int(OFFSETS[i]),
                per_scan_scores=scores[:, i].tolist(),
            )
            if role not in best or z[i] > best[role]["contrast"]:
                best[role] = dict(
                    contrast=float(z[i]), id=key, offset_bin=int(OFFSETS[i])
                )
        out[key] = dict(
            min_delta_hz=float(hz.min()), max_delta_hz=float(hz.max()), roles=roles
        )
    opt.output.write_text(
        json.dumps(
            dict(role_135_is_target=True, global_maxima=best, candidates=out),
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
