"""A small, local neural classifier for paired radio waterfall patches."""

import numpy as np

MODEL = "neural-waterfall-1"
ROWS = 12
WIDTH = 9
HIDDEN = 48


def grid(relative):
    rows = np.array_split(relative, ROWS, axis=0)
    return np.stack([block.mean(axis=0) for block in rows])


def patches(relative):
    down = grid(relative)
    half = WIDTH // 2
    padded = np.pad(down, ((0, 0), (half, half)), mode="edge")
    boxes = np.lib.stride_tricks.sliding_window_view(padded, WIDTH, axis=1)
    return boxes.transpose(1, 0, 2).copy()


def features(boxes):
    # Local time-frequency patches retain tracks and transient morphology.
    return np.clip(boxes.reshape(-1, ROWS * WIDTH) * 20.0, -8, 8)


def inject(boxes, rng):
    altered = boxes.copy()
    for box in altered:
        drift = rng.uniform(-5, 5)
        strength = rng.uniform(0.06, 0.26)
        offset = rng.uniform(-0.4, 0.4)
        persistent = rng.random() < 0.75
        if persistent:
            start, end = 0, ROWS
        else:
            start = int(rng.integers(0, ROWS - 5))
            end = min(ROWS, start + int(rng.integers(5, 10)))
        for row in range(start, end):
            col = int(np.rint(WIDTH // 2 + offset + drift * (row / (ROWS - 1) - 0.5)))
            box[row, col] += strength
    return altered


def project(x, w1, b1, w2, b2):
    latent = np.maximum(0, x @ w1 + b1)
    logits = latent @ w2 + b2
    probability = 1 / (1 + np.exp(-np.clip(logits, -40, 40)))
    return latent, probability


def parameters(model):
    arrays = tuple(np.asarray(model[key], dtype=np.float64) for key in ("w1", "b1", "w2", "b2"))
    if model["model"] != MODEL or tuple(a.shape for a in arrays) != (
        (ROWS * WIDTH, HIDDEN), (HIDDEN,), (HIDDEN,), ()
    ) or not all(np.isfinite(a).all() for a in arrays):
        raise ValueError("Invalid local neural model weights.")
    threshold = float(model["threshold"])
    if not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Invalid local neural model cutoff.")
    return arrays


def score(boxes, model):
    return project(features(boxes), *parameters(model))[1]


def fit(training, calibration, evaluation, source, seed=42):
    rng = np.random.default_rng(seed)
    x = features(np.concatenate((training, inject(training, rng))))
    y = np.repeat((0.0, 1.0), len(training))
    w1 = rng.normal(0, np.sqrt(2 / x.shape[1]), (x.shape[1], HIDDEN))
    b1 = np.zeros(HIDDEN)
    w2 = rng.normal(0, np.sqrt(2 / HIDDEN), HIDDEN)
    b2 = np.zeros(())
    for epoch in range(35):
        for indexes in np.array_split(rng.permutation(len(x)), max(1, len(x) // 128)):
            batch = x[indexes]
            latent, probability = project(batch, w1, b1, w2, b2)
            error = (probability - y[indexes]) / len(indexes)
            hidden_error = (error[:, None] * w2) * (latent > 0)
            rate = 0.04 / (1 + epoch / 35)
            w2 -= rate * (latent.T @ error + 0.0005 * w2)
            b2 -= rate * error.sum()
            w1 -= rate * (batch.T @ hidden_error + 0.0005 * w1)
            b1 -= rate * hidden_error.sum(axis=0)

    weights = (w1, b1, w2, b2)
    calibration_scores = project(features(calibration), *weights)[1]
    threshold = float(np.quantile(calibration_scores, 0.995))
    negative = project(features(evaluation), *weights)[1]
    positive = project(features(inject(evaluation, rng)), *weights)[1]
    return {
        "model": MODEL, "threshold": threshold, "training_examples": len(x),
        "calibration_examples": len(calibration), "evaluation_examples_per_class": len(evaluation),
        "evaluation_negative_flag_rate": float((negative > threshold).mean()),
        "evaluation_injection_recall": float((positive > threshold).mean()),
        "seed": seed, "source": source, "w1": w1.tolist(), "b1": b1.tolist(),
        "w2": w2.tolist(), "b2": float(b2),
    }
