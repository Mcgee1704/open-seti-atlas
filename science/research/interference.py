"""Stage 2. Learn the risk of a measured OFF threshold crossing, never a veto."""

import csv
import itertools
import math

import numpy as np
from sky import SCANS, Section, block, canonical, require, save, sha, split


def read_groups(source):
    section = Section(source, ".")
    grouped = {k: {} for k in section.keys}
    with section.paths[1].open(newline="") as stream:
        for r in csv.DictReader(stream):
            k, s = r["window_id"], r["scan"]
            h = section.meta[s]["header"]
            require(
                r["method"] == "shape"
                and r["band"] == "C26"
                and r["role"] == ("ON" if int(s) % 2 else "OFF")
                and s not in grouped[k],
                "Wrong scan, method or duplicate",
            )
            vals = [
                float(r[f])
                for f in (
                    "center_mhz",
                    "score",
                    "threshold",
                    "dt_s",
                    "df_hz",
                    "offset_bin_at_scan_midpoint",
                    "rate_hz_s",
                )
            ]
            require(
                all(map(math.isfinite, vals))
                and r["exceeds"] == str(vals[1] > vals[2]),
                "Invalid flag or score",
            )
            require(
                abs(vals[0] - section.meta[s]["windows"][k]["frequency_mhz"]) < 1e-8
                and abs(vals[3] - h["tsamp"]) < 1e-8
                and abs(vals[4] - 1e6 * h["foff"]) < 1e-8,
                "Inconsistent geometry",
            )
            row, length = int(r["start_row"]), int(r["duration_rows"])
            require(0 <= row < 49 and 0 < length <= 49 - row, "Out of time range")
            t = (row + length / 2) * vals[3]
            mhz = vals[0] + (vals[4] * vals[5] + vals[6] * (t - 24.5 * vals[3])) / 1e6
            tag = f"GBT-{int(h['tstart'])}-blc26-{s}-{k}"
            grouped[k][s] = {
                "uid": tag,
                "key": k,
                "scan": s,
                "role": r["role"],
                "peak": vals[1],
                "rate": vals[6],
                "mhz": mhz,
                "mid_mjd": h["tstart"] + t / 86400,
                "seconds": length * vals[3],
                "marked": int(r["exceeds"] == "True"),
                "row": r,
                "sha256": section.meta[s]["windows"][k]["sha256"],
                "url": h["url"],
            }
    require(
        all(set(v) == set(SCANS) for v in grouped.values()),
        "Missing reference or target",
    )
    section.unchanged()
    return grouped


def collect(dirs, guard):
    groups = {}
    for folder in dirs:
        guard()
        for g in read_groups(folder).values():
            uid = g["0045"]["uid"]
            if uid in groups:
                require(groups[uid] == g, "Inconsistent repeated reduction")
            groups[uid] = g
    return groups


def vector(g):
    on = [g[s] for s in SCANS[::2]]
    off = [g[s] for s in SCANS[1::2]]
    strongest = max(on, key=lambda x: x["peak"])
    separation = min(
        abs(x["mhz"] - y["mhz"]) * 1e6 for x, y in itertools.combinations(on, 2)
    )
    match = sum(
        int(
            abs(e["mhz"] - strongest["mhz"]) * 1e6
            <= 4 * abs(float(strongest["row"]["df_hz"]))
            and e["marked"]
        )
        for e in off
    )
    x = sorted(e["peak"] for e in on) + [
        min(abs(e["rate"]) for e in on),
        abs(strongest["rate"]),
        strongest["seconds"],
        math.log1p(separation),
        sum(e["marked"] for e in on),
    ]
    return x, int(any(r["marked"] for r in off)), match


def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


def learn(groups, dest):
    ids = sorted(groups)
    X, Y, M = zip(*(vector(groups[i]) for i in ids), strict=True)
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    test = np.array(
        [split(block(groups[i]["0045"]["key"])) == "evaluation" for i in ids]
    )
    train = ~test
    risk = [None] * len(ids)
    info = {
        "groups": len(ids),
        "train": int(train.sum()),
        "test": int(test.sum()),
        "off_positive": int(Y.sum()),
        "off_near_on": sum(v > 0 for v in M),
        "status": "insufficient labels",
    }
    if test.sum() >= 16 and train.sum() >= 32 and np.unique(Y[train]).size == 2:
        mid = X[train].mean(axis=0)
        scale = np.maximum(X[train].std(axis=0), 1e-6)
        A = np.column_stack([np.ones(len(X)), np.clip((X - mid) / scale, -5, 5)])
        rate = float(Y[train].mean())
        w = np.zeros(A.shape[1])
        w[0] = math.log(rate / (1 - rate))
        x, y = A[train], Y[train]
        penalty = np.diag([0.0] + [8.0] * (A.shape[1] - 1))
        for _ in range(20):
            p = sigmoid(x @ w)
            step = np.linalg.solve(
                (x.T * (p * (1 - p))) @ x + penalty, x.T @ (p - y) + penalty @ w
            )
            w -= step
            if np.linalg.norm(step) < 1e-8:
                break
        require(np.isfinite(w).all(), "Invalid coefficients")
        risk = sigmoid(A @ w).tolist()
        brier = float(np.mean((np.array(risk)[test] - Y[test]) ** 2))
        baseline = float(np.mean((rate - Y[test]) ** 2))
        info.update(
            status="advisory" if brier < baseline else "shadow only",
            brier=brier,
            constant_brier=baseline,
            heldout_off=int(Y[test].sum()),
        )
        save(
            dest / "weights.json",
            {
                "mean": mid.tolist(),
                "scale": scale.tolist(),
                "coefficients": w.tolist(),
                "training_sha256": sha(
                    canonical(
                        [i for i, t in zip(ids, train, strict=True) if t]
                    ).encode()
                ),
            },
        )
    with (dest / "off-risk.csv").open("x", newline="") as f:
        out = csv.writer(f)
        out.writerow(
            [
                "group_id",
                "held_out",
                "off_crossing",
                "nearby_off_count",
                "predicted_off_risk",
            ]
        )
        for i, k in enumerate(ids):
            out.writerow([k, int(test[i]), int(Y[i]), M[i], risk[i]])
    return info
