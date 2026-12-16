"""Rebuild the English ranking figure from the aggregate evaluation."""

import json
from pathlib import Path

here = Path(__file__).resolve().parent
result = json.loads((here / "measurements.json").read_bytes())["evaluation"]
metrics = result["metrics"]
blue = "#17589c"
amber = "#a54516"
text = "#142f4a"
out = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="477" viewBox="0 0 1000 477" role="img" aria-labelledby="title description">',
    '<title id="title">Target-only cases in the top third of a simulated review queue</title>',
    '<desc id="description">Comparison of the trained ranker and the difference between maximum target and reference scores. Each strength has 136 target-only injections.</desc>',
    '<rect width="1000" height="477" fill="white"/>',
    '<g font-family="DejaVu Sans, sans-serif">',
]


def label(x, y, value, size=15, weight=400, color=text, anchor="start"):
    out.append(
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{value}</text>'
    )


def line(x, y, end, v, color, width=1):
    out.append(f'<path d="M{x} {y} L{end} {v}" stroke="{color}" stroke-width="{width}"/>')


label(34, 40, "Target-only injections in the first third of the review queue", 25, 700)
label(
    35,
    69,
    "Held-out frequency blocks 47–63   /   544 target-only cases   /   544 review slots among 1,632 cases",
    15,
)
label(35, 111, "Amplitude", 15, 700)
label(764, 111, "Ranker", 15, 700, blue, "middle")
label(902, 111, "Max ON − max OFF", 15, 700, amber, "middle")
for i in range(5):
    x = 165 + i * 132
    label(x, 111, f"{25 * i}%", 14, 400, text, "middle")
    line(x, 125, x, 380, "#d7e1eb")
for i, key in enumerate(["2", "4", "6", "10", "all"]):
    y = 152 + i * 52
    if key == "all":
        line(34, y - 26, 970, y - 26, "#9bafbf")
    label(
        35, y + 6, "Overall" if key == "all" else f"{key} × scale", 16, 700 if key == "all" else 400
    )

    def rate(method, key=key):
        m = metrics[method]
        return (
            m["target_only_recall"] if key == "all" else m["target_only_recall_by_amplitude"][key]
        )

    a, b = rate("model"), rate("on_minus_off")
    x1, x2 = 165 + 528 * a, 165 + 528 * b
    line(x1, y, x2, y, "#b3c2d0", 4)
    out.append(f'<rect x="{x2 - 7.5}" y="{y - 7.5}" width="15" height="15" fill="{amber}"/>')
    out.append(
        f'<circle cx="{x1}" cy="{y}" r="5.6" fill="{blue}" stroke="white" stroke-width="1.5"/>'
    )
    label(764, y + 6, f"{100 * a:.1f}%", 17, 700, blue, "middle")
    label(902, y + 6, f"{100 * b:.1f}%", 17, 700, amber, "middle")
lo, hi = result["paired_block_bootstrap_95"]
label(
    35,
    414,
    f"Overall difference   +{result['difference'] * 100:.2f} percentage points   ·   95% block bootstrap interval   +{lo * 100:.2f} to +{hi * 100:.2f}",
    16,
    700,
)
label(
    35,
    447,
    "Scale is the robust dispersion per row. Ties receive fractional credit. No windows are removed from the search.",
    15,
)
out += ["</g>", "</svg>"]
(here / "ranking.svg").write_text("\n".join(out) + "\n")
