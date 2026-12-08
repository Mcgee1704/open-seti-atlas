"""Second-pass candidate review against local observations and cited methods."""

import json
import math
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

import numpy as np

from . import pipeline

DEFAULT_MODEL = "qwen3.5:0.8b"
OLLAMA = "http://127.0.0.1:11434"
ARCHIVE = "https://bldata.berkeley.edu/ATLAS/GB_ATLAS/"
PILOT_CONTROLS = {
    "blc21_guppi_61027_18179_DIAG_3I_ATLAS_OFF_0016.rawspec.0002.h5": "946447065fe97665f783cc7794a4caf2cc8d462413e03b052272b1f05da49931",
    "blc21_guppi_61027_18814_DIAG_3I_ATLAS_OFF_0018.rawspec.0002.h5": "16102729b13bb4059f450aa7478413aa5a89e9068af5fcc9f82f03f5e16d44de",
}
SOURCES = {
    "gbt_paper": {
        "title": "Jacobson-Bell et al., Breakthrough Listen Observations of 3I/ATLAS with the GBT",
        "url": "https://doi.org/10.3847/2515-5172/ae3083",
        "finding": "The original study compared on-target and off-target pointings. Off-target recurrence or agreement with known contaminants supported its RFI classifications.",
        "scope": "Method context. The paper does not classify the specific channels scored by this review.",
    },
    "gbt_release": {
        "title": "Berkeley SETI, 3I/ATLAS public data release",
        "url": "https://seti.berkeley.edu/atlas/",
        "finding": "Green Bank released HDF5 spectrograms at several resolutions, with six scans per receiver cadence.",
        "scope": "Data provenance and resolution context.",
    },
}
LABELS = {
    "likely_rfi_or_instrumental": "Likely interference or instrument response",
    "possible_rfi": "Possible radio-frequency interference",
    "unresolved": "Unresolved",
}
FOCUS = {
    "off_recurrence": "Excess at the same frequency recurs in independently recorded off-target scans.",
    "single_off_match": "One off-target scan shows a persistent excess at the same frequency.",
    "paired_model_match": "The first-stage detector also flagged this channel in the paired off-target scan.",
    "limited_evidence": "The available comparison does not establish the origin of the feature.",
}


class LocalOnlyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("The local Ollama endpoint redirected the request.")


def ollama(path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    request = Request(OLLAMA + path, data=body, headers={"Content-Type": "application/json"})
    try:
        with build_opener(ProxyHandler({}), LocalOnlyRedirect()).open(request, timeout=90) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"Ollama returned HTTP {error.code} for {path}.") from error
    except URLError as error:
        raise RuntimeError("Cannot reach local Ollama at 127.0.0.1:11434.") from error


def installed_model(name):
    for model in ollama("/api/tags")["models"]:
        if model.get("name") == name or model.get("model") == name:
            if "cloud" in name.lower() or model.get("remote_host") or not model.get("digest"):
                break
            if model.get("size", 0) > 0:
                return {"name": name, "digest": model["digest"]}
    raise ValueError(f"Ollama model {name!r} is not available locally. Install a local model or choose one from ollama list.")


def fetch_controls(directory, on, off, report):
    if (on["sha256"], off["sha256"]) != pipeline.PILOT_SHA256:
        raise ValueError("The public pilot controls match only the pinned 0013/0014 observation pair.")
    return pipeline.fetch_products(directory, [(name, ARCHIVE + name, checksum)
                                               for name, checksum in PILOT_CONTROLS.items()], report)


def open_observation(stack, path, expected=None, is_extra=False):
    import h5py
    import hdf5plugin  # Registers the filter used by the public observations.

    if expected and path.name != expected["file"]:
        raise ValueError("Observation filename does not match the queue.")
    scan_file = stack.enter_context(h5py.File(path, "r"))
    data = scan_file["data"]
    axis = pipeline.axis(data)
    provenance = pipeline.source(path, axis[-1])
    if expected:
        if provenance["sha256"] != expected["sha256"] or provenance["mjd"] != expected["mjd"]:
            raise ValueError(f"Observation checksum or start time differs from the queue: {path.name}")
        provenance["url"] = expected.get("url")
    if is_extra and path.name in PILOT_CONTROLS and provenance["sha256"] == PILOT_CONTROLS[path.name]:
        provenance["url"] = ARCHIVE + path.name
    pointing = tuple(float(data.attrs.get(key, math.nan)) for key in ("src_raj", "src_dej"))
    provenance["pointing"] = list(pointing) if all(map(math.isfinite, pointing)) else None
    return data, axis, provenance


def measurement(power, center):
    """Measure exact-bin excess against neighboring channels at each time sample."""
    offsets = np.arange(power.shape[1]) - center
    neighbors = power[:, (abs(offsets) >= 3) & (abs(offsets) <= 16)]
    if neighbors.shape[1] < 8:
        return None
    center_values = power[:, center]
    valid = np.isfinite(neighbors).all(axis=1) & (neighbors > 0).all(axis=1)
    valid &= np.isfinite(center_values) & (center_values > 0)
    if np.count_nonzero(valid) < max(12, math.ceil(len(valid) * 0.8)):
        return None
    values = np.log(neighbors[valid].astype(float))
    location = np.median(values, axis=1)
    scale = np.maximum(1.4826 * np.median(abs(values - location[:, None]), axis=1), 0.002)
    contrast = (np.log(center_values[valid].astype(float)) - location) / scale
    fraction = float(np.mean(contrast >= 6))
    return {"median_robust_contrast": round(float(np.median(contrast)), 4),
            "fraction_above_6": round(fraction, 4), "valid_samples": int(np.count_nonzero(valid)),
            "persistent_excess": fraction >= 0.60}


def collect(queue, directory, controls, pilot_controls, report):
    completed, pending = pipeline.queue_status(queue)
    if not completed:
        raise ValueError("The queue has no completed work units to review.")
    sources = completed[0]["sources"]
    if any(item["sources"] != sources for item in completed):
        raise ValueError("Review expects one consistent pair of observations per queue.")
    for item in sources.values():
        if Path(item["file"]).name != item["file"]:
            raise ValueError("Invalid source filename in queue.")
    extras = list(controls)
    if pilot_controls:
        extras.extend(fetch_controls(directory, sources["on"], sources["off"], report))
    candidates = []
    with ExitStack() as stack:
        on, axis, on_meta = open_observation(stack, directory / sources["on"]["file"], sources["on"])
        off, off_axis, off_meta = open_observation(stack, directory / sources["off"]["file"], sources["off"])
        observations = [("target", on, on_meta), ("reference", off, off_meta)]
        if off_axis[:3] != axis[:3] or off.shape[2] != on.shape[2]:
            raise ValueError("Target and reference must share a frequency grid and sampling interval.")
        if abs(off_axis[-1] - axis[-1]) * 86400 < 60 or off_meta["sha256"] == on_meta["sha256"]:
            raise ValueError("The target and reference must be distinct scans.")
        if on_meta["pointing"] is not None and on_meta["pointing"] == off_meta["pointing"]:
            raise ValueError("The paired observation has the same pointing as the target.")
        for path in extras:
            data, control_axis, meta = open_observation(stack, path, is_extra=True)
            if control_axis[:3] != axis[:3] or data.shape[2] != on.shape[2]:
                raise ValueError(f"Reference does not share the queue frequency grid and sampling interval: {path.name}")
            if abs(control_axis[-1] - axis[-1]) * 86400 > 3600:
                raise ValueError(f"Reference is outside the one-hour comparison window: {path.name}")
            if any(meta["sha256"] == other["sha256"] or abs(meta["mjd"] - other["mjd"]) * 86400 < 60
                   for _, _, other in observations):
                raise ValueError(f"Reference duplicates an existing scan: {path.name}")
            if meta["pointing"] is None or on_meta["pointing"] is None or meta["pointing"] == on_meta["pointing"]:
                raise ValueError(f"Reference must have a documented pointing different from the target: {path.name}")
            observations.append((f"reference_{len(observations)}", data, meta))
        for item in completed:
            flagged = item["candidates"]
            if not flagged:
                continue
            start = item["start_channel"]
            end = start + item["channels"]
            if not 0 <= start < end <= on.shape[2]:
                raise ValueError("Queue unit lies outside the observation grid.")
            lo, hi = max(0, start - 16), min(on.shape[2], end + 16)
            slices = {key: data[:, 0, lo:hi] for key, data, _ in observations}
            for flag in flagged:
                channel = flag["channel"]
                frequency = axis[0] + channel * axis[1]
                if not start <= channel < end or not math.isclose(frequency, flag["frequency_mhz"], abs_tol=1e-8, rel_tol=0):
                    raise ValueError("Candidate does not match the queue's observation grid.")
                offset = channel - lo
                window_start = max(0, offset - 16)
                window = slice(window_start, offset + 17)
                evidence = {key: measurement(values[:, window], offset - window_start)
                            for key, values in slices.items()}
                matches = [key for key, _, _ in observations[1:]
                           if evidence[key] and evidence[key]["persistent_excess"]]
                candidates.append({"unit": item["id"], "input_sha256": item["input_sha256"], **flag,
                                   "measurements": evidence, "off_target_matches": matches})
        return completed, pending, candidates, {key: meta for key, _, meta in observations}


def allowed_labels(match_count, paired_flag):
    allowed = []
    if match_count >= 2:
        allowed.append("likely_rfi_or_instrumental")
    if match_count or paired_flag:
        allowed.append("possible_rfi")
    return [*allowed, "unresolved"]


def valid_focus(label, focus, match_count, paired_flag):
    if label == "unresolved":
        return focus == "limited_evidence"
    if match_count >= 2:
        return focus == "off_recurrence"
    if label == "likely_rfi_or_instrumental":
        return False
    if match_count == 1:
        return focus == "single_off_match"
    return focus == "paired_model_match" and paired_flag


def review_group(rows, model, observation_count, provenance_ids, method_sources):
    match_count = len(rows[0]["off_target_matches"])
    paired_flag = rows[0]["also_in_reference"]
    allowed = allowed_labels(match_count, paired_flag)
    examples = sorted(rows, key=lambda row: row["score"], reverse=True)
    evidence = {
        "candidates_in_group": len(rows),
        "off_target_scans_available": observation_count - 1,
        "persistent_off_target_matches_per_candidate": match_count,
        "paired_off_target_model_flag": paired_flag,
        "example_frequencies_mhz": [round(row["frequency_mhz"], 6) for row in examples[:5]],
        "example_measurements": examples[0]["measurements"],
        "source_context": {key: SOURCES[key] for key in method_sources},
    }
    focuses = [focus for focus in FOCUS
               if any(valid_focus(label, focus, match_count, paired_flag) for label in allowed)]
    schema = {"type": "object", "additionalProperties": False, "required": ["label", "focus"],
              "properties": {"label": {"type": "string", "enum": allowed},
                             "focus": {"type": "string", "enum": focuses}}}
    instructions = (
        "You triage radio candidates against measured off-target observations. "
        "Choose the strongest supported screening label and the focus that supports it. "
        "Two or more persistent off-target matches: likely_rfi_or_instrumental and off_recurrence. "
        "One persistent off-target match: possible_rfi and single_off_match. "
        "Only a paired detector flag: possible_rfi and paired_model_match. "
        "Neither kind of match: unresolved and limited_evidence. "
        "If the supplied measurements conflict, use unresolved. "
        "The sources explain the method; they do not identify a transmitter or establish an origin."
    )
    reply = ollama("/api/chat", {"model": model["name"], "stream": False, "think": False,
                   "options": {"temperature": 0, "num_predict": 128}, "format": schema,
                   "messages": [{"role": "system", "content": instructions},
                                {"role": "user", "content": json.dumps(evidence)}]})
    accepted = False
    try:
        answer = json.loads(reply["message"]["content"])
        label, focus = answer["label"], answer["focus"]
        accepted = label in allowed and valid_focus(label, focus, match_count, paired_flag)
    except (ValueError, KeyError, TypeError):
        pass
    if not accepted:
        label, focus = "unresolved", "limited_evidence"
    return {"label": label, "focus": focus, "explanation": FOCUS[focus], "model_output_valid": accepted,
            "source_ids": list(dict.fromkeys([*provenance_ids, *method_sources]))}


def review(queue, directory, controls, pilot_controls, model_name, report):
    model = installed_model(model_name)
    completed, pending, candidates, observations = collect(queue, directory, controls, pilot_controls, report)
    method_sources = list(SOURCES) if all(observations[k]["sha256"] == sha
                                        for k, sha in zip(("target", "reference"), pipeline.PILOT_SHA256)) else []
    groups = defaultdict(list)
    for candidate in candidates:
        groups[(tuple(candidate["off_target_matches"]), candidate["also_in_reference"])].append(candidate)
    for number, (key, rows) in enumerate(sorted(groups.items()), 1):
        report(f"Reviewing evidence group {number}/{len(groups)} ({len(rows)} candidates)")
        verdict = review_group(rows, model, len(observations), ["target", "reference", *key[0]], method_sources)
        for row in rows:
            row.update(verdict)
    output = {"schema": 1, "model": model, "created_utc": datetime.now(timezone.utc).isoformat(),
              "completed_units": len(completed), "pending_units": len(pending), "groups": len(groups),
              "observations": observations, "sources": {key: SOURCES[key] for key in method_sources},
              "counts": dict(Counter(row["label"] for row in candidates)),
              "multiple_off_target_matches": sum(len(row["off_target_matches"]) >= 2 for row in candidates),
              "candidates": candidates}
    pipeline.write_json(queue / "review.json", output)
    return output
