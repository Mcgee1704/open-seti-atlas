"""Measure repeat contrast under every assignment of three target labels."""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import observe
from observe import OUT, read, write, recurrence, table
import exchange

observe.manifest = read(OUT / "samples.json")
exchange.load = observe.load_scan

if __name__ == "__main__":
    groups = {}
    for e in recurrence.csv_events(OUT / "events.csv"):
        groups.setdefault(e["window_id"], []).append(e)
    jobs = [("C26", k, events, None, None) for k, events in groups.items()]
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        anchors = [a for results in pool.map(exchange.task, jobs) for a in results]
    write(OUT / "labels.json", exchange.allocations(anchors))
    table(
        OUT / "anchor-scores.csv",
        [
            {**{k: v for k, v in a.items() if k != "test_scores"}, **a["test_scores"]}
            for a in anchors
        ],
    )
