"""Show the paired event and the individual contributions to both fits."""

from pathlib import Path
import json, csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

base = Path(__file__).resolve().parent / "next"
data = json.loads((base / "pair-profile.json").read_text())
rows = list(csv.DictReader((base / "pair-support.csv").open()))
fig, axes = plt.subplots(
    3,
    3,
    figsize=(12, 9),
    layout="constrained",
    gridspec_kw={"height_ratios": [1, 1, 0.75]},
)
dt = data["dt_s"]
hz = np.array(data["offset_hz"])
half = (hz[1] - hz[0]) / 2
for ax, scan in zip(axes[:2].T.flat, sorted(data["residual"])):
    z = np.array(data["residual"][scan])
    im = ax.imshow(
        z,
        extent=(hz[0] - half, hz[-1] + half, 0, len(z) * dt),
        aspect="auto",
        origin="lower",
        vmin=-3,
        vmax=4,
        cmap="viridis",
    )
    ax.set_title(("Ziel " if int(scan) % 2 else "Referenz ") + scan)
    if scan in ("0047", "0049"):
        pts = [r for r in rows if r["source_scan"] == r["test_scan"] == scan]
        for shift in (-10, 10):
            ax.plot(
                [float(r["offset_hz"]) + shift for r in pts],
                [(int(r["row"]) + 0.5) * dt for r in pts],
                color="white",
                lw=1,
                ls="--",
            )
    if scan in ("0045", "0046"):
        ax.set_ylabel("Zeit ab Start (s)")
    if int(scan) % 2 == 0:
        ax.set_xlabel("Frequenzabstand (Hz)")
fig.colorbar(im, ax=axes[:2, :], label="Normiertes Residuum", shrink=0.8)
fig.suptitle("Green Bank  ·  7.255,237403 MHz  ·  zwei getrennt angepasste Spuren")
axes[2, 0].axis("off")
axes[2, 0].text(0, 0.91, "Beitrag je 6,08 Sekunden", weight="bold", va="top")
axes[2, 0].text(
    0,
    0.72,
    "Balken zeigen die Messwerte entlang\nder angepassten Spur. Der Suchwert\nist die Summe geteilt durch die Wurzel\naus der Anzahl der Messintervalle.",
    va="top",
    linespacing=1.5,
)
for ax, scan in zip(axes[2, 1:], ("0047", "0049")):
    sub = [r for r in rows if r["source_scan"] == r["test_scan"] == scan]
    ax.bar(
        [int(r["row"]) for r in sub],
        [float(r["weighted_residual"]) for r in sub],
        color="#00766d",
    )
    ax.set_ylim(0, 4)
    ax.set_xlabel("Messintervall (ab 0)")
    ax.set_title(f"Ziel {scan}")
    ax.spines[["top", "right"]].set_visible(False)
fig.savefig(base / "pair.png", dpi=160)
