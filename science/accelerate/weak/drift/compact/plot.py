"""Draw the local first-read timings and injection controls from audited results."""

import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape


def draw(folder):
    published = folder / "measurements.json"
    if published.exists():
        data = json.loads(published.read_bytes())
        return render(data["first_read"], data["synthetic"])
    result = json.loads((folder / "audit.json").read_bytes())

    cases = json.loads((folder / "acceptance/complete.json").read_bytes())[
        "independent"
    ]
    return render(result, cases)


def render(result, cases):
    cold = result["cold_s"]
    ink, faint, blue, teal, amber = (
        "#152e44",
        "#4b6478",
        "#3874ad",
        "#007566",
        "#aa451f",
    )
    doc = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="632" viewBox="0 0 1060 632">',
        "<title>Weak signals and first reads of 160 MiB on the GTX 1060</title>",
        '<rect width="1060" height="632" fill="#f7fafb"/>',
        '<g font-family="DejaVu Sans, sans-serif">',
    ]

    def label(x, y, s, size=16, color=ink, bold=400, anchor="start"):
        doc.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{bold}">{escape(s)}</text>'
        )

    def bar(x, y, w, h, color):
        doc.append(
            f'<rect x="{x}" y="{y}" width="{w:.3f}" height="{h}" rx="2" fill="{color}"/>'
        )

    label(36, 44, "How many weak signals do we recover?", 28, ink, 700)
    label(
        36,
        76,
        "Independent simulation with the same cutoffs as the Green Bank observation",
        18,
        faint,
    )
    label(300, 120, "Located out of 4,096", 17, ink, 700)
    label(690, 120, "Noise flags out of 10,240", 17, ink, 700)
    rows = [
        ("No drift correction", "ordinary", "zero", faint),
        ("Priority list", "cautious", "union", blue),
        ("Full combined list", "ordinary", "union", teal),
    ]
    for j, (name, mode, key, color) in enumerate(rows):
        y = 158 + j * 42
        label(36, y, name, 18, color, 700)
        for x, metric, scale in [(300, "both_ends", 1300), (690, "noise", 160)]:
            v = cases[mode][metric][key]
            bar(x, y - 15, 240, 16, "#e3eaef")
            bar(x, y - 15, 240 * v / scale, 16, color)
            label(x + 305, y, f"{v:,}", 18, color, 700, "end")
    label(
        36,
        282,
        "The full list retains every original match. Each column has its own scale.",
        16,
        faint,
    )
    bar(36, 307, 986, 1, "#b6c8d3")
    label(36, 354, "How long does a checked export take?", 26, ink, 700)
    label(
        36,
        384,
        "17 drift rates from disk  ·  Two runs with empty input page cache  ·  Logarithmic time axis",
        17,
        faint,
    )

    def pos(t):
        return 301 + 454 * math.log10(t / 0.1) / math.log10(2000)

    for t, text in [(0.1, "0.1 s"), (1, "1 s"), (10, "10 s"), (100, "100 s")]:
        bar(pos(t), 407, 1, 153, "#c4d2dc")
        label(pos(t), 585, text, 15, faint, 400, "middle")
    for j, (name, a, b, color) in enumerate(
        [
            ("CPU with NumPy", cold[4], cold[9], faint),
            ("Full GPU return", cold[5], cold[8], blue),
            ("Compact GPU return", cold[6], cold[7], teal),
            ("Target for 1,000×", cold[4] / 1000, cold[9] / 1000, amber),
        ]
    ):
        y = 427 + j * 41
        label(36, y, name, 18, color, 700)
        bar(pos(min(a, b)), y - 9, abs(pos(a) - pos(b)), 4, color)
        for t, fill in [(a, color), (b, "#f7fafb")]:
            doc.append(
                f'<circle cx="{pos(t)}" cy="{y - 7}" r="5" stroke="{color}" fill="{fill}" stroke-width="2"/>'
            )
        label(1000, y, f"{a:.3f}  /  {b:.3f} s", 17, color, 700, "end")
    label(
        36,
        615,
        "Elapsed seconds in run order for each method  ·  Same windows and flags  ·  No confirmed source",
        15,
        faint,
    )
    return "\n".join(doc + ["</g></svg>"]) + "\n"


if __name__ == "__main__":
    path = Path(sys.argv[1])
    (path / "comparison.svg").write_text(draw(path))
