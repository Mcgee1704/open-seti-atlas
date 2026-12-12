"""Revisit the candidate frequencies from Murriyang using fixed and comet-frame predictions."""

import argparse
from datetime import date, timedelta
from concurrent.futures import ProcessPoolExecutor
import hashlib
import http.client
from io import RawIOBase
import json
from pathlib import Path
from urllib.parse import urlparse
import h5py
import hdf5plugin  # noqa: F401
import numpy as np
from atlas.review import measurement
from archive_windows import read_prefix

HERE = Path(__file__).parent
C_KM_S = 299792.458


class ArchiveFile(RawIOBase):
    """Expose verified read-only HTTPS ranges for the HDF5 driver."""

    def __init__(self, url):
        super().__init__()
        uri = urlparse(url)
        if uri.scheme != "https" or uri.hostname != "bldata.berkeley.edu":
            raise ValueError("Unexpected archive host")
        self.conn = http.client.HTTPSConnection(uri.netloc, timeout=30)
        self.path = uri.path
        self.conn.request("HEAD", self.path)
        with self.conn.getresponse() as r:
            if r.status != 200:
                raise OSError(r.status)
            self.source = dict(
                size=int(r.headers["Content-Length"]), etag=r.headers["ETag"]
            )
            r.read()
        self.pos = 0
        self.pages = {}

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + (
            self.pos if whence == 1 else self.source["size"] if whence == 2 else 0
        )
        return self.pos

    def readinto(self, b):
        n = min(len(b), self.source["size"] - self.pos)
        if n <= 0:
            return 0
        start = self.pos
        if n < 8192:
            block = start // 65536 * 65536
            if start + n <= block + 65536:
                if block not in self.pages:
                    self.pages[block] = read_prefix(
                        self.conn,
                        self.path,
                        self.source,
                        block,
                        min(65536, self.source["size"] - block),
                    )
                b[:n] = self.pages[block][start - block : start - block + n]
                self.pos += n
                return n
        b[:n] = read_prefix(self.conn, self.path, self.source, start, n)
        self.pos += n
        return n

    def close(self):
        if hasattr(self, "conn"):
            self.conn.close()
        super().close()


def read_scan(task):
    bank, url, root, all_rows, candidate_id = task
    candidate_list = json.loads((HERE.parents[1] / "gbt-0013.json").read_text())[
        "candidates"
    ]
    ephem = json.loads((HERE / "ephemeris.json").read_text())
    epoch = json.loads((HERE / "lines.json").read_text())["frequency_epoch_mjd"]

    def velocity(day, mjd):
        times, speeds = np.array(ephem[day]["mjd_utc_and_range_rate_km_s"]).T
        if np.min(mjd) < times[0] or np.max(mjd) > times[-1]:
            raise ValueError("Ephemeris outside interpolation range")
        return np.interp(mjd, times, speeds)

    vg = velocity("2025-12-18", epoch)
    path = Path(urlparse(url).path)
    local = root / path.parts[-3][4:] / bank / path.name if root else None
    with local.open("rb") if local and local.is_file() else ArchiveFile(url) as f:
        with h5py.File(f) as h:
            d = h["data"]
            first = float(d.attrs["fch1"])
            step = float(d.attrs["foff"])
            dt = float(d.attrs["tsamp"])
            mjd = float(d.attrs["tstart"])
            n = d.shape[0]
            role = {"3IATLAS_S": "ON", "3IATLAS_R": "OFF"}[d.attrs["source_name"]]
            if n < 240:
                raise ValueError("Expected full pointing")
            rows = np.arange(n) if all_rows else np.r_[0:16, 144:160, 272:288]
            dates = mjd + (rows + 0.5) * dt / 86400
            day = str(date(1858, 11, 17) + timedelta(days=int(mjd)))
            vp = velocity(day, dates)
            cols = {}
            for c in candidate_list:
                if candidate_id and c["id"] != candidate_id:
                    continue
                freq = c["frequency_mhz"]
                hypotheses = {
                    "fixed": np.full(len(rows), freq),
                    "comet": freq * (1 - vp / C_KM_S) / (1 - vg / C_KM_S),
                }
                for label, frequencies in hypotheses.items():
                    centers = np.rint((frequencies - first) / step).astype(int)
                    if centers.min() - 17 < 0 or centers.max() + 17 >= d.shape[2]:
                        continue
                    cols.setdefault(c["id"], {})[label] = (centers, frequencies)
            # Fetch in frequency chunks once per time block for all hypotheses.
            chunks = {}
            for hyp in cols.values():
                for centers, _ in hyp.values():
                    for row, cen in zip(rows, centers):
                        for b in range(
                            (cen - 17) // d.chunks[2], (cen + 17) // d.chunks[2] + 1
                        ):
                            chunks[(row // d.chunks[0], b)] = None
            for t, b in sorted(chunks):
                width = d.chunks[2]
                height = d.chunks[0]
                chunks[t, b] = d[
                    t * height : (t + 1) * height, 0, b * width : (b + 1) * width
                ]
            out = {}
            for key, hyps in cols.items():
                out[key] = {}
                for label, (centers, frequencies) in hyps.items():
                    arr = np.asarray(
                        [
                            [
                                chunks[r // height, k // width][r % height, k % width]
                                for k in range(cen - 17, cen + 18)
                            ]
                            for r, cen in zip(rows, centers)
                        ]
                    )
                    profiles = [measurement(arr[:, i : i + 33], 16) for i in range(3)]
                    out[key][label] = dict(
                        start_mhz=float(frequencies[0]),
                        end_mhz=float(frequencies[-1]),
                        profiles=profiles,
                        window_sha256=hashlib.sha256(
                            np.ascontiguousarray(arr, dtype="<f4").tobytes()
                        ).hexdigest(),
                    )
            return url, dict(
                bank=bank,
                role=role,
                shape=list(d.shape),
                first_mhz=first,
                spacing_mhz=step,
                mjd=mjd,
                dt_s=dt,
                rows=rows.tolist(),
                if_index=0,
                candidates=out,
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download-root", type=Path)
    parser.add_argument("--all-rows", action="store_true")
    parser.add_argument("--sources", type=Path, default=HERE / "parkes-sources.json")
    parser.add_argument("--candidate", help="Limit analysis to one stable candidate ID")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--output", type=Path, required=True)
    opt = parser.parse_args()
    sources = json.loads(opt.sources.read_text())
    tasks = [
        (b["bank"], u, opt.download_root, opt.all_rows, opt.candidate)
        for b in sources
        for u in b["urls"]
    ]
    with ProcessPoolExecutor(opt.workers) as pool:
        scans = dict(pool.map(read_scan, tasks))
    if opt.candidate and not any(
        opt.candidate in s["candidates"] for s in scans.values()
    ):
        raise ValueError("Selected candidate has no coverage")
    opt.output.write_text(json.dumps(scans, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
