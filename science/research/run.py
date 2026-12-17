"""One bounded CPU-only job. Keep primary data immutable and results versioned."""

import argparse
import csv
import fcntl
import json
import signal
import sqlite3
import tempfile
import time
from pathlib import Path

from evolve import evolve
from history import remember
from interference import collect, learn
from patterns import explore
from sky import Section, baseline, canonical, digest, require, save, sha, universe

HERE = Path(__file__).resolve().parent
ENGINE = (
    "sky.py",
    "interference.py",
    "history.py",
    "patterns.py",
    "evolve.py",
    "run.py",
    "pointings.json",
)


def inventory(root):
    paths = {}
    for day in sorted(root.glob("????-??-??")):
        if day.name < "2026-12-14" or not day.is_dir():
            continue
        checks = day / "SHA256SUMS"
        expected = {}
        if checks.is_file():
            for line in checks.read_text().splitlines():
                if "  " in line:
                    value, name = line.split("  ", 1)
                    expected[name.removeprefix("./")] = value
        for label in ("", "ata-"):
            for event in day.rglob(label + "events.csv"):
                for path in (event, event.with_name(label + "samples.json")):
                    value = digest(path)
                    published = expected.get(path.relative_to(day).as_posix())
                    require(
                        published is None or value == published,
                        "Archive digest mismatch",
                    )
                    paths[path.relative_to(root).as_posix()] = value
    return dict(sorted(paths.items()))


def manifest(folder):
    return {
        f.name: digest(f)
        for f in sorted(folder.iterdir())
        if f.is_file() and f.name != "manifest.json"
    }


def verify(folder):
    m = json.loads((folder / "manifest.json").read_text())
    require(manifest(folder) == m["files"], "Snapshot mismatch")
    return m


def check_retention(folder, reference, previous=None):
    con = sqlite3.connect(
        (folder / "observations.sqlite").as_uri() + "?mode=ro", uri=True
    )
    try:
        for name in ("patterns.csv", "shadow.csv"):
            path = folder / name
            if name == "shadow.csv" and not (folder / "proposals.json").exists():
                require(not path.exists(), "Unexpected shadow data")
                continue
            entries = {}
            with path.open(newline="") as f:
                for r in csv.DictReader(f):
                    require(r["id"] not in entries, "Duplicate measurement")
                    entries[r["id"]] = int(r["primary"])
            require(entries and entries == reference, "Primary flags differ")
        require(
            con.execute("SELECT count(*) FROM event").fetchone()[0] >= len(reference),
            "Missing history",
        )
        for uid, mark in reference.items():
            require(
                con.execute("SELECT marked FROM event WHERE id=?", (uid,)).fetchone()
                == (mark,),
                "Wrong primary identifier",
            )
        if previous and previous != folder:
            con.execute(
                "ATTACH DATABASE ? AS old",
                ((previous / "observations.sqlite").as_uri() + "?mode=ro",),
            )
            for table, columns in [
                ("event", "id,marked,raw_digest,original"),
                ("ata", "*"),
            ]:
                require(
                    not con.execute(
                        f"SELECT {columns} FROM old.{table} EXCEPT SELECT {columns} FROM main.{table} LIMIT 1"
                    ).fetchone(),
                    "Previous observations lost or changed",
                )
    finally:
        con.close()


def measure(root, section, dest, files, guard):
    start = time.monotonic()
    runtimes = {}

    def timed(key, fn, *args):
        guard()
        then = time.monotonic()
        result = fn(*args)
        runtimes[key] = round(time.monotonic() - then, 3)
        print(key, runtimes[key], flush=True)
        return result

    sets = timed("simulate", universe, section, guard)
    base = timed("reference", baseline, sets)
    dirs = [(root / p).parent for p in files if Path(p).name == "events.csv"]
    ata = [root / p for p in files if Path(p).name == "ata-events.csv"]
    groups = timed("read", collect, dirs, guard)
    risk = timed("interference", learn, groups, dest)
    archive = timed("memory", remember, groups, ata, dest, guard)
    fixed, combined = timed(
        "patterns", explore, section, groups, dest, sets, base, guard
    )
    adaptive = timed("evolve", evolve, section, groups, dest, sets, combined, guard)
    reference = {
        r["uid"]: r["marked"]
        for group in groups.values()
        for r in group.values()
        if r["key"] in section.meta[r["scan"]]["windows"]
        and r["url"] == section.meta[r["scan"]]["header"]["url"]
    }
    require(len(reference) == len(section.keys) * 6, "Incomplete primary comparison")
    check_retention(dest, reference)
    section.unchanged()
    save(dest / "reference.json", reference)
    save(
        dest / "measurements.json",
        {
            "reference": base,
            "risk": risk,
            "history": archive,
            "fixed": fixed,
            "adaptive": adaptive,
            "splits": {k: len(v[2]) if v else 0 for k, v in sets.items()},
            "blocks": {
                k: len({t[0] for t in v[2]}) if v else 0 for k, v in sets.items()
            },
        },
    )
    save(
        dest / "runtime.json",
        {"stages": runtimes, "seconds": round(time.monotonic() - start, 3)},
    )


def run(args, guard):
    state = args.state.resolve()
    root = args.followups.resolve()
    origin = args.section.resolve()
    require(
        root.is_dir()
        and origin.is_relative_to(root)
        and not state.is_relative_to(root),
        "Unsafe input or output",
    )
    state.mkdir(parents=True, exist_ok=True)
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        guard()
        section = Section(origin, args.cache)
        files = inventory(root)
        require(
            (origin / "events.csv").relative_to(root).as_posix() in files,
            "Missing primary section",
        )
        engine = {p: digest(HERE / p) for p in ENGINE}
        meta = {
            "inputs": files,
            "engine": engine,
            "section": origin.relative_to(root).as_posix(),
            "measurement": section.key,
        }
        key = sha(canonical(meta).encode())
        runs = state / "runs"
        runs.mkdir(exist_ok=True)
        snapshot = runs / key
        if not snapshot.exists():
            with tempfile.TemporaryDirectory(dir=state) as d:
                dest = Path(d)
                measure(root, section, dest, files, guard)
                guard()
                require(files == inventory(root), "Inputs changed")
                save(dest / "manifest.json", {"meta": meta, "files": manifest(dest)})
                dest.rename(snapshot)
        require(verify(snapshot)["meta"] == meta, "Incorrect snapshot")
        current = state / "CURRENT"
        previous = None
        if current.exists():
            previous = runs / current.read_text().strip()
            require(
                previous.parent == runs
                and len(previous.name) == 64
                and not previous.is_symlink(),
                "Invalid pointer",
            )
            verify(previous)
        check_retention(
            snapshot, json.loads((snapshot / "reference.json").read_text()), previous
        )
        from report import render

        guard()
        page = render(snapshot, state, root)
        guard()
        require(
            files == inventory(root)
            and engine == {p: digest(HERE / p) for p in ENGINE},
            "Input or engine changed",
        )
        temp = state / ".CURRENT.new"
        temp.write_text(key + "\n")
        temp.replace(current)
        print(json.dumps({"snapshot": str(snapshot), "public": str(page)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("followups", "section", "cache", "state"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--deadline-epoch", type=int, required=True)
    parser.add_argument("--reserve-s", type=int, required=True)
    args = parser.parse_args()
    require(args.reserve_s >= 0, "Negative reserve")
    remaining = args.deadline_epoch - time.time() - args.reserve_s
    stop = time.monotonic() + min(remaining, 420)

    def expired(*_):
        raise TimeoutError("Auxiliary run pending. Preserve primary results and retry.")

    def guard():
        if time.monotonic() >= stop:
            expired()

    guard()
    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, stop - time.monotonic())
    try:
        run(args, guard)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    main()
