"""Draw the frequency-control experiment and independent published interference ranges."""

import argparse, csv, json
from pathlib import Path
import numpy as np
from figures import plt, save


def external(d):
    fig, axes = plt.subplots(
        1, 3, figsize=(11.5, 3.8), layout="constrained", sharey=True
    )
    for ax, (source, title) in zip(
        axes,
        [
            ("ata-events.csv", "Fixed frequency · 41 scans"),
            ("ata-comet-events.csv", "Comet frame · 6 scans"),
            ("ata-radial-events.csv", "Relativistic radial factor · 6 scans"),
        ],
    ):
        with (d / source).open() as fp:
            records = list(csv.DictReader(fp))
        for beam, color in [("1", "#9ea7b0"), ("0", "#116a78")]:
            values = {
                k: max(
                    float(r["margin"])
                    for r in records
                    if r["target_beam"] == beam and int(r["anchor_offset_bins"]) == k
                )
                for k in range(-480, 481, 12)
            }
            x = np.array(sorted(values))
            v = [values[k] for k in x]
            ax.scatter(
                x * 1.9073486328125,
                v,
                s=10,
                color=color,
                alpha=0.72,
                label="Target beam" if beam == "0" else "Swapped beams",
            )
            if beam == "0":
                rank = sum(a >= values[0] for a in v)
                ax.scatter(
                    [0], [values[0]], s=70, color="#d6651a", marker="D", zorder=4
                )
                ax.text(
                    0.04,
                    0.04,
                    f"Target frequency ranks {rank}/81",
                    transform=ax.transAxes,
                    fontsize=9,
                )
        ax.set_title(title, size=10)
        ax.set_xlabel("Offset from prediction (Hz)")
        ax.grid(axis="y", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Best target-minus-reference score")
    axes[-1].legend(loc="upper right", fontsize=8)
    fig.suptitle(
        "Independent ATA observations of the 7466.285543 MHz GBT event", size=14
    )
    save(fig, d / "ata-control-ranks.png")


def masks(d):
    raw = json.loads((d / "ata-mask-source.json").read_text())
    data = list(csv.DictReader((d / "ata-mask-crossmatch.csv").open()))
    fig, ax = plt.subplots(figsize=(11, 2.4), layout="constrained")
    for a, b in raw["ranges"]:
        if a < 2065 and b > 1891:
            ax.axvspan(a, b, color="#d49b4a", alpha=0.30)
    for i, r in enumerate(data):
        f = float(r["center_mhz"])
        within = r["inside_published_ATA_mask"] == "True"
        ax.plot(
            f,
            0.65 if within else 0.3,
            "|",
            markersize=16,
            color="#925309" if within else "#116a78",
        )
    ax.set_xlim(1890, 2066)
    ax.set_ylim(0, 1.15)
    ax.set_yticks([0.3, 0.65], ["Outside", "Inside"])
    ax.set_xlabel("Registered GBT received frequency (MHz)")
    ax.set_title(
        "16 of 45 original frequencies lie in interference ranges published for the ATA",
        loc="left",
        size=13,
    )
    ax.spines[["top", "right", "left"]].set_visible(False)
    save(fig, d / "frequency-masks.png")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    external(o.dir)
    masks(o.dir)
