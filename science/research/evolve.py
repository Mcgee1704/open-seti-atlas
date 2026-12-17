"""Stage 5. Generate and test a small family of new templates in shadow mode."""

import numpy as np
from patterns import FIXED, evaluate, sweep
from sky import LINE, cutoff, detect, save


def mutations(parent):
    family, a, b = parent
    if family in ("linear", "curve", "step"):
        yield from ((family, a + d, b) for d in (-3, -1, 1, 3) if 8 <= abs(a + d) <= 24)
        if family == "step":
            yield from ((family, a, b + d) for d in (-3, 3) if 16 <= b + d <= 32)
    elif family == "burst":
        yield from (
            (family, a + d, b) for d in (-2, 2) if 6 <= a + d <= 16 and b + a + d <= 49
        )
        yield from (
            (family, a, b + d) for d in (-3, 3) if b + d >= 0 and b + d + a <= 49
        )
    elif family == "pulsed":
        yield from ((family, a + d, b % (a + d)) for d in (-1, 1) if 6 <= a + d <= 12)
        yield from ((family, a, (b + d) % a) for d in (-1, 1))


def select(dev, guard):
    clean, added, truth = dev
    anchor = np.array([item[3] for item in truth])

    def test(bank):
        v = detect(clean, bank)[0]
        limit = cutoff(v)
        score, loc, _ = detect(added, bank)
        return (score > limit) & (abs(loc - anchor) <= 2), v > limit

    a, b = test(LINE)
    c, d = test(FIXED)
    e, f = test(FIXED[:-1])
    current = a | c | e
    controls = b | d | f
    pool = sorted({t for m in LINE + FIXED for t in mutations(m)})
    tested = {}

    def rank(m):
        r = tested[m]
        return (-r["utility"], -r["gain"], m)

    rng = np.random.default_rng(8145)
    for generation in range(2):
        for i in rng.permutation(len(pool))[:16]:
            guard()
            model = pool[i]
            extra, flags = test([model])
            gain = int((extra & ~current).sum())
            cost = int((flags & ~controls).sum())
            tested[model] = {
                "model": model,
                "generation": generation + 1,
                "gain": gain,
                "cost": cost,
                "utility": gain - cost,
            }
        top = sorted(tested, key=rank)[:4]
        pool = sorted(
            {t for m in top for t in mutations(m)} - set(tested) - set(LINE + FIXED)
        )
    winner = min(tested, key=rank)
    return winner, list(tested.values())


def evolve(section, groups, dest, sets, combined, guard):
    if combined is None:
        return {"status": "insufficient separate blocks"}
    winner, trials = select(sets["development"], guard)
    save(dest / "proposals.json", {"variants": trials, "selected": winner})
    result, _ = evaluate(sets, [winner], combined)
    result.update(status="shadow only", model=winner, variants=len(trials))
    result["measured"] = sweep(
        section, groups, dest, guard, [winner], result["threshold"], "shadow.csv"
    )
    return result
