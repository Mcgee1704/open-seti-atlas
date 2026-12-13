"""Reproduce the result and method figures from the public tables; no telescope download required."""

import argparse, csv, gzip, json
from pathlib import Path
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"baseline": "#667481", "expanded": "#c77518", "shape": "#067481"}
LABEL = {
    "baseline": "Previous search",
    "expanded": "More durations",
    "shape": "Spectral-shape fit",
}


def save(fig, path):
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def recovery(d):
    rows = list(csv.DictReader((d / "operating-points.csv").open()))
    fig, ax = plt.subplots(2, 2, figsize=(10, 6.6), sharey=True, layout="constrained")
    for i, band in enumerate(("Ci", "Xi")):
        for j, amp in enumerate(("4", "8")):
            a = ax[i, j]
            for m in LABEL:
                data = sorted(
                    (
                        r
                        for r in rows
                        if r["band"] == band
                        and r["mode"] == "posthoc_equal_6_of_128"
                        and r["amplitude"] == amp
                        and r["method"] == m
                    ),
                    key=lambda r: int(r["duration_rows"]),
                )
                a.plot(
                    [int(r["duration_rows"]) * 6.084537 for r in data],
                    [100 * int(r["recovered"]) / int(r["total"]) for r in data],
                    "o-",
                    label=LABEL[m],
                    color=COLORS[m],
                )
            a.set_title(
                f"{'C' if i == 0 else 'X'} receiver · injected power {amp} × row scatter",
                loc="left",
                size=11,
            )
            a.set_ylim(-4, 105)
            a.grid(axis="y", alpha=0.2)
            a.spines[["top", "right"]].set_visible(False)
            if i == 1:
                a.set_xlabel("Injected duration (seconds)")
            if j == 0:
                a.set_ylabel("Localized recovery (%)")
    ax[0, 0].legend(fontsize=8)
    fig.suptitle(
        "Short-line recovery at 6 exceedances in 128 reference windows", size=15
    )
    save(fig, d / "recovery.png")


def method(d):
    rng = np.random.default_rng(216)
    nt = 24
    x = np.arange(-27, 28)
    t = np.arange(nt)
    raw = rng.normal(0, 0.35, (nt, len(x)))
    active = (t >= 7) & (t < 15)
    slope = 1.5
    origin = -2.0
    for i in np.flatnonzero(active):
        sub = (np.arange(9) + 0.5) / 9 - 0.5
        raw[i] += 3 * np.mean(
            np.sinc(x[:, None] - origin - slope * (i - 11 + sub)) ** 2, axis=1
        )
    aligned = np.stack(
        [
            np.interp(x + origin + slope * (i - 11), x, row, left=np.nan, right=np.nan)
            for i, row in enumerate(raw)
        ]
    )
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.8), layout="constrained")
    for a, z, title in zip(
        ax[:2], (raw, aligned), ("1  Measure a drift", "2  Align its frequency")
    ):
        a.imshow(
            z,
            origin="lower",
            extent=(x[0] - 0.5, x[-1] + 0.5, -0.5, nt - 0.5),
            aspect="auto",
            cmap="viridis",
            vmin=-0.6,
            vmax=2,
        )
        a.set(
            xlabel="Relative frequency (bins)", ylabel="Integration number", title=title
        )
    ax[0].plot(
        origin + slope * (t[active] - 11), t[active], color="white", lw=1, ls="--"
    )
    ax[1].axvline(0, color="white", ls="--", lw=1)
    ax[2].plot(t, aligned[:, len(x) // 2], color=COLORS["shape"])
    ax[2].axvspan(6.5, 14.5, color="#d89d39", alpha=0.28)
    ax[2].set(
        title="3  Fit start and duration",
        xlabel="Integration number",
        ylabel="Aligned power (illustrative units)",
    )
    fig.suptitle(
        "Synthetic example · the injected signal is active for eight integrations",
        size=14,
    )
    save(fig, d / "method.png")


def measured(d):
    with gzip.open(d / "waterfall.json.gz", "rt") as f:
        data = json.load(f)
    e = data["selection"]
    fig, axes = plt.subplots(
        2, 3, figsize=(11.5, 6.2), sharex=True, sharey=True, layout="constrained"
    )
    order = sorted(data["scans"])
    order = order[::2] + order[1::2]
    for ax, s in zip(axes.flat, order):
        m = data["scans"][s]
        z = np.array(m["normalized_power"])
        x = np.array(m["relative_hz"])
        dx = x[1] - x[0]
        dt = m["dt_s"]
        im = ax.imshow(
            z,
            origin="lower",
            extent=(x[0] - dx / 2, x[-1] + dx / 2, 0, len(z) * dt),
            aspect="auto",
            cmap="cividis",
            vmin=-2.5,
            vmax=3.5,
        )
        ax.set_title(f"{m['role']} · {s}")
        ax.axvline(0, color="white", lw=0.6, ls=":")
        if s == e["scan"]:
            tm = (e["start_row"] + np.arange(e["duration_rows"]) + 0.5) * dt
            ax.plot(
                (tm - tm.mean()) * e["rate_hz_s"],
                tm,
                ls="--",
                color="#fa9974",
                lw=1.5,
                label="Selected track",
            )
            ax.legend(fontsize=7)
    for ax in axes[-1]:
        ax.set_xlabel("Frequency offset (Hz)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Seconds from scan start")
    fig.colorbar(im, ax=axes, shrink=0.8, label="Normalized log power (robust units)")
    fig.suptitle(
        f"Measured GBT spectra · zero offset = {data['frequency_mhz']:.9f} MHz", size=14
    )
    save(fig, d / "waterfall.png")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dir", type=Path, default=Path(__file__).parent)
    o = p.parse_args()
    recovery(o.dir)
    method(o.dir)
    measured(o.dir)
