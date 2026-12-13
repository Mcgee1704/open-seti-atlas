"""Test whether X reference carriers recur at the same digital-channel index in other coarse blocks."""

import argparse
from pathlib import Path
import numpy as np
from search import MID, normalize, read, write
from recurrence import load
from summarize import table
from survey import BLOCKS


def centered(arr):
    spec = np.median(normalize(arr), axis=0)
    base = spec[MID - 512 : MID + 512]
    m = np.median(base)
    return (spec - m) / max(1e-6, 1.4826 * np.median(np.abs(base - m)))


def peak(z, j):
    return float(np.convolve(z[j - 3 : j + 4], [0.25, 0.5, 0.25], mode="valid").max())


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root", type=Path, required=True)
    a.add_argument("--dir", type=Path, required=True)
    o = a.parse_args()
    d = o.dir
    leads = read(d / "x-controls.json")
    rows = []
    out = {}
    for key, source in leads.items():
        b, c = map(int, key.replace("Xs-b", "").split("-f"))
        sample = load("Xs", key, o.root, None)
        a, center, h = next(iter(sample.values()))
        j = MID + round((source["anchor_mhz"] - center) / h["foff"])
        anchors = (MID + np.arange(-480, 481, 12)).tolist()
        anchors.remove(min(anchors, key=lambda v: abs(v - j)))
        anchors = [j] + anchors
        off_counts = np.zeros((len(BLOCKS), 81), int)
        for bi, block in enumerate(BLOCKS):
            candidate = f"Xs-b{block}-f{c}"
            data = load("Xs", candidate, o.root, None)
            for s, (arr, fc, hd) in data.items():
                z = centered(arr)
                scores = np.array([peak(z, t) for t in anchors])
                ranks = np.array([sum(scores >= v) for v in scores])
                if int(s) % 2 == 0:
                    off_counts[bi] += ranks <= 4
                rows.append(
                    dict(
                        source_window=key,
                        source_anchor_mhz=source["anchor_mhz"],
                        coarse_block=block,
                        original_block=block == b,
                        scan=s,
                        role="ON" if int(s) % 2 else "OFF",
                        same_index_center_mhz=fc + (j - MID) * hd["foff"],
                        peak_score=scores[0],
                        local_rank=int(ranks[0]),
                    )
                )
        other = np.array(BLOCKS) != b
        freq_counts = np.sum(off_counts[other] >= 2, axis=0)
        out[key] = dict(
            other_blocks=len(BLOCKS) - 1,
            blocks_with_top4_in_at_least_two_refs=int(freq_counts[0]),
            control_median=float(np.median(freq_counts[1:])),
            control_max=int(freq_counts[1:].max()),
            rank_of_81=int(np.sum(freq_counts >= freq_counts[0])),
            same_phase_positive_blocks=[
                block
                for bi, block in enumerate(BLOCKS)
                if block != b and off_counts[bi, 0] >= 2
            ],
        )
    table(d / "recorder-phase.csv", rows)
    write(d / "recorder-phase.json", out)
