"""Generate the comparison directly from published measurements."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

base = Path(__file__).resolve().parent


def rows(name):
    with (base / name).open() as fp:
        return list(csv.DictReader(fp))


s = rows("s-check.csv")
e = rows("events.csv")
fig, ax = plt.subplots(2, 1, figsize=(10, 7), layout="constrained")
colors = {"ON": "#00766d", "OFF": "#b44c10"}
for i, r in enumerate(s):
    ax[0].scatter(
        i,
        float(r["score"]),
        c=colors[r["role"]],
        marker="o" if r["previously_missing"] == "True" else "x",
        s=50,
    )
ax[0].set_xticks(
    [2.5, 8.5, 14.5, 20.5], [r["candidate_id"].split("-")[-1] for r in s[::6]]
)
for x in [5.5, 11.5, 17.5]:
    ax[0].axvline(x, color="#d8dfe3")
ax[0].axhline(float(s[0]["threshold"]), color="#404f62", ls="--")
ax[0].set_ylim(0, 17)
ax[0].set_title(
    "S  ·  0029–0034 je Kanal   /   Kreis = neu, Kreuz = zuvor gemessen", loc="left"
)
ax[0].set_ylabel("Wert am L-Band-Anker")
for role, label in [("ON", "Ziel"), ("OFF", "Referenz")]:
    data = [r for r in e if r["role"] == role]
    ax[1].scatter(
        [float(r["center_mhz"]) for r in data],
        [float(r["score"]) for r in data],
        s=7,
        color=colors[role],
        alpha=0.6,
        label=label,
    )
ax[1].axhline(float(e[0]["threshold"]), ls="--", color="#404f62", label="Prüfschwelle")
ax[1].set_yscale("log")
ax[1].set_title("C  ·  blc26   /   Maximum pro Fenster und Messung", loc="left")
ax[1].set_xlabel("Fenstermitte (MHz)")
ax[1].set_ylabel("Suchwert (logarithmisch)")
ax[1].legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2))
for a in ax:
    a.spines[["top", "right"]].set_visible(False)
    a.grid(axis="y", alpha=0.2)
fig.savefig(base / "comparison.png", dpi=155)

import json

profile = json.loads((base / "profile.json").read_text())
fig, axes = plt.subplots(
    2, 3, figsize=(11, 6), sharex=True, sharey=True, layout="constrained"
)
dt = profile["dt_s"]
hz = np.array(profile["offset_hz"])
half = (hz[1] - hz[0]) / 2
lead = profile["candidate"]
for ax, scan in zip(axes.T.flat, sorted(profile["residual"])):
    z = np.array(profile["residual"][scan])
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
    if scan == lead["scan"]:
        t = (profile["start_row"] + np.array([0, profile["duration_rows"]])) * dt
        track = (t - t.mean()) * lead["rate_hz_s"]
        for shift in (-10, 10):
            ax.plot(track + shift, t, color="white", lw=1, ls="--")
fig.colorbar(im, ax=axes, label="Normiertes Residuum", shrink=0.8)
fig.suptitle(
    f"Green Bank · {lead['anchor_mhz']:.6f} MHz · gestrichelt: Bereich der angepassten Spur"
)
fig.supxlabel("Abstand von der Ereignisfrequenz (Hz)")
fig.supylabel("Sekunden ab Messbeginn")
fig.savefig(base / "waterfall.png", dpi=150)
