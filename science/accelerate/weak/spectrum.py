"""Write every baseband power bin, with an optional independent CPU comparison."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from fft_bench import accelerated, compare, compile_lib, host
from overlap import pipeline
from raw_channel import INDEX_SHA256, RATE
from voltage import load


def export(folder, out, verify):
    out.mkdir(exist_ok=False, parents=True)
    lib = compile_lib(out)
    start = time.perf_counter()
    y = pipeline(folder, lambda x: accelerated(x, lib))
    gpu_done = time.perf_counter()
    if not np.isfinite(y).all():
        raise ValueError("Invalid spectral powers")
    source = "gpu"
    check = None
    if verify:
        oracle = host(load(folder))
        check = compare(oracle, y)
        if not check["accepted"]:
            source = "cpu_fallback"
            y = oracle
        cut = check["cut"]
    else:
        cut = 10 * y.mean(dtype=np.float64)
    first_write = time.perf_counter()
    tmp = out / "temporary.npy"
    np.save(tmp, y, allow_pickle=False)
    tmp.replace(out / "power.npy")
    end = time.perf_counter()
    data = {
        "input_index_sha256": INDEX_SHA256,
        "power_sha256": hashlib.sha256(y).hexdigest(),
        "source": source,
        "bins": len(y),
        "sample_rate_hz": RATE,
        "bin_spacing_hz": RATE / len(y),
        "layout": "Unshifted forward FFT, DC at bin 0. Use numpy.fft.fftfreq for baseband offsets.",
        "units": "Sum of squared Fourier magnitudes over both polarizations divided by sample count",
        "threshold_purpose": "Numerical comparison only",
        "threshold": float(cut),
        "crossings": int((y.astype("f8") > cut).sum()),
        "cpu_comparison": check,
        "read_check_gpu_s": gpu_done - start,
        "cpu_comparison_s": first_write - gpu_done,
        "write_s": end - first_write,
        "through_save_s": end - start,
    }
    (out / "spectrum.json").write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(data))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--verify", action="store_true")
    args = p.parse_args()
    export(args.folder, args.output, args.verify)
