"""Stage 1. A blind, paired injection trial on hash-verified measured powers."""

import hashlib
import json
import re
from pathlib import Path

import numpy as np

SCANS = tuple(f"{i:04d}" for i in range(45, 51))
LEVELS = (0.6, 1.0, 1.5, 2.25)
FAMILIES = ("tone", "linear", "burst", "step", "curve", "pulsed")
LINE = (("tone", 0, 0), ("linear", -16, 0), ("linear", 16, 0))
T = np.arange(49)
WIDTH = 1024
MARGIN = 128
CENTER = 900


def require(test, reason):
    if not test:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def canonical(d):
    return json.dumps(d, sort_keys=True, separators=(",", ":"), allow_nan=False)


def save(p, obj):
    with p.open("x") as f:
        json.dump(obj, f, sort_keys=True, allow_nan=False, indent=2)
        f.write("\n")


def block(k):
    return int(re.fullmatch(r"C26-b(\d+)-f\d+", k)[1])


def split(b):
    return ("evaluation", "calibration", "development", "development", "development")[
        b % 5
    ]


class Section:
    def __init__(self, source, cache):
        self.source = Path(source)
        self.cache = Path(cache)
        self.paths = (self.source / "samples.json", self.source / "events.csv")
        self.hashes = [digest(p) for p in self.paths]
        self.meta = json.loads(self.paths[0].read_bytes())
        require(set(self.meta) == set(SCANS), "Missing GBT scan")
        windows = self.meta[SCANS[0]]["windows"]
        self.keys = sorted(windows, key=lambda k: (block(k), int(k.split("-f")[1])))
        self.blocks = {}
        for k in self.keys:
            self.blocks.setdefault(block(k), []).append(k)
        require(
            self.blocks and all(len(v) == 32 for v in self.blocks.values()),
            "Incomplete groups",
        )
        for s in SCANS:
            meta = self.meta[s]
            h = meta["header"]
            require(
                set(meta["windows"]) == set(self.keys)
                and h["shape"][0] == 49
                and h["tsamp"] > 0
                and h["foff"] < 0,
                "Scan geometry",
            )
            for k, entry in meta["windows"].items():
                ch = block(k) * h["chunk"][-1] + int(k.split("-f")[1])
                require(
                    abs(h["fch1"] + ch * h["foff"] - entry["frequency_mhz"]) < 1e-8,
                    "Frequency mismatch",
                )
        self.key = sha(canonical(self.hashes).encode())

    def data(self, s, b):
        x = np.load(self.cache / f"{s}-{b}.npy", allow_pickle=False, mmap_mode="r")
        require(x.shape == (32, 49, 1801) and x.dtype == np.float32, "Bad power cube")
        for row, k in zip(x, self.blocks[b], strict=True):
            require(
                sha(row) == self.meta[s]["windows"][k]["sha256"], "Input hash mismatch"
            )
        require(np.isfinite(x).all() and (x > 0).all(), "Invalid powers")
        return x

    def unchanged(self):
        require(
            self.hashes == [digest(p) for p in self.paths],
            "Primary results changed during run",
        )


def scale(x):
    probe = x[..., ::8]
    mid = np.median(probe, axis=-1, keepdims=True)
    spread = 1.4826 * np.median(np.abs(probe - mid), axis=-1, keepdims=True)
    require((spread > 0).all(), "Degenerate scale")
    return mid, spread


def prepare(x):
    mid, spread = scale(x)
    c = CENTER - WIDTH // 2 - MARGIN
    return np.clip((x[..., c : c + WIDTH + 2 * MARGIN] - mid) / spread, -8, 12).astype(
        "f4"
    )


def inject(raw, family, amp, rng):
    # Independent generator. No detector templates, labels or filenames enter the search.
    column = int(rng.integers(60, WIDTH - 60))
    t = (np.arange(49) - 24) / 24
    f = column + rng.uniform(-0.45, 0.45)
    d = rng.choice([-1, 1]) * rng.uniform(13, 19)
    path = np.full(49, f)
    active = np.ones(49, bool)
    if family == "linear":
        path += d * t
    elif family == "burst":
        i = rng.integers(6, 34)
        active = (T >= i) & (T < i + 10)
    elif family == "step":
        path[T >= rng.integers(21, 28)] += d
    elif family == "curve":
        path += d * t * t
    elif family == "pulsed":
        active = (T + rng.integers(0, 8)) % 8 < 3
    else:
        require(family == "tone", "Unknown injection family")
    y = raw.copy()
    _, sigma = scale(raw)
    for i in np.flatnonzero(active):
        c = CENTER - WIDTH // 2 + path[i]
        j = round(c) + np.arange(-3, 4)
        y[i, j] += amp * sigma[i, 0] * np.exp(-0.5 * ((j - c) / 0.72) ** 2)
    return y, column


def universe(section, guard):
    rng = np.random.default_rng(int(section.key[:16], 16))
    sets = {}
    for split_name in ("development", "calibration", "evaluation"):
        blocks = [b for b in section.blocks if split(b) == split_name]
        if not blocks:
            sets[split_name] = None
            continue
        rng.shuffle(blocks)
        total = min(len(blocks) * 16, 144)
        cases = list(range(len(FAMILIES) * len(LEVELS))) * (total // 24 + 1)
        cases = cases[:total]
        rng.shuffle(cases)
        clean = []
        added = []
        truth = []
        for i, b in enumerate(blocks):
            guard()
            if i >= total:
                break
            scan = SCANS[1 + 2 * int(rng.integers(3))]
            cube = section.data(scan, b)
            for loc in rng.permutation(np.arange(0, 32, 2))[
                : len(range(i, total, len(blocks)))
            ]:
                case = cases[len(truth)]
                family = FAMILIES[case % len(FAMILIES)]
                level = LEVELS[case // len(FAMILIES)]
                y, col = inject(cube[loc], family, level, rng)
                clean.append(prepare(cube[loc]))
                added.append(prepare(y))
                truth.append((b, family, level, col))
        sets[split_name] = (np.stack(clean), np.stack(added), truth)
    return sets


def score(z, model):
    name, slope, phase = model
    shift = np.zeros(49, int)
    use = T
    if name == "linear":
        shift = np.rint(slope * (T - 24) / 24).astype(int)
    elif name == "curve":
        shift = np.rint(slope * ((T - 24) / 24) ** 2).astype(int)
    elif name == "step":
        shift[T >= phase] = slope
    elif name == "pulsed":
        use = T[(T + phase) % slope < 3]
    elif name == "burst":
        use = T[phase : phase + slope]
    elif name not in ("tone", "energy"):
        raise ValueError("Invalid template")
    require(len(use) > 0 and abs(shift).max() < MARGIN, "Template limits")
    a = np.zeros((len(z), WIDTH), np.float32)
    for i in use:
        j = MARGIN + shift[i]
        row = z[:, i, j : j + WIDTH]
        if name == "energy":
            row = np.maximum(row - 1.5, 0) ** 2
        a += row
    # Channel profile relative to this window, robust to broadband offsets.
    mid = np.median(a, axis=1)
    dev = np.median(abs(a - mid[:, None]), axis=1)
    return (a.max(axis=1) - mid) / np.maximum(1.4826 * dev, 1e-5), a.argmax(axis=1)


def detect(z, bank):
    # No truth argument. Identify the strongest template and position per window.
    raw = [score(z, m) for m in bank]
    vals = np.stack([r[0] for r in raw])
    pos = np.stack([r[1] for r in raw])
    winner = vals.argmax(axis=0)
    idx = np.arange(len(z))
    return vals[winner, idx], pos[winner, idx], winner


def cutoff(scores):
    return float(np.quantile(scores, 0.95, method="higher"))


def paired(sets, bank):
    cal = sets["calibration"][0]
    clean, added, truth = sets["evaluation"]
    cut = cutoff(detect(cal, bank)[0])
    noise = detect(clean, bank)[0] > cut
    value, loc, _ = detect(added, bank)
    target = np.array([v[3] for v in truth])
    found = (value > cut) & (abs(loc - target) <= 2)
    return cut, found, noise


def counts(found, noise, truth):
    return {
        "correct": int(found.sum()),
        "trials": len(truth),
        "control_marks": int(noise.sum()),
        "by_shape": {
            f: [
                sum(
                    int(flag) for flag, t in zip(found, truth, strict=True) if t[1] == f
                ),
                sum(t[1] == f for t in truth),
            ]
            for f in FAMILIES
        },
        "by_strength": {
            str(l): [
                sum(
                    int(flag) for flag, t in zip(found, truth, strict=True) if t[2] == l
                ),
                sum(t[2] == l for t in truth),
            ]
            for l in LEVELS
        },
    }


def baseline(sets):
    if any(s is None or len(s[2]) < 24 for s in sets.values()):
        return {"status": "insufficient separate blocks"}
    cut, found, noise = paired(sets, LINE)
    return {
        "status": "checked",
        "threshold": cut,
        **counts(found, noise, sets["evaluation"][2]),
    }
