"""Linux storage checks for the original 80-file experiment."""

import time

from first_read import counters, evict, source


def cold(folder, fn):
    disk, rate = source(folder)
    data = evict(folder)
    before, sectors = counters(disk)
    t = time.perf_counter()
    result = fn()
    elapsed = time.perf_counter() - t
    after, end = counters(disk)
    if (
        after - before < data["input_bytes"]
        or (end - sectors) * 512 < data["input_bytes"]
    ):
        raise ValueError("Could not verify an uncached read")
    return dict(
        data, link=rate, read_bytes=after - before, sectors=end - sectors, wall=elapsed
    ), result


def validate_io(row):
    if not (
        row["input_bytes"] == 168345600
        and row["resident_before"] == 0
        and row["total_pages"] == 41120
        and row["read_bytes"] >= row["input_bytes"]
        and row["sectors"] * 512 >= row["input_bytes"]
        and row["link"] == "6.0 Gbps"
    ):
        raise ValueError("Cold read not established")
