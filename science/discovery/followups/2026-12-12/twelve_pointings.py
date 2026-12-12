"""Follow channel 514 at fine resolution through both GBT receiver cadences."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import numpy as np
from archive_windows import fetch_cube, read_scan
from lines import file_digest, normalize, search

HERE = Path(__file__).parent
KEY = "GBT-61027-blc21-0013-0002-ch514"


def follow(first_cube, second_cube, first, second, record, epoch):
    all_sources = [*first.values(), *second.values()]
    dt = all_sources[0]["tsamp"]
    df = all_sources[0]["foff"] * 1e6
    if not all(s["tsamp"] == dt and s["foff"] * 1e6 == df for s in all_sources):
        raise ValueError("Receiver sampling differs")
    power = np.concatenate([first_cube, second_cube])
    freq = record["frequency_mhz"]
    shifts = []
    secs = []
    for src in all_sources:
        k = round((freq - src["fch1"]) / src["foff"])
        shifts.append((freq - (src["fch1"] + k * src["foff"])) * 1e6)
        secs.append(
            (src["tstart"] - epoch) * 86400 + (np.arange(power.shape[1]) + 0.5) * dt
        )
    shifts = np.array(shifts)[:, None]
    rates = np.arange(-1000, 1001) / 2000.0
    forward, reverse = search(
        normalize(power), np.array(secs), df, rates, frequency_bias_hz=shifts
    )
    return dict(
        target=forward,
        swapped=reverse,
        second_cube_sha256=file_digest(second_cube),
        grid_corrections_hz=shifts.ravel().tolist(),
        rates=len(rates),
        epoch_mjd=epoch,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--l-cube", type=Path, help="Optional verified wide L-band NPY for channel 514"
    )
    parser.add_argument(
        "--s-cube", type=Path, help="Optional verified wide S-band NPY for channel 514"
    )
    parser.add_argument("--save-s", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    lines = json.loads((HERE / "lines.json").read_text())
    first = lines["archive"]
    record = lines["candidates"][KEY]
    info = json.loads((HERE / "second-zoom-sources.json").read_text())
    second = {k: info[k]["source"] for k in sorted(info)}
    l_cube = np.load(args.l_cube) if args.l_cube else fetch_cube(first, record, 2304)
    expected = json.loads((HERE / "fast-lines.json").read_text())[KEY]["slice_sha256"]
    if file_digest(l_cube) != expected:
        raise ValueError("L-band checksum mismatch")
    if args.s_cube:
        s_cube = np.load(args.s_cube)
    else:
        index = {
            (s, row, b): (start, size)
            for s, v in info.items()
            for row, b, start, size in v["chunks"]
        }
        tasks = [
            (s, src, record["frequency_mhz"], list(range(src["shape"][0])), 2304, index)
            for s, src in second.items()
        ]
        with ThreadPoolExecutor(6) as pool:
            s_cube = np.array(list(pool.map(read_scan, tasks)))
        if args.save_s:
            np.save(args.save_s, s_cube)
    result = follow(l_cube, s_cube, first, second, record, lines["frequency_epoch_mjd"])
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
