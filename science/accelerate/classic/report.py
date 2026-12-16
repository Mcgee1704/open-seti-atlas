"""Publish only aggregate measurements and regenerate the localization chart."""

import argparse
import json
from pathlib import Path

import numpy as np
from bank import HERE, grid
from run import digest, version


def collect(folder):
    def read(name):
        return json.loads((folder / name).read_bytes())

    summary = read("survey/run.json")
    spec = read("survey/grid.json")
    test = read("test.json")
    train = read("train.json")
    sim = read("injections/simulation.json")
    banks = grid("dense")
    if (
        spec["engine_sha256"] != version()
        or sim["engine"] != version()
        or sim["manifest"] != summary["manifest_sha256"]
        or test["model_sha256"] != train["model_sha256"]
        or summary["blocks"] != list(range(13, 64))
        or spec["search"]["mode"] != "dense"
    ):
        raise ValueError("Inconsistent experiment")
    return {
        "date": "2026-12-16",
        "observation_date": "2025-12-18",
        "source_revision": "f2dc9305c3c8690e22b73c61981122ae12c35a5f",
        "engine_sha256": version(),
        "environment": {"cpu": "Intel Core i7-6700K", "gpu": "GeForce GTX 1060 6 GB"},
        "uniform_rates": 31555,
        "union_rates_at_10_decimals": len(
            np.unique(np.round(np.concatenate([t[0] for t in banks]), 10))
        ),
        "distinct_row_paths": len(
            np.unique(np.concatenate([t[2] for t in banks]), axis=0)
        ),
        "width_path_combinations": sum(len(t[1]) for t in banks),
        "grid": spec["search"],
        "run": summary,
        "cpu_check": read("check.json"),
        "simulation_seconds": sim["seconds"],
        "training": train,
        "test": test,
        "review_rows": len((folder / "review.csv").read_text().splitlines()) - 1,
        "review_sha256": digest(folder / "review.csv"),
    }


def plot(results):
    data = results["test"]["by_family"]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="340" viewBox="0 0 900 340" role="img" aria-labelledby="title desc">',
        '<title id="title">Localization of injected patterns</title>',
        '<desc id="desc">Spikes, Gaussian profiles, triplets and periodic pulses. Each row represents 72 synthetic target cases.</desc>',
        '<rect width="900" height="340" fill="#ffffff"/>',
        '<g font-family="DejaVu Sans, sans-serif">',
    ]

    def label(x, y, t, size=16, bold=400):
        out.append(
            f'<text x="{x}" y="{y}" fill="#17344a" font-size="{size}" font-weight="{bold}">{t}</text>'
        )

    label(30, 40, "How often did the search locate the injected pattern?", 24, 700)
    label(
        30,
        68,
        "Four held-out frequency blocks   /   72 target cases per family   /   One observing day",
        15,
    )
    for i, (fam, title) in enumerate(
        zip(
            ("spike", "gaussian", "triplet", "periodic"),
            ("Single spikes", "Gaussian profiles", "Triplets", "Periodic pulses"),
            strict=True,
        )
    ):
        row = data[fam]
        a, n = row["localized"], row["cases"]
        y = 96 + i * 48
        label(30, y + 20, title, 17)
        for width, c in ((540, "#e6edf2"), (540 * a / n, "#116a76")):
            out.append(
                f'<rect x="208" y="{y}" height="26" width="{width:.2f}" fill="{c}"/>'
            )
        label(763, y + 20, f"{a} / {n}", 17, 700)
    label(
        30,
        307,
        "The injected scan and family were given for scoring. No detection threshold was applied.",
        15,
    )
    out += ["</g>", "</svg>"]
    (HERE / "localization.svg").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--collect", type=Path, help="Local directory with a complete reproduction"
    )
    args = p.parse_args()
    f = HERE / "measurements.json"
    if args.collect:
        f.write_text(
            json.dumps(collect(args.collect), indent=2, allow_nan=False) + "\n"
        )
    plot(json.loads(f.read_bytes()))
