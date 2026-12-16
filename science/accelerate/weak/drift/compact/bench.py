"""Run three interleaved full searches, then reversed-order confirmation."""

import json
import sys
import time
from pathlib import Path
from statistics import median

from engine import HERE, Compact
from reference import digest
from review import export
from search import load_json, run


def collect(folder, root, out):
    tests = load_json(out / "preflight.json")
    modes = [i for i in range(3) if tests[str(i)].get("fallback", "failed") is None]
    if not modes or tests["overflow_replay"]["fallback"] != "capacity":
        raise ValueError("Preflight failed")
    engine = Compact(out)
    versions = {
        f.name: digest(f.read_bytes())
        for f in HERE.glob("*")
        if f.suffix in (".cpp", ".cl", ".py")
    }
    log = out / "trials.jsonl"
    record = []

    def attempt(tag, m):
        dest = out / tag
        started = time.perf_counter()
        row = {"name": tag, "mode": m}
        try:
            if m == "reference":
                export(folder, root, dest)
                summary = load_json(dest / "complete.json")
                row["transfer"] = 17 * 41943040 * 4
            else:
                summary = run(engine, folder, root, dest, m)
                row["transfer"] = summary["transfer"]
                if summary["fallback"]:
                    raise ValueError("Fallback during timing")
            row["seconds"] = summary["through_checks_and_csv"]
            row["ok"] = True
        except (ValueError, RuntimeError) as err:
            row.update(ok=False, error=str(err))
        row["wall"] = time.perf_counter() - started
        print(row, flush=True)
        with log.open("a") as f:
            f.write(json.dumps(row) + "\n")
        record.append(row)
        return row["ok"]

    if log.exists():
        raise ValueError("Use fresh results")
    for j in range(3):
        for m in modes.copy() if j % 2 == 0 else modes[::-1]:
            if not attempt(f"series-{j}-{m}", m):
                modes.remove(m)
    if not modes:
        raise ValueError("No equivalent implementation")
    med = {m: median(r["seconds"] for r in record if r["mode"] == m) for m in modes}
    fastest = min(med, key=med.get)
    for i, m in enumerate(["reference", fastest, fastest, "reference"]):
        if not attempt(f"pair-{i}", m):
            raise ValueError("Confirmation failed")
    a, b, c, d = record[-4:]
    stat = {
        "median_s": med,
        "selected": fastest,
        "paired_speedup": [a["seconds"] / b["seconds"], d["seconds"] / c["seconds"]],
        "versions": versions,
    }
    with (out / "selection.json").open("x") as f:
        json.dump(stat, f, indent=2)
    print(stat["paired_speedup"])


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
