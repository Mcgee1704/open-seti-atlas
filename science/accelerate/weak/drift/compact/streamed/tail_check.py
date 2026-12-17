"""Cross-check a rare-event cutoff by forward evaluation and root finding."""

import json
import sys
from pathlib import Path

import scipy
from scipy.optimize import brentq
from scipy.stats import betaprime


def audit(data):
    n = data["tests"]
    level = data["alpha"]
    width = 6400
    dist = betaprime(2, 2 * (width - 1), scale=width)

    def risk(q):
        return float(n * dist.sf(q))

    direct = float(dist.isf(level / n))
    root = brentq(lambda q: risk(q) - level, 1, 100, xtol=1e-13)
    score = data["cutoff"]
    if not (
        root <= score < root + 1e-8
        and risk(score) <= level < risk(score - 1e-8)
        and abs(risk(score) - data["bound"]) < 1e-12
    ):
        raise ValueError("Forward probability check failed")
    return {
        "scipy": scipy.__version__,
        "direct_isf": direct,
        "isf_bound": risk(direct),
        "root_of_sf": root,
        "accepted_cut": score,
        "sf_bound": risk(score),
    }


if __name__ == "__main__":
    print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_text())), indent=2))
