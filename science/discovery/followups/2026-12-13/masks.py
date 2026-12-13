"""Cross-reference registered frequencies with Table 4 of the independent ATA study."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.request import urlopen
from search import OLD, read, write
from summarize import table

SOURCE = "https://arxiv.org/html/2512.18142v2"


class Ranges(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cell = False
        self.ranges = []

    def handle_starttag(self, tag, attrs):
        if tag == "td":
            self.cell = dict(attrs).get("id", "").startswith("A0.T4.")

    def handle_endtag(self, tag):
        if tag == "td":
            self.cell = False

    def handle_data(self, data):
        if self.cell:
            m = re.fullmatch(r"\s*([\d.]+)\s*[–−-]\s*([\d.]+)\s*", data)
            if m:
                self.ranges.append(tuple(map(float, m.groups())))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--dir", type=Path, required=True)
    a.add_argument("--html", type=Path)
    o = a.parse_args()
    if o.html:
        src = o.html.read_text()
    else:
        with urlopen(SOURCE, timeout=25) as f:
            src = f.read().decode()
    parser = Ranges()
    parser.feed(src)
    if len(parser.ranges) != 50:
        raise ValueError(len(parser.ranges))
    out = []
    for k, v in read(OLD / "lines.json")["candidates"].items():
        f = v["frequency_mhz"]
        matches = [(a, b) for a, b in parser.ranges if a <= f <= b]
        out.append(
            dict(
                candidate_id=k,
                center_mhz=f,
                inside_published_ATA_mask=bool(matches),
                interval_low_mhz=matches[0][0] if matches else None,
                interval_high_mhz=matches[0][1] if matches else None,
            )
        )
    write(
        o.dir / "ata-mask-source.json",
        dict(
            source=SOURCE + "#A0.T4",
            table=4,
            units="MHz",
            ranges=parser.ranges,
            interpretation="ATA-specific interference blanking intervals. Overlap is contextual and cannot identify the emitter of a GBT event.",
        ),
    )
    table(o.dir / "ata-mask-crossmatch.csv", out)
