"""Build the numerical tables for the 16 December 2026 study after the audits."""

import argparse
import json
import math
from pathlib import Path


def select(mapping, names):
    return {k: mapping[k] for k in names.split()}


def counts(stats):
    return select(stats, "zero bank both only_zero only_bank union")


def recovery(test):
    result = counts(test)
    result["per_level"] = [counts(level) for level in test["per_level"]]
    result.update(select(test, "bank_minus_zero interval"))
    return result


def trials(source, noise):
    return {
        mode: {
            "both_ends": recovery(source[mode]["both_ends"]),
            "noise": counts(source[mode][noise]),
        }
        for mode in ("ordinary", "cautious")
    }


def check_numbers(data):
    """Refuse unexpected text, including paths, in the numerical report."""
    if isinstance(data, dict):
        for v in data.values():
            check_numbers(v)
    elif isinstance(data, list):
        if len(data) > 32:
            raise ValueError("Unexpected series")
        for v in data:
            check_numbers(v)
    elif not isinstance(data, (int, float)) or not math.isfinite(data):
        raise ValueError("Only finite aggregate numbers allowed")


def collect(base, repeat, control):
    def read(name):
        return json.loads((base / (name + ".json")).read_bytes())

    power = read("repeat/results")
    initial = read("pilot/results")
    primary = read("primary-controls")
    spectral = read("frequency/voltage")
    drift = read("drift/detection")
    confirm = read("drift/confirm/results")
    fresh = read("drift/compact/acceptance/complete")["independent"]
    timing = read("drift/compact/audit")
    device = read("drift/audit")
    checked = json.loads((repeat / "complete.json").read_bytes())
    raw = json.loads((control / "complete.json").read_bytes())
    if (
        checked["manifest"] != power["manifest_sha256"]
        or raw["status"] != "control"
        or raw["input_sha256"] != spectral["sha256"]
        or checked["cutoff"] != power["cautious"]["recovery"]["repeat"]["threshold"]
        or raw["crossings"] != device["checked_positions"]
        or checked["windows"] != read("review")["windows"]
        or checked["flags"] != read("review")["flags"]
    ):
        raise ValueError("Mismatched integration results")
    scores = "threshold recovered test_noise_flags test_rfi_flags"

    def repeat_scores(row):
        return {
            **select(row, scores),
            "per_level": select(row["recovered_by_amplitude"], "0.4 0.65 0.85 1.05"),
        }

    first = select(
        timing,
        "warm_vs_full_gpu original_transfer compact_transfer reduction_percent checked_maxima_in_controls single_cold_speedup bank_cold_vs_cpu bank_cold_vs_full_gpu cold_s minimum_input_s ideal_cold_cap_single ideal_cold_cap_bank",
    )
    if len(first["cold_s"]) != 10:
        raise ValueError("Incomplete paired timings")
    data = {
        "blc26": {
            "initial_sum": select(initial["recovery"]["combined"], scores),
            "repeat": repeat_scores(power["recovery"]["repeat"]),
            "strict_repeat": repeat_scores(power["cautious"]["recovery"]["repeat"]),
            "comparison": select(
                primary,
                "tested_groups on_spectra short_localized repeat_localized both only_short only_repeat union",
            ),
            "controls_before_vetting": {
                k: select(
                    primary["pre_vetting_controls"][k],
                    "groups any_short_on repeat additional union",
                )
                for k in ("noise", "common_interference")
            },
            "refinement": {
                k: select(read("precision")[k], "median_hz p90_hz")
                for k in ("before_mid", "after_mid", "before_end", "after_end")
            },
            "fit_outcomes": select(
                read("precision"),
                "localized_before mid_worse mid_better would_lose_if_replaced",
            ),
        },
        "blc23": {
            **select(
                spectral,
                "blocks channel polarizations bytes samples_per_polarization sample_rate_hz seconds_observed reference_bin_hz fine_bin_hz ratio line_separation_hz",
            ),
            "resolved_test_pair": spectral["injected"]["resolved_test_pair"],
            "levels": drift["levels"],
            "first_trial": recovery(drift["both_ends"]),
            "dc_reduction_db": read("drift/dc")["reduction_db"],
            "ordinary_cutoffs": confirm["ordinary"]["sky_cut"],
            "priority_cutoffs": confirm["cautious"]["sky_cut"],
            "raw_review": {k: counts(raw["reviewed"][k]) for k in ("all", "priority")},
        },
        "confirmation": trials(confirm, "held_out_noise_sky_cut"),
        "synthetic": trials(fresh, "noise"),
        "verified_transforms": {
            **select(
                device,
                "planes checked_positions zero_positions window_peak_checks cpu_s bank_speedups single_speedup single_gain_over_previous",
            ),
            "gpu_s": select(device["gpu_s"], "first-0 first-1 reverse-0 reverse-1"),
            "single_medians_s": select(
                device["single_medians_s"], "cpu original scheduled"
            ),
        },
        "first_read": first,
        "storage": {
            k: select(
                timing["storage"][k],
                "seconds prep_s bytes minimum_input_s total_first_use_s"
                + (" reads_to_recoup_prep" if k in ("packed", "zstd") else ""),
            )
            for k in ("original", "parallel", "packed", "zstd")
        },
        "daily_replay": {
            "power": select(checked, "windows cutoff flags seconds"),
            "voltage": select(
                raw,
                "channel windows rates crossings zero_crossings total_s new_channels",
            ),
        },
    }
    check_numbers(data)
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("study", "repeat", "control"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    print(
        json.dumps(
            collect(opt.study, opt.repeat, opt.control), indent=2, allow_nan=False
        )
    )
