"""Replot the paired ATA comparison and short-duration recovery."""

import csv
import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

base = Path(__file__).parent


def read(path):
    return json.loads(path.read_text())


fig, axes = plt.subplots(2, 1, figsize=(11, 7), layout="constrained")
colors = ["#056c72", "#b6521a"]
with (base / "next/pair/ata-scans.csv").open() as fp:
    scans = list(csv.DictReader(fp))
for beam, label in enumerate(["Ziel", "Simultane Referenz"]):
    values = [float(r["margin"]) for r in scans if int(r["target_beam"]) == beam]
    axes[0].plot(np.arange(1, 42), values, "o-", ms=4, color=colors[beam], label=label)
    if beam == 0:
        i = np.argmax(values)
        axes[0].annotate(
            "Maximum",
            xy=(i + 1, values[i]),
            xytext=(i + 4, values[i] + 0.1),
            arrowprops={"arrowstyle": "->"},
        )
axes[0].set_title("7.255,237403 MHz  ·  ATA am 8. Juli 2025  ·  −0,70 Hz/s", loc="left")
axes[0].set_ylabel("Kontrast zum anderen Strahl")
axes[0].set_xlabel("Messpaar in zeitlicher Reihenfolge")
axes[0].legend(ncol=2, loc="lower right")
axes[0].set_ylim(-0.3, 4.7)
summary = read(base / "next/short-summary.json")
keys = ["1x8", "2x8", "3x8", "1x16", "2x16", "3x16"]
for j, (method, label) in enumerate(
    [("matched", "Bisheriger Filter"), ("short", "Kurzfilter")]
):
    item = summary[method]
    vals = [item["recovered"][k] for k in keys]
    bars = axes[1].bar(
        np.arange(6) + (j - 0.5) * 0.37,
        vals,
        width=0.36,
        color=colors[1 - j],
        label=label,
    )
    axes[1].bar_label(bars)
axes[1].set_xticks(
    range(6), [f"{i * 6.084537:.1f} s · {a}×" for a in (8, 16) for i in (1, 2, 3)]
)
axes[1].set_ylim(0, 395)
axes[1].set_ylabel("Wiedergefunden von 320")
axes[1].set_title(
    "Eingesetzte Testspuren  ·  Dauer und relative Stärke  ·  zweiter Frequenzabschnitt",
    loc="left",
)
axes[1].legend(loc="upper left", ncol=2)
for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.2)
fig.savefig(base / "validation.png", dpi=150)
