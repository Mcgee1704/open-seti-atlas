"""Generate one joinable summary row for each of the 45 original candidate IDs."""

import csv
import json
from pathlib import Path
import statistics

HERE = Path(__file__).parent


def read(name):
    return json.loads((HERE / name).read_text())


def main():
    coarse = read("coarse.json")
    bench = read("patch-benchmark.json")
    slow = read("lines.json")["candidates"]
    fast = read("fast-lines.json")
    periods = read("periodicity.json")["candidates"]
    short = read("short-tracks.json")
    prediction = read("prediction.json")["candidates"]
    curves = read("curves.json")
    second = read("second-receiver.json")["candidates"]
    turbo = read("turboseti.json")["candidates"]
    intermittent = read("intermittent.json")["candidates"]
    parkes = read("parkes-summary.json")
    september = read("parkes-september-summary.json")
    threshold = coarse["threshold"]
    rows = []
    for ident, c in coarse["channels"].items():
        scans = sorted(c["scores"])
        raw = [c["scores"][s]["0"] > threshold for s in scans]
        adjusted = c.get("dc_masked_scores", c["scores"])
        robust = [
            statistics.median(adjusted[s].values())
            > bench["thresholds"]["median_masked"]
            for s in scans
        ]
        bursts = [short[ident][s]["score"] for s in scans]
        rows.append(
            dict(
                candidate_id=ident,
                followup_status=(
                    "classifier_response_depends_on_subband_center"
                    if c["channel"] == 514
                    else "revisit_with_other_signal_models"
                ),
                channel=c["channel"],
                frequency_mhz=c["frequency_mhz"],
                receiver_phase=c["channel"] % 1024,
                normalization_phase=c["channel"] % 32,
                native_on_count=sum(raw[::2]),
                native_off_count=sum(raw[1::2]),
                scan0013_grid_origins_over_native_threshold=sum(
                    v > threshold for v in c["scores"]["0013"].values()
                ),
                native_scan0013_score=c["scores"]["0013"]["0"],
                masked_dc_scan0013_score=adjusted["0013"]["0"]
                if "dc_masked_scores" in c
                else "",
                experimental_on_count=sum(robust[::2]),
                experimental_off_count=sum(robust[1::2]),
                slow_passing_templates=slow[ident]["target"]["passing_templates"],
                fast_passing_templates=fast[ident]["target"]["passing_templates"],
                slow_swapped_templates=slow[ident]["swapped"]["passing_templates"],
                fast_swapped_templates=fast[ident]["swapped"]["passing_templates"],
                curved_passing_templates=curves[ident]["target"]["passing_templates"],
                curved_swapped_templates=curves[ident]["swapped"]["passing_templates"],
                s_receiver_bank=second[ident]["bank"],
                s_receiver_passing_templates=second[ident]["target"][
                    "passing_templates"
                ],
                turboseti_hits_in_core=sum(
                    1536 <= hit["bin_index"] < 2560
                    for hits in turbo[ident].values()
                    for hit in hits
                ),
                two_of_three_target_templates=intermittent[ident]["135"][
                    "passing_templates"
                ],
                parkes_fixed_pass=bool(parkes[ident]["fixed"]["passing_offsets"]),
                parkes_comet_pass=bool(parkes[ident]["comet"]["passing_offsets"]),
                parkes_september_fixed_pass=bool(
                    september[ident]["fixed"]["passing_offsets"]
                ),
                parkes_september_comet_pass=bool(
                    september[ident]["comet"]["passing_offsets"]
                ),
                final_pair_prediction_pass=prediction[ident]["target"]["passes"],
                periodic_modulation_pass=periods[ident]["target"]["passed"],
                strongest_short_on_score=max(bursts[::2]),
                strongest_short_off_score=max(bursts[1::2]),
            )
        )
    with (HERE / "candidate-summary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
