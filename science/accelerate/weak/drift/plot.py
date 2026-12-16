"""Generate the comparison chart from the separate confirmation experiment."""

import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape


def plot(root):
    data = json.loads((root / "confirm/results.json").read_bytes())
    std, strict = (data[m] for m in ("ordinary", "cautious"))
    base = "#152f45"
    dim = "#506679"
    colors = ["#416987", "#965206", "#097d72"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="578" viewBox="0 0 1000 578" role="img" aria-labelledby="title description">',
        '<title id="title">Drift recovery and review counts</title>',
        '<desc id="description">The combined list keeps the original search alongside the drift results.</desc>',
        '<rect width="1000" height="578" fill="#ffffff"/>',
        '<g font-family="DejaVu Sans,sans-serif">',
    ]

    def text(x, y, t, size=16, color=base, bold=False, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(t))}</text>'
        )

    def bar(x, y, width, height, color):
        svg.append(
            f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height}" rx="2" fill="{color}"/>'
        )

    def num(x):
        return f"{x:,}"

    text(32, 42, "Which tracks does the combined search find?", 29, bold=True)
    text(
        32,
        72,
        "Confirmation with 4,096 artificial lines added to Green Bank voltages",
        18,
        dim,
    )
    for x, label, col in zip(
        [32, 277, 622],
        [
            "No drift correction",
            "Priority list",
            "Full combined list",
        ],
        colors,
        strict=True,
    ):
        bar(x, 98, 19, 12, col)
        text(x + 26, 111, label, 16)
    text(32, 155, "Localized at both ends of the observation", 21, bold=True)
    text(962, 155, "1,024 injections per level", 16, dim, anchor="end")
    for j in range(4):
        y = 177 + j * 63
        orig = std["both_ends"]["per_level"][j]
        text(32, y + 21, f"0.0{3 + j}%", 18, bold=True)
        for k, value in enumerate(
            [orig["zero"], strict["both_ends"]["per_level"][j]["union"], orig["union"]]
        ):
            x = 149
            h = y + 16 * k
            bar(x, h, 745, 10, "#edf2f5")
            bar(x, h, 745 * value / 1024, 10, colors[k])
            text(958, h + 10, num(value), 15, colors[k], True, "end")
    text(
        32,
        449,
        "Percentages give the tone amplitude relative to the measured RMS voltage.",
        15,
        dim,
    )
    bar(32, 465, 930, 1, "#dbe5e9")
    text(32, 497, "Total", 17, bold=True)
    text(32, 533, "Flags in pure noise", 17, bold=True)
    for j, (test, key) in enumerate([(std, "zero"), (strict, "union"), (std, "union")]):
        x = [420, 650, 880][j]
        text(x, 497, num(test["both_ends"][key]), 21, colors[j], True, "end")
        text(
            x, 533, num(test["held_out_noise_sky_cut"][key]), 21, colors[j], True, "end"
        )
    text(
        32,
        563,
        "The noise control covers 10,240 windows at the same thresholds.",
        15,
        dim,
    )
    svg.extend(["</g>", "</svg>"])
    (root / "drift.svg").write_text("\n".join(svg))


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
