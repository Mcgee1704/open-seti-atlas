"""Inspect a representative filterbank header in each July tuning for potential follow-up."""

from concurrent.futures import ThreadPoolExecutor
import h5py
from observe import HERE, write
from remote import ResilientArchive


def probe(task):
    scan, letter = task
    url = scan.replace("LoB.C0352", f"Lo{letter}.C0736")
    with ResilientArchive(url) as remote, h5py.File(remote) as h:
        d = h["data"]
        first = float(d.attrs["fch1"])
        step = float(d.attrs["foff"])
        last = first + (d.shape[-1] - 1) * step
        return dict(
            url=url, first_mhz=first, last_mhz=last, step_hz=step * 1e6, **remote.source
        )


if __name__ == "__main__":
    from search import read

    with ThreadPoolExecutor(4) as pool:
        result = list(
            pool.map(
                probe, [(s, b) for s in read(HERE / "ata-index.json") for b in "ABCD"]
            )
        )
    write(HERE / "tunings.json", result)
