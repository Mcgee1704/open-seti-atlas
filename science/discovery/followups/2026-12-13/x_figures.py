"""Visualize real persistent frequencies shared by target and reference pointings."""

import argparse, json
from pathlib import Path
import numpy as np
from figures import plt, save

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    d = o.dir
    data = json.loads((d / "x-control-profiles.json").read_text())
    meta = json.loads((d / "x-controls.json").read_text())
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.6), layout="constrained", sharex=True)
    for ax, k in zip(axes.flat, sorted(data)):
        scans = data[k]
        for s, v in sorted(scans.items()):
            off = int(s) % 2 == 0
            col = "#b46a19" if off else "#126d80"
            ls = "--" if off else "-"
            order = np.argsort(v["delta_hz"])
            x = np.array(v["delta_hz"])[order]
            y = np.array(v["time_median_spectrum"])[order]
            ax.plot(
                x,
                y,
                color=col,
                ls=ls,
                alpha=0.4 if s not in ("0063", "0064") else 1,
                lw=1.6 if s in ("0063", "0064") else 0.8,
                label="Reference 0064"
                if s == "0064"
                else ("Target 0063" if s == "0063" else None),
            )
        ax.set_title(f"{meta[k]['anchor_mhz']:.7f} MHz", loc="left", size=11)
        ax.axvline(0, color="#444444", ls=":", lw=0.7)
        ax.set_xlim(-44, 44)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend(fontsize=8)
    fig.supxlabel("Offset from event midpoint frequency (Hz)")
    fig.supylabel("Time-median log power (local robust units)")
    fig.suptitle(
        "Four apparent X-band repeats show carriers in reference directions", size=15
    )
    save(fig, d / "x-reference-carriers.png")
