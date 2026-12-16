"""Replot measured spectra and the paired localization counts for the local report."""

import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np


def figure(root):
    test = json.loads((root / "repeat/results.json").read_text())
    res = json.loads((root / "frequency/voltage.json").read_text())
    data = np.load(root / "frequency/injected.npz")
    orig = np.load(root / "frequency/original.npz")
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="740" viewBox="0 0 1020 740" role="img" aria-labelledby="name detail">',
        '<title id="name">Weak signals and frequency resolution</title>',
        '<desc id="detail">Recovery by amplitude and two injected lines 0.698 Hz apart.</desc>',
        '<rect width="1020" height="740" fill="#ffffff"/>',
        '<g font-family="DejaVu Sans,sans-serif">',
    ]
    ink, base, teal, orange, grid = (
        "#132d46",
        "#416580",
        "#087d72",
        "#bd491b",
        "#d8e2eb",
    )

    def label(x, y, t, size=16, bold=400, color=ink, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{bold}" font-size="{size}" fill="{color}">{escape(str(t))}</text>'
        )

    def line(x, y, x1, y1, color=grid, w=1):
        out.append(
            f'<line x1="{x1}" x2="{x}" y1="{y1}" y2="{y}" stroke="{color}" stroke-width="{w}"/>'
        )

    label(38, 42, "How many weak tracks can we locate?", 26, 700)
    label(
        38,
        71,
        "blc26  ·  128 injections per level  ·  Three target scans and three reference scans",
        17,
        400,
        base,
    )
    for k, color, title, x in [
        ("cautious", teal, "Stricter cutoff", 310),
        ("normal", base, "Standard trial cutoff", 610),
    ]:
        line(x, 101, x + 28, 101, color, 10)
        label(x + 39, 106, title, 15)
    for i, lev in enumerate(("0.4", "0.65", "0.85", "1.05")):
        y = 137 + 47 * i
        label(38, y + 11, lev + " × noise scale", 16, 600)
        for j, (group, color) in enumerate([(test["cautious"], teal), (test, base)]):
            n = group["recovery"]["repeat"]["recovered_by_amplitude"][lev]
            x = 212 + 684 * n / 128
            line(212, y + j * 17, 896, y + j * 17, "#eef2f6", 10)
            if n:
                line(212, y + j * 17, x, y + j * 17, color, 10)
            label(x + 10, y + j * 17 + 5, n, 14, 700, color)
    label(
        38,
        339,
        "Of 1,024 simulated controls, 2 passed the stricter cutoff and 21 passed the standard cutoff.",
        15,
    )
    line(38, 364, 982, 364)
    label(38, 403, "Two artificial tones 0.698 Hz apart", 26, 700)
    label(
        38,
        432,
        "blc23  ·  14.32 s of voltages  ·  Both transforms use the same observing time",
        17,
        400,
        base,
    )

    def x(v):
        return 100 + (v + 4.191) * 858 / 8.382

    def y(v):
        return 663 - 5.8 * (v + 10)

    for i in [-10, 0, 10, 20]:
        line(100, y(i), 958, y(i))
        label(87, y(i) + 5, str(i) + " dB", 14, 400, base, "end")
    for i in [-4, -3, -2, -1, 0, 1, 2, 3, 4]:
        label(x(i), 685, i, 14, 400, base, "middle")
    label(
        529,
        715,
        "Offset from the coarse channel center in Hz",
        16,
        400,
        ink,
        "middle",
    )
    median = np.median(orig["fine"])
    for pos, color, t in [
        (106, orange, "2.794 Hz per bin"),
        (375, teal, "0.06985 Hz per bin"),
        (678, "#7c8e9d", "Control without tones"),
    ]:
        line(pos, 459, pos + 28, 459, color, 3)
        label(pos + 37, 464, t, 15)
    for sample, color, stroke in ((orig, "#a4b5c3", 1.3), (data, teal, 2.1)):
        z = 10 * np.log10(sample["fine"] / median)
        pts = " ".join(
            f"{x(i * res['fine_bin_hz']):.2f},{y(np.clip(z[i + 180], -10, 22)):.2f}"
            for i in range(-60, 61)
        )
        out.append(
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{stroke}"/>'
        )
    z = 10 * np.log10(data["short"] / median)
    for i in [-1, 0, 1]:
        a, b = [x((i + j) * res["reference_bin_hz"]) for j in [-0.5, 0.5]]
        line(a, y(z[4 + i]), b, y(z[4 + i]), orange, 2.5)
        if i < 1:
            line(b, y(z[4 + i]), b, y(z[i + 5]), orange, 2.5)
    out += ["</g>", "</svg>"]
    (root / "resolution.svg").write_text("\n".join(out))


if __name__ == "__main__":
    figure(Path(sys.argv[1]))
