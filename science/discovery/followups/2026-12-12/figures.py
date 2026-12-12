"""Render diagnostic figures from the public result tables."""

import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).parent
BLUE = "#136e88"
ORANGE = "#b65223"
GRAY = "#506271"
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlelocation": "left",
        "axes.titleweight": "bold",
        "svg.fonttype": "none",
        "savefig.dpi": 165,
    }
)


def read(name):
    return json.loads((HERE / name).read_text())


def coarse_figure():
    data = read("coarse.json")
    neighbors = read("neighbor.json")
    scans = sorted(neighbors)
    threshold = data["threshold"]
    scores = np.array(
        [
            [[r["scores"][s][str(k)] for k in (0, 8, 16, 24)] for s in scans]
            for r in data["channels"].values()
        ]
    )
    fig, (a, b) = plt.subplots(
        2, 1, figsize=(8, 6.7), layout="constrained", height_ratios=[1.05, 1]
    )
    counts = (scores > threshold).sum(axis=0)
    x = np.arange(6)
    shades = [BLUE, "#718697", "#a0adb8", "#c2ccd1"]
    for k, color in enumerate(shades):
        offset = (k - 1.5) * 0.18
        bars = a.bar(
            x + offset,
            counts[:, k],
            width=0.16,
            color=color,
            label=["Original", "+8 bins", "+16 bins", "+24 bins"][k],
        )
        if k == 0:
            a.bar_label(bars, padding=2, fontsize=9)
    a.set_title("A   Detector flags depend on the normalization grid")
    a.set_ylabel("Channels above threshold (of 45)")
    labels = [s + "\n" + ("ON" if i % 2 == 0 else "OFF") for i, s in enumerate(scans)]
    a.set_xticks(x, labels)
    a.set_ylim(0, 51)
    a.legend(frameon=False, ncol=4, loc="upper right", fontsize=9)
    a.grid(axis="y", alpha=0.15)
    a.set_axisbelow(True)
    for i, s in enumerate(scans):
        native = neighbors[s]["native"]
        masked = neighbors[s]["mask_ch512"]
        b.plot([masked, native], [i, i], color="#bbc4cb", lw=2, zorder=1)
    b.scatter(
        [neighbors[s]["native"] for s in scans],
        x,
        color=BLUE,
        s=55,
        label="Original patch",
        zorder=3,
    )
    b.scatter(
        [neighbors[s]["mask_ch512"] for s in scans],
        x,
        color=ORANGE,
        marker="D",
        s=30,
        label="Neighbor 512 masked",
        zorder=3,
    )
    b.axvline(threshold, color=GRAY, lw=1, ls="--", label="Model threshold")
    b.set_yticks(x, [label.replace("\n", "  ") for label in labels])
    b.invert_yaxis()
    b.set_xlim(0, 0.40)
    b.set_xlabel("Model score for channel 514")
    b.set_title("B   Sensitivity to the neighboring line at 2062.500 MHz")
    b.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.17),
        ncol=3,
        fontsize=9,
        frameon=False,
    )
    fig.savefig(HERE / "model-diagnostics.png", bbox_inches="tight")
    plt.close(fig)


def fine_figure():
    groups = [
        ("Linear · up to 0.5 Hz/s", read("lines.json")["candidates"]),
        ("Linear · 0.5025–4 Hz/s", read("fast-lines.json")),
    ]
    if (HERE / "curves.json").exists():
        groups.append(("Changing drift rate", read("curves.json")))
    fig, axes = plt.subplots(
        1,
        len(groups),
        figsize=(3.9 * len(groups), 4.4),
        sharey=True,
        layout="constrained",
    )
    xs = []
    ys = []
    for ax, (title, records) in zip(axes, groups):
        for role, marker, color, label in [
            ("swapped", "x", ORANGE, "Swapped pointings"),
            ("target", "o", BLUE, "Target search"),
        ]:
            u = []
            v = []
            for record in records.values():
                best = record[role]["best_template"]
                u.append(best["max_reference_with_neighbors"])
                v.append(min(best["scan_scores"][0 if role == "target" else 1 :: 2]))
            ax.scatter(u, v, c=color, marker=marker, s=20, alpha=0.72, label=label)
            xs.extend(u)
            ys.extend(v)
        ax.set_title(title, fontsize=11)
    xl = (min(-1, min(xs) - 0.3), max(3.5, max(xs) + 0.3))
    yl = (min(0, min(ys) - 0.3), max(7, max(ys) + 0.3))
    for ax in axes:
        ax.set(xlim=xl, ylim=yl, xlabel="Strongest reference score")
        ax.fill_between([xl[0], 3], 6, yl[1], color="#dcebdc", zorder=0)
        ax.text(
            xl[0] + 0.12,
            yl[1] - 0.12,
            "Screening region",
            va="top",
            color="#385a41",
            fontsize=8,
        )
        ax.axhline(6, color=GRAY, ls="--", lw=0.8)
        ax.axvline(3, color=GRAY, ls="--", lw=0.8)
    axes[0].set_ylabel("Weakest of the three target scores")
    axes[-1].legend(
        loc="upper left", bbox_to_anchor=(0, 0.85), fontsize=8, frameon=False
    )
    fig.suptitle(
        "Best recurring track in each of 45 frequency windows",
        fontweight="bold",
        fontsize=14,
    )
    fig.savefig(HERE / "drift-screen.png", bbox_inches="tight")
    plt.close(fig)


def method_figure():
    # Entire image is simulated. Timing mirrors the six published pointing starts.
    starts = np.array([0, 317, 635, 953, 1271, 1588], dtype=float)
    dt = 6.084537002666661
    hz = np.arange(-145, 146) * 2.7939677238464355
    rng = np.random.default_rng(20261212)
    fig, axes = plt.subplots(
        1, 2, figsize=(8.9, 5.2), sharey=True, layout="constrained"
    )
    for s, start in enumerate(starts):
        time = start + (np.arange(49) + 0.5) * dt
        drift = 0.16 * (time - 943.071)
        spectrum = rng.normal(size=(49, len(hz)))
        if s % 2 == 0:
            spectrum += 6 * np.exp(-0.5 * ((hz[None, :] - drift[:, None]) / 3.4) ** 2)
        aligned = np.stack(
            [
                np.interp(hz + delta, hz, row, left=np.nan, right=np.nan)
                for row, delta in zip(spectrum, drift)
            ]
        )
        for a, power in zip(axes, (spectrum, aligned)):
            mesh = a.imshow(
                power,
                origin="lower",
                aspect="auto",
                interpolation="nearest",
                extent=(
                    hz[0] - 1.397,
                    hz[-1] + 1.397,
                    start / 60,
                    (start + 49 * dt) / 60,
                ),
                vmin=-1.5,
                vmax=5.5,
                cmap="viridis",
            )
        axes[1].text(
            1.02,
            (start + 49 * dt / 2) / 60,
            ("ON" if s % 2 == 0 else "OFF"),
            transform=axes[1].get_yaxis_transform(),
            va="center",
            fontsize=9,
        )
    axes[0].set_title("Received frequency")
    axes[1].set_title("After correcting +0.16 Hz/s")
    for a in axes:
        a.set_xlim(-220, 220)
        a.set_ylim(0, 32)
        a.set_xlabel("Frequency offset (Hz)")
    axes[0].set_ylabel("Minutes since first pointing")
    fig.colorbar(
        mesh,
        ax=axes,
        location="bottom",
        shrink=0.72,
        pad=0.06,
        label="Simulated intensity (arbitrary units)",
    )
    fig.suptitle(
        "Simulated line across three target and three reference pointings",
        fontsize=14,
        fontweight="bold",
    )
    fig.savefig(HERE / "drift-method.png", bbox_inches="tight")
    plt.close(fig)


def sensitivity_figure():
    full = read("injections.json")
    sparse = read("temporal-subsample.json")["injections"]
    bench = read("patch-benchmark.json")
    fig, (a, b) = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    amp = [0.02, 0.04, 0.08, 0.16, 0.32]
    cutoff = bench["thresholds"]
    for key, label, color in [
        ("native", "Original patch", GRAY),
        ("median_masked", "Grid / DC variant", BLUE),
    ]:
        counts = [
            sum(r[str(x)][key] > cutoff[key] for r in bench["injected"].values())
            for x in amp
        ]
        a.plot(100 * np.array(amp), counts, marker="o", label=label, color=color)
    a.set(
        xscale="log",
        ylim=(-1.5, 47),
        xlabel="Added power (% of local median)",
        ylabel="Detected at injected channel (of 45)",
    )
    a.set_xticks([2, 4, 8, 16, 32], ["2", "4", "8", "16", "32"])
    a.set_title("A   Coarse-channel model test")
    for rows, field, label, style, color in [
        (full, "drift_recovered", "49 rows · drift", "-", BLUE),
        (sparse, "drift_recovered", "12 rows · drift", "--", ORANGE),
        (full, "fixed_recovered", "49 rows · fixed", "-.", GRAY),
    ]:
        strengths = [0.5, 1, 2, 4, 8]
        counts = [
            sum(
                t[field]
                for r in rows.values()
                for t in r["trials"]
                if t["rate_hz_s"] and t["amplitude"] == x
            )
            for x in strengths
        ]
        b.plot(strengths, counts, marker="o", linestyle=style, color=color, label=label)
    b.set(
        xscale="log",
        ylim=(-0.5, 12.8),
        xlabel="Added power (local scatter units)",
        ylabel="Drifting lines recovered blind (of 12)",
    )
    b.set_xticks([0.5, 1, 2, 4, 8], ["0.5", "1", "2", "4", "8"])
    b.set_title("B   Fine-channel drift search")
    for a in (a, b):
        a.legend(frameon=False, loc="lower right", fontsize=9)
        a.grid(axis="y", alpha=0.15)
    fig.savefig(HERE / "injection-recovery.png", bbox_inches="tight")
    plt.close(fig)


def center_figure():
    evidence = read("receiver-centers.json")
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2), sharey=True, layout="constrained")
    for ax, grid in zip(axes, ("L", "S")):
        for receiver, color, marker in [("L", BLUE, "o"), ("S", ORANGE, "s")]:
            key = f"{receiver}_receiver_at_{grid}_center"
            samples = [
                m for candidate in evidence.values() for m in candidate[key].values()
            ]
            x = np.median([m["profile_offset_hz"] for m in samples], axis=0) / 1000
            values = np.array([m["profile_median_contrast"] for m in samples])
            y = np.median(values, axis=0)
            lo, hi = np.percentile(values, [25, 75], axis=0)
            ax.fill_between(x, lo, hi, color=color, alpha=0.16)
            ax.plot(
                x,
                y,
                color=color,
                marker=marker,
                ms=4,
                label=f"{receiver}-band receiver",
            )
        ax.set_title(f"At {grid}-band subband centers")
        ax.set_xlabel("Offset from center frequency (kHz)")
        ax.axhline(0, color="#9daab0", lw=0.6)
        ax.set_yscale("symlog", linthresh=2)
        ax.grid(axis="y", alpha=0.15)
        ax.set_xticks([-12, -6, 0, 6, 12])
    axes[0].set_ylabel("Median local spectral contrast")
    axes[1].legend(frameon=False, loc="upper right", fontsize=9)
    fig.suptitle(
        "The spectral peak follows the receiver grid", fontweight="bold", fontsize=14
    )
    fig.savefig(HERE / "receiver-centers.png", bbox_inches="tight")
    plt.close(fig)


def observatory_figure():
    rows = read("parkes-summary.json")
    keys = sorted(rows, key=lambda k: rows[k]["fixed"]["start_frequency_mhz"])
    freqs = np.array([rows[k]["fixed"]["start_frequency_mhz"] for k in keys])
    fig, (a, b, c) = plt.subplots(3, 1, figsize=(8, 8), layout="constrained")
    shift = np.array([rows[k]["comet"]["start_frequency_mhz"] for k in keys]) - freqs
    a.scatter(freqs, shift * 1000, s=16, color=BLUE)
    a.set(ylabel="Predicted shift (kHz)", xlabel="Green Bank frequency (MHz)")
    a.set_title("A   Same emitted frequency, different observed frequency")
    for mode, color in [("fixed", GRAY), ("comet", BLUE)]:
        fractions = np.array([rows[k][mode]["center_fraction_by_scan"] for k in keys])
        for roles, marker, fill, offset in [
            (slice(None, None, 2), "o", True, 0.12),
            (slice(1, None, 2), "D", False, -0.12),
        ]:
            v = fractions[:, roles].max(axis=1)
            label = f"{mode} · " + ("target" if fill else "reference")
            b.scatter(
                freqs + offset,
                v * 100,
                marker=marker,
                s=19,
                facecolors=color if fill else "none",
                edgecolors=color,
                linewidth=0.8,
                label=label,
            )
    b.axhline(60, color=ORANGE, ls="--", lw=1, label="Persistence threshold")
    b.set(
        ylabel="Time above threshold (%)",
        xlabel="Green Bank frequency (MHz)",
        ylim=(-3, 68),
    )
    b.set_title("B   Strongest of three October pointings at each center")
    b.legend(fontsize=8, frameon=False, ncol=3, loc="center")
    maxima = read("comet-track.json")["global_maxima"]
    labels = sorted(maxima, key=lambda key: maxima[key]["contrast"], reverse=True)
    c.bar(
        np.arange(20),
        [maxima[k]["contrast"] for k in labels],
        color=[ORANGE if k == "135" else "#a5bbc4" for k in labels],
    )
    c.set_xticks(np.arange(20), labels, rotation=35, fontsize=8)
    c.set(
        ylabel="Maximum ON−OFF contrast",
        xlabel="Scans labeled as target (135 = observed targets)",
    )
    c.set_title("C   Green Bank drift predicted by the comet ephemeris")
    for ax in (a, b, c):
        ax.grid(axis="y", alpha=0.16)
        ax.set_axisbelow(True)
    fig.savefig(HERE / "observatory-comparison.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    if (HERE / "parkes-summary.json").exists():
        observatory_figure()
    coarse_figure()
    if (HERE / "receiver-centers.json").exists():
        center_figure()
    method_figure()
    if (HERE / "fast-lines.json").exists():
        fine_figure()
    if (HERE / "injections.json").exists():
        sensitivity_figure()
